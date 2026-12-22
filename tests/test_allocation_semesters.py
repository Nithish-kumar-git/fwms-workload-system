"""
Semester allocation tests against a real PostgreSQL schema.

They rebuild the schema from startup.sh's migration list, so they only run when
DATABASE_URL names a local database ending in "_test". The database is wiped.
"""

import os
import re
import subprocess
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
DB_URL = os.getenv("DATABASE_URL", "")


def _is_disposable(url: str) -> bool:
    if not url:
        return False
    parsed = make_url(url)
    return parsed.host in ("localhost", "127.0.0.1") and (parsed.database or "").endswith("_test")


pytestmark = pytest.mark.skipif(
    not _is_disposable(DB_URL), reason="needs a local DATABASE_URL ending in _test"
)

RUN = "/api/allocation/run"
RUN_ALL = "/api/allocation/run-all"
YEAR = "2025-2026"


def _sql(statement, **params):
    from sqlalchemy import text
    from app.db.session import get_transaction

    with get_transaction() as session:
        result = session.execute(text(statement), params)
        rows = [tuple(r) for r in result] if result.returns_rows else []
        session.commit()
        return rows


@pytest.fixture(scope="module", autouse=True)
def schema():
    startup = (ROOT / "startup.sh").read_text()
    files = re.search(r'^MIGRATIONS="\n(.*?)^"', startup, re.S | re.M).group(1).split()
    psql = ["psql", DB_URL, "-q"]
    subprocess.run(psql + ["-c", "DROP SCHEMA public CASCADE; CREATE SCHEMA public"], check=True, capture_output=True)
    for name in files:
        # Same as startup.sh: SQL errors in old migrations do not stop the run.
        subprocess.run(psql + ["-f", str(ROOT / "migrations" / name)], check=True, capture_output=True)


@pytest.fixture(autouse=True)
def even_cycles_open():
    """Semesters II, IV and VI open, nothing submitted, allocated or approved."""
    _sql("TRUNCATE workload_snapshot, allocation, faculty_preference")
    _sql("UPDATE semester SET state = 'CLOSED', frozen_at = NULL, frozen_by_staff_id = NULL")
    _sql("""UPDATE cycle SET frozen_at = NULL,
            status = CASE WHEN semester_id IN (2, 4, 6) THEN 'OPEN' ELSE 'CLOSED' END""")


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient
    from app.main import create_app

    return TestClient(create_app(), raise_server_exceptions=False)


def _headers(role):
    from app.auth.jwt_utils import create_jwt

    staff_id, email, name = _sql(
        "SELECT id, email, name FROM staff WHERE role = :r AND is_active ORDER BY id LIMIT 1", r=role
    )[0]
    return {"Authorization": f"Bearer {create_jwt(staff_id, email, name, role)}"}


@pytest.fixture()
def coordinator():
    return _headers("tt_coordinator")


def _add_preferences(*semester_ids):
    """Every active faculty member prefers one subject in each semester."""
    for semester_id in semester_ids:
        _sql(
            """INSERT INTO faculty_preference
                   (staff_id, subject_offering_id, preference_number, old_academic_cycle_id, cycle_id)
               SELECT s.id, o.id, :sem / 2, o.old_academic_cycle_id, c.id
               FROM (SELECT id, row_number() OVER (ORDER BY id) AS n FROM staff
                     WHERE is_active AND emp_code IS NOT NULL) s
               JOIN (SELECT *, row_number() OVER (ORDER BY id) AS n FROM subject_offering
                     WHERE semester_id = :sem AND is_active) o ON o.n = s.n
               JOIN cycle c ON c.semester_id = o.semester_id AND c.academic_year_id = o.academic_year_id""",
            sem=semester_id,
        )


def _allocations(semester_id):
    return _sql(
        """SELECT a.id, a.staff_id, a.subject_offering_id, a.cycle_id
           FROM allocation a JOIN subject_offering so ON so.id = a.subject_offering_id
           WHERE so.semester_id = :sem ORDER BY a.id""",
        sem=semester_id,
    )


