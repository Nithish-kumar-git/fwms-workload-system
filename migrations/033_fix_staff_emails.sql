-- ============================================================================
-- Migration 033: Fix Staff Emails for Google OAuth Login
-- Purpose: Update staff emails from @faculty.local to @hindustanuniv.ac.in
-- ============================================================================

BEGIN;

-- (Hard-coded real addresses for the HOD and TT coordinator were removed
-- from version control; see 034.)

-- Derive every staff email from emp_code
-- Pattern: lowercase(emp_code) + '@hindustanuniv.ac.in'
-- Example: MCT49 -> mct49@hindustanuniv.ac.in
UPDATE staff 
SET email = LOWER(emp_code) || '@hindustanuniv.ac.in'
WHERE emp_code IS NOT NULL;

-- Verify results
SELECT id, emp_code, name, email, role 
FROM staff 
WHERE is_active = true
ORDER BY id 
LIMIT 10;

COMMIT;

-- ============================================================================
-- END OF MIGRATION 033
-- ============================================================================
