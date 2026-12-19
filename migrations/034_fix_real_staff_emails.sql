-- Migration 034: originally set every staff member's real university email.
--
-- The addresses were removed from version control (personal data). Real
-- addresses live only in the production database, where this migration has
-- already been applied, and are managed from the HOD "Staff Emails" page.
-- On a fresh database, staff keep the emp_code-derived addresses from 033.
--
-- Intentionally a no-op; kept so the migration sequence stays unchanged.
SELECT 1;