def _cycles():
    return dict(_sql("SELECT semester_id, status FROM cycle WHERE semester_id IN (2, 4, 6)"))


def _run(client, headers, semester_id, **extra):
    return client.post(
        RUN, json={"academic_year": YEAR, "semester_id": semester_id, **extra}, headers=headers
    )


def _approve(semester_id):
    """What HOD approval does to the workflow tables, in one transaction."""
    _sql(
        """WITH cycles AS (UPDATE cycle SET status = 'FROZEN', frozen_at = now() WHERE semester_id = :sem)
           UPDATE semester SET state = 'FROZEN', frozen_at = now() WHERE id = :sem""",
        sem=semester_id,
    )


def _fail_for(monkeypatch, semester_id):
    """Make the engine crash for one semester."""
    from app.allocation import service

    original = service._run_allocation_for_semester

    def engine(**kwargs):
        if kwargs["semester_id"] == semester_id:
            raise RuntimeError("secret database detail")
        return original(**kwargs)

    monkeypatch.setattr(service, "_run_allocation_for_semester", engine)


def test_allocating_one_semester_keeps_the_others(client, coordinator):
    _add_preferences(2, 4, 6)
    assert _run(client, coordinator, 2).json()["success"]
    second = _allocations(2)
    assert second
    assert _run(client, coordinator, 4).json()["success"]
    fourth = _allocations(4)
    assert _allocations(2) == second and fourth
    assert _run(client, coordinator, 6).json()["success"]
    assert _allocations(2) == second and _allocations(4) == fourth and _allocations(6)


def test_only_the_allocated_semester_changes_state(client, coordinator):
    _add_preferences(4)
    # Semester IV, although II is also open and comes first.
    assert _run(client, coordinator, 4).json()["subjects_assigned"] > 0
    assert _cycles() == {2: "OPEN", 4: "ALLOCATED", 6: "OPEN"}
    assert _sql("SELECT id FROM semester WHERE state = 'ALLOCATED'") == [(4,)]
    assert {row[3] for row in _allocations(4)} == {
        _sql("SELECT id FROM cycle WHERE semester_id = 4")[0][0]
    }


def test_rerun_replaces_only_its_own_allocations(client, coordinator):
    _add_preferences(2, 4)
    _run(client, coordinator, 2)
    _run(client, coordinator, 4)
    second, fourth = _allocations(2), _allocations(4)
    rerun = _run(client, coordinator, 2, replace_existing=True)
    assert rerun.json()["subjects_assigned"] == len(second)
    assert len(_allocations(2)) == len(second)
    assert _allocations(4) == fourth


def test_approved_semester_is_protected(client, coordinator):
    _add_preferences(2, 4)
    _run(client, coordinator, 2)
    _approve(2)
    approved = _allocations(2)
    assert _run(client, coordinator, 2).status_code == 400
    assert _run(client, coordinator, 4).json()["success"]
    assert _allocations(2) == approved
    assert _sql("SELECT state FROM semester WHERE id = 2") == [("FROZEN",)]
    assert _cycles()[2] == "FROZEN"


def test_manually_frozen_semester_is_refused(client, coordinator):
    _add_preferences(2)
    _sql("UPDATE semester SET state = 'FROZEN', frozen_at = now() WHERE id = 2")
    assert _run(client, coordinator, 2).status_code == 400
    assert not _allocations(2) and _cycles()[2] == "OPEN"


