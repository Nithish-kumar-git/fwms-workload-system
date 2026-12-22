"""
Final Approval workflow tests against a real PostgreSQL schema.

They rebuild the schema from startup.sh's migration list, so they only run when
DATABASE_URL names a local database ending in "_test". The database is wiped.
"""

import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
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

STATUS = "/api/reports/pipeline-status"
APPROVE = "/api/reports/approve-workload"
EXCEL = "/api/reports/export/master-workload.xlsx"
PDF = "/api/reports/export/workload.pdf"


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
def hod():
    return _headers("hod")


def _allocate(semester_id):
    """One faculty member with one preference and one allocated subject."""
    _sql(
        """WITH o AS (SELECT so.id, so.old_academic_cycle_id AS old_id, c.id AS cycle_id
                      FROM subject_offering so
                      JOIN cycle c ON c.semester_id = so.semester_id
                                  AND c.academic_year_id = so.academic_year_id
                      WHERE so.semester_id = :sem ORDER BY so.id LIMIT 1),
                s AS (SELECT id FROM staff WHERE emp_code IS NOT NULL AND is_active ORDER BY id LIMIT 1),
                p AS (INSERT INTO faculty_preference
                        (staff_id, subject_offering_id, preference_number, old_academic_cycle_id, cycle_id)
                      SELECT s.id, o.id, :sem / 2, o.old_id, o.cycle_id FROM s, o)
           INSERT INTO allocation (staff_id, subject_offering_id, l_assigned, t_assigned, p_assigned,
                                   old_academic_cycle_id, cycle_id)
           SELECT s.id, o.id, 3, 0, 0, o.old_id, o.cycle_id FROM s, o""",
        sem=semester_id,
    )
    _sql("UPDATE cycle SET status = 'ALLOCATED' WHERE semester_id = :sem AND status = 'OPEN'", sem=semester_id)


def test_status_loads_before_anything_is_submitted(client, hod):
    response = client.get(STATUS, headers=hod)
    assert response.status_code == 200
    body = response.json()
    assert (body["preferences_submitted"], body["allocation_complete"], body["hod_approved"]) == (False,) * 3


def test_status_reports_allocation_waiting_for_approval(client, hod):
    _allocate(4)
    body = client.get(STATUS, headers=hod).json()
    assert body["semester_id"] == 4
    assert body["preferences_submitted"] and body["allocation_complete"]
    assert not body["hod_approved"]


def test_approve_freezes_and_exports(client, hod):
    _allocate(2)
    approved = client.post(APPROVE, headers=hod)
    assert approved.status_code == 200
    body = client.get(STATUS, headers=hod).json()
    assert body["hod_approved"] and body["is_locked"]
    assert body["snapshot_id"] == approved.json()["snapshot_id"]
    assert _sql("SELECT semester_id, semester_type FROM workload_snapshot") == [(2, "EVEN")]
    assert _sql("SELECT status FROM cycle WHERE semester_id = 2") == [("FROZEN",)]
    assert client.get(EXCEL, headers=hod).content.startswith(b"PK")
    assert client.get(PDF, headers=hod).content.startswith(b"%PDF")


def test_each_semester_of_a_group_can_be_approved(client, hod):
    for semester_id in (2, 4, 6):
        _allocate(semester_id)
        assert client.get(STATUS, headers=hod).json()["hod_approved"] is False
        assert client.post(APPROVE, headers=hod).json()["semester_id"] == semester_id
        assert client.get(STATUS, headers=hod).json()["semester_id"] == semester_id
    assert _sql("SELECT semester_id FROM workload_snapshot ORDER BY 1") == [(2,), (4,), (6,)]


def test_approving_twice_does_not_freeze_the_next_semester(client, hod):
    _allocate(2)
    first = client.post(APPROVE, headers=hod).json()
    second = client.post(APPROVE, headers=hod).json()
    assert second["already_existed"] and second["snapshot_id"] == first["snapshot_id"]
    assert _sql("SELECT status FROM cycle WHERE semester_id IN (4, 6)") == [("OPEN",), ("OPEN",)]


def test_outdated_page_cannot_approve_another_semester(client, hod):
    _allocate(2)
    _allocate(4)
    assert client.post(APPROVE, params={"semester_id": 2}, headers=hod).json()["semester_id"] == 2
    stale = client.post(APPROVE, params={"semester_id": 2}, headers=hod)
    assert stale.status_code == 400
    assert _sql("SELECT semester_id FROM workload_snapshot") == [(2,)]
    assert client.post(APPROVE, params={"semester_id": 4}, headers=hod).json()["semester_id"] == 4


def test_cannot_approve_without_allocation(client, hod):
    assert client.post(APPROVE, headers=hod).status_code == 400
    _sql("UPDATE cycle SET status = 'ALLOCATED' WHERE semester_id = 2")
    assert client.post(APPROVE, headers=hod).status_code == 400
    assert _sql("SELECT count(*) FROM workload_snapshot") == [(0,)]


def test_roles(client):
    faculty, coordinator = _headers("faculty"), _headers("tt_coordinator")
    assert client.get(STATUS, headers=faculty).status_code == 403
    assert client.get(STATUS, headers=coordinator).status_code == 200
    assert client.post(APPROVE, headers=coordinator).status_code == 403


def test_workload_summary_loads(client, hod):
    response = client.get("/api/admin/workload-summary", headers=hod)
    assert response.status_code == 200
    assert response.json()["total_faculty"] > 0


def _submit_preference(client, semester_id, preference_number):
    """Submit through the API as a faculty member who is not a class teacher."""
    from app.auth.jwt_utils import create_jwt

    staff_id, email, name = _sql(
        """SELECT id, email, name FROM staff WHERE role = 'faculty' AND is_active
           AND emp_code IS NOT NULL AND NOT is_class_teacher ORDER BY id LIMIT 1"""
    )[0]
    offering_id = _sql(
        "SELECT id FROM subject_offering WHERE semester_id = :sem AND is_active ORDER BY id DESC LIMIT 1",
        sem=semester_id,
    )[0][0]
    headers = {"Authorization": f"Bearer {create_jwt(staff_id, email, name, 'faculty')}"}
    return client.post(
        "/api/preferences",
        json={"subject_offering_id": offering_id, "preference_number": preference_number},
        headers=headers,
    )


def _open_preference_window(client):
    _sql("UPDATE selection_window SET status = 'CLOSED' WHERE status = 'OPEN'")
    now = datetime.now(timezone.utc)
    response = client.post(
        "/api/pref-window/open",
        json={
            "academic_year": "2025-2026",
            "semester_id": 2,
            "start_time": (now - timedelta(hours=1)).isoformat(),
            "end_time": (now + timedelta(days=1)).isoformat(),
        },
        headers=_headers("tt_coordinator"),
    )
    assert response.status_code == 200


def test_faculty_preferences_before_and_after_an_approval(client, hod):
    _open_preference_window(client)
    assert _submit_preference(client, 2, 1).status_code == 200
    _allocate(2)
    assert client.post(APPROVE, headers=hod).status_code == 200
    # Semester IV is still open, so submissions continue.
    assert _submit_preference(client, 4, 2).status_code == 200
    assert _sql(
        """SELECT so.semester_id FROM faculty_preference fp
           JOIN subject_offering so ON so.id = fp.subject_offering_id
           WHERE fp.preference_number = 2 AND so.semester_id = 4"""
    )
