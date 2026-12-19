-- Migration 020: Real faculty data from EVEN SEM 2025-2026 Excel
-- Staff email addresses were removed from this file (personal data). Real
-- addresses live only in the production database and are managed from the
-- HOD "Staff Emails" page.
BEGIN;
UPDATE staff SET designation='HOD', shift='SHIFT1', tch_norm=10.0, is_class_teacher=true, ct_program='MCA', ct_section='A', ct_semester='II', role='hod' WHERE emp_code='MCT44';
UPDATE staff SET designation='Professor', shift='SHIFT1', tch_norm=14.0, is_class_teacher=true, ct_program='MCA', ct_section='A', ct_semester='IV', role='faculty' WHERE emp_code='MCT50';
UPDATE staff SET designation='Professor', shift='SHIFT1', tch_norm=10.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCT68';
UPDATE staff SET designation='Associate Professor', shift='SHIFT1', tch_norm=14.0, is_class_teacher=true, ct_program='BCA', ct_section='A', ct_semester='VI', role='faculty' WHERE emp_code='MCT61';
UPDATE staff SET designation='Associate Professor', shift='SHIFT1+SHIFT2', tch_norm=14.0, is_class_teacher=true, ct_program='BCA', ct_section='A', ct_semester='VI', role='faculty' WHERE emp_code='MCT69';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=8.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='CNS02';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=14.0, is_class_teacher=true, ct_program='MCA', ct_section='B', ct_semester='II', role='tt_coordinator' WHERE emp_code='MCT48';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='A', ct_semester='II', role='faculty' WHERE emp_code='MCT49';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT2', tch_norm=16.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCT54';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=14.0, is_class_teacher=true, ct_program='BCA', ct_section='B', ct_semester='VI', role='faculty' WHERE emp_code='MCT65';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=16.0, is_class_teacher=true, ct_program='MCA', ct_section='B', ct_semester='IV', role='faculty' WHERE emp_code='MCT39';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='A', ct_semester='IV', role='faculty' WHERE emp_code='MCT60';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='C', ct_semester='IV', role='faculty' WHERE emp_code='MCT53';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT2', tch_norm=14.0, is_class_teacher=true, ct_program='BCA', ct_section='E', ct_semester='II', role='faculty' WHERE emp_code='MCT58';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='B', ct_semester='IV', role='faculty' WHERE emp_code='MCT63';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=16.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCT59';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=16.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCT73';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT2', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='B', ct_semester='VI', role='faculty' WHERE emp_code='LAT74';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT2', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='B', ct_semester='IV', role='faculty' WHERE emp_code='MCT71';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1+SHIFT2', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='A', ct_semester='IV', role='faculty' WHERE emp_code='MCT70';
UPDATE staff SET designation='Associate Professor', shift='SHIFT1+SHIFT2', tch_norm=14.0, is_class_teacher=true, ct_program='BCA', ct_section='D', ct_semester='II', role='faculty' WHERE emp_code='MCT78';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1+SHIFT2', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='B', ct_semester='II', role='faculty' WHERE emp_code='MCT77';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1+SHIFT2', tch_norm=16.0, is_class_teacher=true, ct_program='BCA', ct_section='C', ct_semester='II', role='faculty' WHERE emp_code='MCT76';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT1', tch_norm=16.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCT79';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT2', tch_norm=16.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCT75';
UPDATE staff SET designation='Professor', shift='SHIFT1', tch_norm=8.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCT01';
UPDATE staff SET designation='Associate Professor', shift='SHIFT1', tch_norm=8.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCT42';
UPDATE staff SET designation='Assistant Professor', shift='SHIFT2', tch_norm=8.0, is_class_teacher=false, ct_program=NULL, ct_section=NULL, ct_semester=NULL, role='faculty' WHERE emp_code='MCP04';
COMMIT;