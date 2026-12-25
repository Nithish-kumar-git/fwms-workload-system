-- SYNTHETIC ONLY. Adds a fuller fictional department on top of demo/fixtures.sql.
-- Apply once as schema owner. Purely additive: it never updates or deletes rows.
-- Names, codes and timetables are invented; nothing is copied from the institution.
DO $$
DECLARE
    v_cycle integer; v_year integer; v_year_name text; v_sem bigint; r record;
BEGIN
    IF current_database() NOT IN ('fwms_demo','fwms_demo_test')
       OR NOT EXISTS (SELECT 1 FROM fwms_demo_meta.environment WHERE purpose='synthetic-only' AND schema_version=1) THEN
        RAISE EXCEPTION 'Refusing showcase load: not the verified synthetic demo database';
    END IF;
    IF EXISTS (SELECT 1 FROM public.staff WHERE emp_code = 'SYN103') THEN
        RAISE EXCEPTION 'Showcase data already loaded';
    END IF;
    SELECT c.id, ay.id, ay.name, c.semester_id INTO STRICT v_cycle, v_year, v_year_name, v_sem
    FROM public.cycle c JOIN public.academic_year ay ON ay.id = c.academic_year_id
    JOIN public.semester s ON s.id = c.semester_id
    WHERE c.status = 'OPEN' AND s.label = 'II';

    -- Norms follow the application rule: Professor 12h, Associate 14h, Assistant 16h.
    INSERT INTO public.staff (email,name,emp_code,role,is_coordinator,designation,shift,tch_norm,total_workload_norm)
    SELECT 'synthetic-' || lower(v.n) || '@demo.example.com', v.n || ' (Synthetic)', v.code, 'faculty', false, v.d, v.sh,
           CASE v.d WHEN 'Professor' THEN 12 WHEN 'Associate Professor' THEN 14 ELSE 16 END,
           CASE v.d WHEN 'Professor' THEN 12 WHEN 'Associate Professor' THEN 14 ELSE 16 END
    FROM (VALUES
        ('Gamma','SYN103','Professor','SHIFT1'),          ('Delta','SYN104','Professor','SHIFT1+SHIFT2'),
        ('Epsilon','SYN105','Associate Professor','SHIFT1'),('Zeta','SYN106','Associate Professor','SHIFT1'),
        ('Eta','SYN107','Associate Professor','SHIFT2'),  ('Theta','SYN108','Associate Professor','SHIFT1+SHIFT2'),
        ('Iota','SYN109','Assistant Professor','SHIFT1'), ('Kappa','SYN110','Assistant Professor','SHIFT1'),
        ('Lambda','SYN111','Assistant Professor','SHIFT1'),('Mu','SYN112','Assistant Professor','SHIFT1'),
        ('Nu','SYN113','Assistant Professor','SHIFT1'),   ('Xi','SYN114','Assistant Professor','SHIFT1'),
        ('Omicron','SYN115','Assistant Professor','SHIFT2'),('Pi','SYN116','Assistant Professor','SHIFT2'),
        ('Rho','SYN117','Assistant Professor','SHIFT2'),  ('Sigma','SYN118','Assistant Professor','SHIFT2'),
        ('Tau','SYN119','Assistant Professor','SHIFT1+SHIFT2'),('Upsilon','SYN120','Assistant Professor','SHIFT1+SHIFT2')
    ) AS v(n,code,d,sh);

    INSERT INTO public.program(name,ug_pg) VALUES
        ('Demo MCA General','PG'),('Demo MCA Cyber Security','PG'),('Demo BCA','UG'),('Demo BSc Computer Science','UG');
    INSERT INTO public.section(label,student_strength,shift) VALUES ('B',45,1),('A',40,2),('B',35,2);

    CREATE TEMP TABLE showcase_course(prog text, code text, name text, l int, t int, p int, credits int, cat text) ON COMMIT DROP;
    INSERT INTO showcase_course VALUES
        ('Demo MCA General','SYN-MG201','Advanced Database Systems',3,1,0,4,'PC'),
        ('Demo MCA General','SYN-MG202','Machine Learning Foundations',3,0,2,4,'PC'),
        ('Demo MCA General','SYN-MG203','Software Engineering Practice',3,0,0,3,'PC'),
        ('Demo MCA General','SYN-MG204','Business Analytics',3,0,0,3,'PE'),
        ('Demo MCA General','SYN-MG205','Full Stack Development Lab',0,0,4,2,'PC'),
        ('Demo MCA General','SYN-MG206','Research Methodology',3,0,0,3,'SE'),
        ('Demo MCA Cyber Security','SYN-MC201','Network Security',3,1,0,4,'PC'),
        ('Demo MCA Cyber Security','SYN-MC202','Applied Cryptography',3,1,0,4,'PC'),
        ('Demo MCA Cyber Security','SYN-MC203','Digital Forensics',3,0,2,4,'PC'),
        ('Demo MCA Cyber Security','SYN-MC204','Secure Coding',3,0,0,3,'PE'),
        ('Demo MCA Cyber Security','SYN-MC205','Security Operations Lab',0,0,4,2,'PC'),
        ('Demo BCA','SYN-BC201','Data Structures',3,1,0,4,'PC'),
        ('Demo BCA','SYN-BC202','Operating Systems',3,0,0,3,'PC'),
        ('Demo BCA','SYN-BC203','Discrete Mathematics',3,1,0,4,'BS'),
        ('Demo BCA','SYN-BC204','Web Technologies',2,0,2,3,'PC'),
        ('Demo BCA','SYN-BC205','Data Structures Lab',0,0,4,2,'PC'),
        ('Demo BCA','SYN-BC206','Professional Communication',3,0,0,3,'HS'),
        ('Demo BSc Computer Science','SYN-BS201','Object Oriented Programming',3,0,2,4,'PC'),
        ('Demo BSc Computer Science','SYN-BS202','Computer Organisation',3,0,0,3,'PC'),
        ('Demo BSc Computer Science','SYN-BS203','Statistics for Computing',3,1,0,4,'BS'),
        ('Demo BSc Computer Science','SYN-BS204','Python for Data Analysis',2,0,2,3,'SE'),
        ('Demo BSc Computer Science','SYN-BS205','Programming Lab',0,0,4,2,'PC');
    INSERT INTO public.subject(code,name,l,t,p,credits,tch,course_category,course_type,curriculum_year)
    SELECT code,name,l,t,p,credits,l+t+p,cat,CASE WHEN l=0 THEN 'LAB' ELSE 'THEORY' END,'2022' FROM showcase_course ORDER BY code;

    -- Four sections per programme: A and B in each shift.
    INSERT INTO public.subject_offering(subject_id,program_id,semester_id,section_id,shift,student_strength,academic_year,academic_year_id)
    SELECT s.id,p.id,v_sem,sec.id,sec.shift,sec.student_strength,v_year_name,v_year
    FROM showcase_course sc JOIN public.subject s ON s.code=sc.code JOIN public.program p ON p.name=sc.prog
    CROSS JOIN public.section sec
    ORDER BY p.id, sec.id, s.code;

    -- Ranked preferences: each person ranks distinct courses taught in a shift they can work.
    -- The database allows one person per (offering, rank), as in the live rules.
    FOR r IN SELECT st.id AS sid, st.emp_code, st.shift, k.rank
             FROM public.staff st CROSS JOIN generate_series(1,5) AS k(rank)
             WHERE st.role='faculty' AND NOT (st.emp_code='SYN101' AND k.rank=1)
             ORDER BY k.rank, st.emp_code
    LOOP
        INSERT INTO public.faculty_preference(staff_id,subject_offering_id,preference_number,cycle_id,old_academic_cycle_id)
        SELECT r.sid, so.id, r.rank, v_cycle, v_cycle
        FROM public.subject_offering so JOIN public.subject s ON s.id=so.subject_id
        WHERE so.semester_id=v_sem AND so.academic_year_id=v_year AND s.code NOT IN ('SYN-CS101','SYN-CS102')
          AND (r.shift='SHIFT1+SHIFT2' OR r.shift='SHIFT'||so.shift)
          AND NOT EXISTS (SELECT 1 FROM public.faculty_preference f WHERE f.subject_offering_id=so.id
                          AND f.preference_number=r.rank AND f.cycle_id=v_cycle)
          AND NOT EXISTS (SELECT 1 FROM public.faculty_preference f JOIN public.subject_offering o ON o.id=f.subject_offering_id
                          WHERE f.staff_id=r.sid AND f.cycle_id=v_cycle AND o.subject_id=so.subject_id)
        ORDER BY md5(r.emp_code || ':' || r.rank || ':' || s.code || ':' || so.section_id) LIMIT 1;
    END LOOP;
END $$;
