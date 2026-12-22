-- ============================================================================
-- Migration 040: one approved workload snapshot per semester
--
-- Migration 021 replaced ODD/EVEN cycles with one cycle per semester, and the
-- report code followed, but workload_snapshot kept only semester_type. Reading
-- or writing a snapshot therefore fails with: column "semester_id" does not exist.
--
-- semester_type is kept (still NOT NULL) and is written alongside semester_id.
--
-- All or nothing: a snapshot that already exists cannot be mapped from
-- ODD/EVEN to one semester, so SET NOT NULL fails and everything rolls back.
-- ============================================================================

BEGIN;

ALTER TABLE workload_snapshot ADD COLUMN semester_id BIGINT;
ALTER TABLE workload_snapshot ALTER COLUMN semester_id SET NOT NULL;
ALTER TABLE workload_snapshot
    ADD CONSTRAINT fk_snapshot_semester
    FOREIGN KEY (semester_id) REFERENCES semester(id) ON DELETE RESTRICT;

-- The old unique index allowed one snapshot per ODD/EVEN group, which would
-- reject the second and third semester of a group.
DROP INDEX uq_snapshot_cycle;
DROP INDEX idx_snapshot_lookup;
CREATE UNIQUE INDEX uq_snapshot_cycle
    ON workload_snapshot(academic_year, semester_id);

COMMIT;
