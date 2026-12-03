DELETE FROM takes;
DELETE FROM teaches;
DELETE FROM prereq;
DELETE FROM section;
DELETE FROM student;
DELETE FROM instructor;
DELETE FROM admin;
DELETE FROM account;
DELETE FROM classroom;
DELETE FROM time_slot;
DELETE FROM course;
DELETE FROM department;
DELETE FROM building;

#7 unique buildings
INSERT INTO building (building_id, building_name) VALUES (1, 'Math and Science Building');
INSERT INTO building (building_id, building_name) VALUES (2, 'Johnson Hall');
INSERT INTO building (building_id, building_name) VALUES (3, 'McGilvery Hall');
INSERT INTO building (building_id, building_name) VALUES (4, 'Library');
INSERT INTO building (building_id, building_name) VALUES (5, 'Kent Hall');
INSERT INTO building (building_id, building_name) VALUES (6, 'Smith Hall');
INSERT INTO building (building_id, building_name) VALUES (7, 'Shepard Hall');


#5 unique departments
INSERT INTO department (department_name, budget, building_id) 
VALUES ('Arts and Sciences', 300000, 1);
INSERT INTO department (department_name, budget, building_id) 
VALUES ('Geography', 450000, 3);
INSERT INTO department (department_name, budget, building_id) 
VALUES ('Nursing', 900000, 7);
INSERT INTO department (department_name, budget, building_id) 
VALUES ('Engineering', 1000000, 6);
INSERT INTO department (department_name, budget, building_id) 
VALUES ('Fashion', 500000, 4 );

-- Seed account IDs match exactly one role table:
-- instructors: 1-8, students: 1001-1015, admin: 2001.
-- After populating, run `python src/seed_account_passwords.py` to set a shared test password.
INSERT INTO account (account_id, account_password, account_role) VALUES
(1, NULL, 'instructor'),
(2, NULL, 'instructor'),
(3, NULL, 'instructor'),
(4, NULL, 'instructor'),
(5, NULL, 'instructor'),
(6, NULL, 'instructor'),
(7, NULL, 'instructor'),
(8, NULL, 'instructor'),
(1001, NULL, 'student'),
(1002, NULL, 'student'),
(1003, NULL, 'student'),
(1004, NULL, 'student'),
(1005, NULL, 'student'),
(1006, NULL, 'student'),
(1007, NULL, 'student'),
(1008, NULL, 'student'),
(1009, NULL, 'student'),
(1010, NULL, 'student'),
(1011, NULL, 'student'),
(1012, NULL, 'student'),
(1013, NULL, 'student'),
(1014, NULL, 'student'),
(1015, NULL, 'student'),
(2001, NULL, 'admin');

#1 Admin
INSERT INTO admin (admin_id, first_name, last_name)
VALUES (2001, 'Portal', 'Administrator');

#8 Unique Instructors
INSERT INTO instructor (instructor_id, first_name, last_name, salary, department_name)
VALUES (1, 'Miranda', 'McBroom', 30000, 'Fashion');
INSERT INTO instructor (instructor_id, first_name, last_name, salary, department_name)
VALUES (2, 'Mikhail', 'Nesterenko', 1000000, 'Arts and Sciences');
INSERT INTO instructor (instructor_id, first_name, last_name, salary, department_name)
VALUES (3, 'Gregory', 'DeLozier', 31000, 'Arts and Sciences');
INSERT INTO instructor (instructor_id, first_name, last_name, salary, department_name)
VALUES (4, 'Rock', 'RockMan', 500000, 'Geography');
INSERT INTO instructor (instructor_id, first_name, last_name, salary, department_name)
VALUES (5, 'Charles', 'Xavier', 80000, 'Nursing');
INSERT INTO instructor (instructor_id, first_name, last_name, salary, department_name)
VALUES (6, 'Colin', 'Wallis', 79000, 'Engineering');
INSERT INTO instructor (instructor_id, first_name, last_name, salary, department_name)
VALUES (7, 'John', 'Pork', 67000, 'Fashion');
INSERT INTO instructor (instructor_id, first_name, last_name, salary, department_name)
VALUES (8, 'Sheldon', 'Cooper', 56000, 'Engineering');


#15 Students
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1001, 'Brian', 'Shepard', 72, 8, 'Arts and Sciences');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1002, 'Isa', 'Park', 101, NULL, 'Geography');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1003, 'Luke', 'Chojnacki', 70, 7, 'Fashion');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1004, 'Kei', 'Young', 70, 7, 'Fashion');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1005, 'Lilly', 'Smale', 108, 5, 'Engineering');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1006, 'Amy', 'Dallon', 90, 5, 'Nursing');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1007, 'Victoria', 'Dallon', 73, NULL, NULL);
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1008, 'Taylor', 'Hebert', 32, 6, 'Engineering');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1009, 'Lisa', 'Wilbourn', 112, NULL, 'Arts and Sciences');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1010, 'Steve', 'Minecraft', 1, 7, NULL);
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1011, 'J', 'Schlatt', 67, 2, 'Arts and Sciences');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1012, 'C', 'PlusPlus', 70, 1, 'Nursing');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1013, 'Will', 'Wood', 40, 3, 'Engineering');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1014, 'Rachel', 'Lindt', 5, NULL, 'Fashion');
INSERT INTO student (student_id, first_name, last_name, tot_cred, advisor_id, department_name)
VALUES (1015, 'Shigeo', 'Kageyama', 5, 8, 'Geography');