def test_freeze_from_another_year_does_not_block(client, coordinator):
    _add_preferences(2)
    _sql("INSERT INTO academic_year (name) VALUES ('2024-2025') ON CONFLICT DO NOTHING")
    _sql(
        """INSERT INTO cycle (academic_year_id, semester_id, status, frozen_at)
           SELECT id, 2, 'FROZEN', TIMESTAMP '2025-04-01 10:00' FROM academic_year WHERE name = '2024-2025'"""
    )
    try:
        _sql("UPDATE semester SET state = 'FROZEN', frozen_at = TIMESTAMP '2025-04-01 10:00' WHERE id = 2")
        assert _run(client, coordinator, 2).json()["success"]
    finally:
        _sql(
            """DELETE FROM cycle USING academic_year ay
               WHERE ay.id = academic_year_id AND ay.name = '2024-2025'"""
        )


def test_rerun_needs_confirmation_to_replace_manual_changes(client, coordinator):
    _add_preferences(2)
    _run(client, coordinator, 2)
    allocation_id, staff_id = _allocations(2)[0][:2]
    _sql(
        """UPDATE allocation SET staff_id = (
               SELECT id FROM staff WHERE is_active AND id <> :old ORDER BY id LIMIT 1)
           WHERE id = :id""",
        id=allocation_id, old=staff_id,
    )
    changed = _allocations(2)
    refused = _run(client, coordinator, 2)
    assert refused.status_code == 409 and "manual changes" in refused.json()["detail"]
    assert _allocations(2) == changed and _cycles()[2] == "ALLOCATED"
    assert _run(client, coordinator, 2, replace_existing=True).json()["success"]
    assert _allocations(2) != changed


def test_run_finishing_during_another_is_not_replaced(client, coordinator, monkeypatch):
    from app.allocation import service

    _add_preferences(2)
    original = service._run_allocation_for_semester

    def other_run_first(**kwargs):
        monkeypatch.setattr(service, "_run_allocation_for_semester", original)
        assert _run(client, coordinator, 2).json()["success"]
        return original(**kwargs)

    monkeypatch.setattr(service, "_run_allocation_for_semester", other_run_first)
    assert _run(client, coordinator, 2).status_code == 409
    assert _allocations(2)


def test_single_programme_run_is_refused(client, coordinator):
    _add_preferences(2)
    _run(client, coordinator, 2)
    before = _allocations(2)
    programme = _sql("SELECT program_id FROM subject_offering WHERE semester_id = 2 LIMIT 1")[0][0]
    response = _run(client, coordinator, 2, program_id=programme, replace_existing=True)
    assert response.status_code == 400 and "whole semester" in response.json()["detail"]
    assert _allocations(2) == before


def test_run_all_never_replaces_allocations_of_an_open_semester(client, coordinator):
    _add_preferences(2, 4)
    _run(client, coordinator, 2)
    before = _allocations(2)
    _sql("UPDATE cycle SET status = 'OPEN' WHERE semester_id = 2")
    body = client.post(RUN_ALL, json={}, headers=coordinator).json()
    assert body["success"] is False and "already has" in body["message"]
    assert _allocations(2) == before and _allocations(4)


def test_failed_run_keeps_the_earlier_result(client, coordinator, monkeypatch):
    _add_preferences(2)
    _run(client, coordinator, 2)
    before = _allocations(2)
    _fail_for(monkeypatch, 2)
    assert _run(client, coordinator, 2, replace_existing=True).status_code == 500
    assert _allocations(2) == before


def test_error_while_saving_rolls_everything_back(client, coordinator, monkeypatch):
    from app.allocation import service

    _add_preferences(2)
    _run(client, coordinator, 2)
    before = _allocations(2)
    original = service._run_allocation_for_semester

    def bad_row(**kwargs):
        result = original(**kwargs)
        result["allocations"][-1]["subject_offering_id"] = -1
        return result

    monkeypatch.setattr(service, "_run_allocation_for_semester", bad_row)
    assert _run(client, coordinator, 2, replace_existing=True).status_code == 500
    assert _allocations(2) == before


