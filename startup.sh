#!/bin/sh
set -e

echo "Testing DB connection..."
psql $DATABASE_URL -c "SELECT 1;" || { echo "DB CONNECTION FAILED"; exit 1; }

echo "Checking Python imports..."
python app/startup_check.py || { echo "IMPORT CHECK FAILED - see above"; exit 1; }

echo "Running database migrations..."

# Each migration runs at most once per database. Before this ledger existed,
# every file below re-ran on every container start, which (among other things)
# deleted all faculty preferences (032), reopened the selection window (032)
# and overwrote staff emails edited by the HOD (033/034).
MIGRATIONS="
schema.sql
002_window_lifecycle.sql
003_seed_minimal.sql
004_seed_demo.sql
005_workload_schema.sql
006_academic_seed.sql
007_faculty_seed.sql
008_admin_override_schema.sql
009_window_audit_types.sql
010_academic_cycle_support.sql
011_update_staff_emails.sql
011b_workload_snapshot.sql
012_fix_audit_constraint.sql
013_single_active_cycle.sql
014_fix_allocation_pipeline.sql
015_fix_preference_constraint.sql
016_semester_state_management.sql
017_add_role_column.sql
019_final_fixed.sql
019_real_subjects_final.sql
020_real_faculty.sql
021_semester_specific_cycles.sql
022_fix_production_data.sql
023_fix_active_cycle.sql
024_fix_preference_window.sql
025_open_all_even_cycles.sql
026_odd_semester_subjects.sql
027_cleanup_odd_semester_offerings.sql
028_cleanup_duplicates.sql
029_cleanup_duplicate_offerings.sql
030_odd_semester_subjects.sql
031_fix_odd_semester_offerings.sql
032_clear_test_preferences.sql
033_fix_staff_emails.sql
034_fix_real_staff_emails.sql
035_fix_audit_log_constraint.sql
036_add_curriculum_year.sql
037_fix_ct_program_names.sql
038_set_missing_curriculum_years.sql
039_fix_staff_roles.sql
"

psql $DATABASE_URL -q -c "CREATE TABLE IF NOT EXISTS schema_migrations (
    filename   TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);"

# Any failed ledger query aborts the start-up rather than being read as
# "not applied", which would re-run destructive migrations.
ledger_rows=$(psql $DATABASE_URL -v ON_ERROR_STOP=1 -tA -c "SELECT count(*) FROM schema_migrations;") \
    || { echo "LEDGER CHECK FAILED"; exit 1; }
has_staff=$(psql $DATABASE_URL -v ON_ERROR_STOP=1 -tA -c "SELECT to_regclass('public.staff') IS NOT NULL;") \
    || { echo "LEDGER CHECK FAILED"; exit 1; }

if [ "$ledger_rows" = "0" ] && [ "$has_staff" = "t" ]; then
    # Existing database (e.g. production) that was migrated by the old
    # run-everything-on-boot script: every listed file has already been
    # applied, so record them without running them again.
    echo "Existing database without migration ledger: recording baseline"
    # One statement, so the baseline is recorded completely or not at all.
    values=""
    for f in $MIGRATIONS; do
        values="$values${values:+,}('$f')"
    done
    psql $DATABASE_URL -v ON_ERROR_STOP=1 -q -c "INSERT INTO schema_migrations (filename) VALUES $values ON CONFLICT DO NOTHING;" \
        || { echo "BASELINE FAILED"; exit 1; }
fi

run_migration() {
    applied=$(psql $DATABASE_URL -v ON_ERROR_STOP=1 -tA -c "SELECT 1 FROM schema_migrations WHERE filename = '$1';") \
        || { echo "LEDGER CHECK FAILED for $1"; exit 1; }
    if [ "$applied" = "1" ]; then
        echo "Already applied: $1"
        return 0
    fi
    echo "Running $1..."
    if psql $DATABASE_URL -f migrations/$1; then
        psql $DATABASE_URL -q -c "INSERT INTO schema_migrations (filename) VALUES ('$1') ON CONFLICT DO NOTHING;"
        echo "OK: $1"
    else
        echo "SKIP: $1 (failed; will be retried on next start)"
    fi
}

for f in $MIGRATIONS; do
    run_migration "$f"
done

echo "All migrations done. Starting server..."
# Use PORT from environment, default to 8000 if not set
PORT=${PORT:-8000}
exec uvicorn app.main:app --host 0.0.0.0 --port $PORT