#10 courses
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('CS-101', 'Intro to Comp.Sci', 3, 'Arts and Sciences');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('CS-201', 'A whole lot of C++', 3, 'Arts and Sciences');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('CS-202', 'Design patterns', 4, 'Arts and Sciences');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('ENG-103', 'Something about Planes', 2, 'Engineering');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('ENG-104', 'Something about building cars', 3, 'Engineering');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('GEO-200', 'Complex Rocks', 3, 'Geography');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('GEO-201', 'Maps actually', 4, 'Geography');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('MD-101', 'How to heal people', 2, 'Nursing');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('MD-102', 'Necromancy', 3, 'Nursing');
INSERT INTO course (course_id, title, credits, department_name)
VALUES ('FSH-001', 'The Only Fashion Course', 5, 'Fashion');


#5 prereqs
INSERT INTO prereq (course_id, prereq_id) VALUES ('CS-201', 'CS-101');
INSERT INTO prereq (course_id, prereq_id) VALUES ('CS-202', 'CS-201');
INSERT INTO prereq (course_id, prereq_id) VALUES ('ENG-104', 'ENG-103');
INSERT INTO prereq (course_id, prereq_id) VALUES ('GEO-201', 'GEO-200');
INSERT INTO prereq (course_id, prereq_id) VALUES ('MD-102', 'MD-101');

#15 classrooms
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (1, 123, 1, 50);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (2, 205, 1, 200);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (3, 300, 2, 400);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (4, 202, 3, 100);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (5, 230, 3, 120);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity)
 VALUES (6, 507, 4, 30);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (7, 608, 4, 40);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (8, 900, 4, 20);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (9, 121, 5, 50);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity)
 VALUES (10, 122, 5, 50);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (11, 123, 5, 50);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity)
 VALUES (12, 111, 6, 45);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (13, 213, 6, 55);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity)
 VALUES (14, 100, 7, 200);
INSERT INTO classroom (classroom_id, room_number, building_id, capacity) 
VALUES (15, 104, 1, 60);


#10 time slots
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute)
VALUES (1, 'Monday', 9, 0, 10, 15);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute) 
VALUES (2, 'Monday', 10, 30, 11, 45);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute) 
VALUES (3, 'Tuesday', 2, 0, 3, 15);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute) 
VALUES (4, 'Tuesday', 3, 30, 4, 45);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute) 
VALUES (5, 'Wednesday', 9, 0, 10, 15);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute) 
VALUES (6, 'Wednesday', 10, 30, 11, 45);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute) 
VALUES (7, 'Thursday', 12, 0, 1, 15);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute) 
VALUES (8, 'Thursday', 2, 45, 4, 0);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute) 
VALUES (9, 'Friday', 9, 0, 10, 15);
INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute)
VALUES (10, 'Friday', 10, 30, 11, 45);


#36 sections
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (1, 'CS-101', 'Fall', 2026, 1);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (2, 'CS-101', 'Fall', 2026, 4);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (3, 'CS-201', 'Fall', 2026, 2);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (4, 'CS-201', 'Fall', 2026, 8);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (5, 'CS-202', 'Fall', 2026, 9);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (6, 'ENG-103', 'Fall', 2026, 3);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (7, 'ENG-103', 'Fall', 2026, 1);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (8, 'ENG-104', 'Fall', 2026, 5);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (9, 'ENG-104', 'Fall', 2026, 4);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (10, 'GEO-200', 'Fall', 2026, 6);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (11, 'GEO-201', 'Fall', 2026, 7);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (12, 'GEO-201', 'Fall', 2026, 2);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (13, 'MD-101', 'Fall', 2026, 8);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (14, 'MD-101', 'Fall', 2026, 4);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (15, 'MD-101', 'Fall', 2026, 10);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (16, 'MD-102', 'Fall', 2026, 9);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (17, 'FSH-001', 'Fall', 2026, 6);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (18, 'FSH-001', 'Fall', 2026, 3);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (19, 'CS-101', 'Spring', 2027, 4);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (20, 'CS-101', 'Spring', 2027, 7);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (21, 'CS-201', 'Spring', 2027, 10);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (22, 'CS-201', 'Spring', 2027, 2);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (23, 'CS-202', 'Spring', 2027, 6);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (24, 'ENG-103', 'Spring', 2027, 4);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (25, 'ENG-103', 'Spring', 2027, 8);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (26, 'ENG-104', 'Spring', 2027, 10);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (27, 'ENG-104', 'Spring', 2027, 3);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (28, 'GEO-200', 'Spring', 2027, 8);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (29, 'GEO-201', 'Spring', 2027, 6);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (30, 'GEO-201', 'Spring', 2027, 1);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (31, 'MD-101', 'Spring', 2027, 1);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (32, 'MD-101', 'Spring', 2027, 3);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (33, 'MD-101', 'Spring', 2027, 7);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (34, 'MD-102', 'Spring', 2027, 4);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (35, 'FSH-001', 'Spring', 2027, 5);
INSERT INTO section (section_id, course_id, semester, year, time_slot_id) 
VALUES (36, 'FSH-001', 'Spring', 2027, 7);