def test_nothing_assignable_is_not_success(client, coordinator, monkeypatch):
    from app.allocation import service

    _add_preferences(2)
    monkeypatch.setattr(
        service, "_run_allocation_for_semester",
        lambda **kwargs: {"allocations": [], "unallocated": [], "total": 5, "assigned": 0, "unassigned": 5},
    )
    assert _run(client, coordinator, 2).status_code == 400
    assert _cycles()[2] == "OPEN"


def test_approval_during_a_run_is_not_overwritten(client, coordinator, monkeypatch):
    from app.allocation import service

    _add_preferences(2)
    _run(client, coordinator, 2)
    before = _allocations(2)
    original = service._run_allocation_for_semester

    def approved_meanwhile(**kwargs):
        result = original(**kwargs)
        _approve(2)
        return result

    monkeypatch.setattr(service, "_run_allocation_for_semester", approved_meanwhile)
    assert _run(client, coordinator, 2, replace_existing=True).status_code == 400
    assert _allocations(2) == before and _cycles()[2] == "FROZEN"


def test_run_all_allocates_every_open_semester(client, coordinator):
    _add_preferences(2, 4, 6)
    body = client.post(RUN_ALL, json={}, headers=coordinator).json()
    assert body["success"] and body["semesters_processed"] == 3 and body["semesters_failed"] == 0
    for result in body["results"]:
        assert result["status"] == "success"
        assert result["assigned"] == len(_allocations(result["semester_id"])) > 0
    assert body["subjects_assigned"] == sum(len(_allocations(s)) for s in (2, 4, 6))
    assert set(_cycles().values()) == {"ALLOCATED"}


def test_run_all_keeps_a_semester_waiting_for_approval(client, coordinator):
    _add_preferences(2, 4, 6)
    _run(client, coordinator, 2)
    before = _allocations(2)
    body = client.post(RUN_ALL, json={}, headers=coordinator).json()
    assert body["success"] and [r["semester_id"] for r in body["results"]] == [4, 6]
    assert _allocations(2) == before


def test_run_all_reports_a_semester_without_preferences(client, coordinator):
    _add_preferences(2, 6)
    body = client.post(RUN_ALL, json={}, headers=coordinator).json()
    assert body["success"] is False
    assert body["semesters_processed"] == 2 and body["semesters_failed"] == 1
    assert {r["semester_id"]: r["status"] for r in body["results"]} == {2: "success", 4: "failed", 6: "success"}
    assert "Semester IV" in body["message"] and "No preferences" in body["message"]
    assert _cycles() == {2: "ALLOCATED", 4: "OPEN", 6: "ALLOCATED"}


def test_run_all_continues_after_a_crash_and_can_be_retried(client, coordinator, monkeypatch):
    _add_preferences(2, 4, 6)
    with monkeypatch.context() as patch:
        _fail_for(patch, 4)
        response = client.post(RUN_ALL, json={}, headers=coordinator)
    assert response.json()["success"] is False
    assert "secret database detail" not in response.text
    assert _allocations(2) and not _allocations(4) and _allocations(6)
    kept = _allocations(2)
    # The retry picks up only the semester that is still open.
    retry = client.post(RUN_ALL, json={}, headers=coordinator).json()
    assert retry["success"] and [r["semester_id"] for r in retry["results"]] == [4]
    assert _allocations(2) == kept and _allocations(4)


def test_run_all_fails_when_no_semester_was_allocated(client, coordinator):
    response = client.post(RUN_ALL, json={}, headers=coordinator)
    assert response.status_code == 400
    assert "No semester was allocated" in response.json()["detail"]
    assert set(_cycles().values()) == {"OPEN"}


def test_run_without_a_body_is_a_clear_error(client, coordinator):
    assert client.post(RUN, headers=coordinator).status_code == 400


def test_faculty_cannot_run_allocation(client):
    faculty = _headers("faculty")
    assert _run(client, faculty, 2).status_code == 403
    assert client.post(RUN_ALL, json={}, headers=faculty).status_code == 403