INSERT INTO takes (student_id, section_id, grade) VALUES (1001, 1, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1001, 3, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1001, 6, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1002, 2, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1002, 8, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1002, 10, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1003, 11, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1003, 13, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1003, 5, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1004, 15, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1004, 7, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1004, 12, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1005, 19, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1005, 23, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1005, 27, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1006, 21, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1006, 29, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1006, 31, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1007, 20, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1007, 25, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1007, 34, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1008, 22, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1008, 26, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1008, 30, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1009, 4, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1009, 10, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1009, 16, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1010, 24, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1010, 28, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1010, 35, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1011, 1, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1011, 8, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1011, 11, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1012, 31, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1012, 34, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1012, 35, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1013, 3, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1013, 6, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1013, 17, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1014, 20, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1014, 27, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1014, 29, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1015, 2, 'A');
INSERT INTO takes (student_id, section_id, grade) VALUES (1015, 13, 'B');
INSERT INTO takes (student_id, section_id, grade) VALUES (1015, 5, 'A');




INSERT INTO teaches (instructor_id, section_id) VALUES (1, 1);
INSERT INTO teaches (instructor_id, section_id) VALUES (4, 2);
INSERT INTO teaches (instructor_id, section_id) VALUES (2, 3);
INSERT INTO teaches (instructor_id, section_id) VALUES (8, 4);
INSERT INTO teaches (instructor_id, section_id) VALUES (1, 5);
INSERT INTO teaches (instructor_id, section_id) VALUES (3, 6);
INSERT INTO teaches (instructor_id, section_id) VALUES (2, 7);
INSERT INTO teaches (instructor_id, section_id) VALUES (5, 8);
INSERT INTO teaches (instructor_id, section_id) VALUES (5, 9);
INSERT INTO teaches (instructor_id, section_id) VALUES (6, 10);
INSERT INTO teaches (instructor_id, section_id) VALUES (7, 11);
INSERT INTO teaches (instructor_id, section_id) VALUES (3, 12);
INSERT INTO teaches (instructor_id, section_id) VALUES (1, 13);
INSERT INTO teaches (instructor_id, section_id) VALUES (6, 14);
INSERT INTO teaches (instructor_id, section_id) VALUES (2, 15);
INSERT INTO teaches (instructor_id, section_id) VALUES (2, 16);
INSERT INTO teaches (instructor_id, section_id) VALUES (7, 17);
INSERT INTO teaches (instructor_id, section_id) VALUES (4, 18);

INSERT INTO teaches (instructor_id, section_id) VALUES (3, 19);
INSERT INTO teaches (instructor_id, section_id) VALUES (8, 20);
INSERT INTO teaches (instructor_id, section_id) VALUES (3, 21);
INSERT INTO teaches (instructor_id, section_id) VALUES (4, 22);
INSERT INTO teaches (instructor_id, section_id) VALUES (8, 23);
INSERT INTO teaches (instructor_id, section_id) VALUES (1, 24);
INSERT INTO teaches (instructor_id, section_id) VALUES (2, 25);
INSERT INTO teaches (instructor_id, section_id) VALUES (4, 26);
INSERT INTO teaches (instructor_id, section_id) VALUES (5, 27);
INSERT INTO teaches (instructor_id, section_id) VALUES (3, 28);
INSERT INTO teaches (instructor_id, section_id) VALUES (1, 29);
INSERT INTO teaches (instructor_id, section_id) VALUES (3, 30);
INSERT INTO teaches (instructor_id, section_id) VALUES (4, 31);
INSERT INTO teaches (instructor_id, section_id) VALUES (6, 32);
INSERT INTO teaches (instructor_id, section_id) VALUES (1, 33);
INSERT INTO teaches (instructor_id, section_id) VALUES (2, 34);
INSERT INTO teaches (instructor_id, section_id) VALUES (6, 35);
INSERT INTO teaches (instructor_id, section_id) VALUES (4, 36);
