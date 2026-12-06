DELIMITER //

CREATE PROCEDURE add_instructor(
IN account_password_hash VARCHAR(255),
IN first_name VARCHAR(30),
IN last_name VARCHAR(30),
IN salary NUMERIC(8,2),
IN department_name VARCHAR(30)
)
BEGIN
    DECLARE new_instructor_id INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    IF account_password_hash IS NULL OR account_password_hash = '' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A password hash is required';
    END IF;

    START TRANSACTION;
    INSERT INTO account (account_password, account_role)
    VALUES (account_password_hash, 'instructor');
    SET new_instructor_id = LAST_INSERT_ID();

    INSERT INTO instructor (
        instructor_id,
        first_name,
        last_name,
        salary,
        department_name
    )
    VALUES (
        new_instructor_id,
        first_name,
        last_name,
        salary,
        department_name
    );
    COMMIT;

    SELECT new_instructor_id AS instructor_id;
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE add_admin(
IN account_password_hash VARCHAR(255),
IN first_name VARCHAR(30),
IN last_name VARCHAR(30)
)
BEGIN
    DECLARE new_admin_id INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    IF account_password_hash IS NULL OR account_password_hash = '' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A password hash is required';
    END IF;

    START TRANSACTION;
    INSERT INTO account (account_password, account_role)
    VALUES (account_password_hash, 'admin');
    SET new_admin_id = LAST_INSERT_ID();

    INSERT INTO admin (admin_id, first_name, last_name)
    VALUES (new_admin_id, first_name, last_name);
    COMMIT;

    SELECT new_admin_id AS admin_id;
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE get_instructors(
)
BEGIN
SELECT * FROM instructor;
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE update_instructor_salary(
IN instructor_id_input BIGINT UNSIGNED,
IN new_salary NUMERIC(8,2)
)
BEGIN
UPDATE instructor
SET salary = new_salary WHERE instructor_id = instructor_id_input;
END //

DELIMITER ;
DELIMITER //

CREATE PROCEDURE delete_instructor(
IN instructor_id_ INT
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;
    UPDATE student SET advisor_id = NULL WHERE advisor_id = instructor_id_;
    DELETE FROM teaches WHERE instructor_id = instructor_id_;
    DELETE FROM instructor WHERE instructor_id = instructor_id_;
    DELETE FROM account
    WHERE account_id = instructor_id_ AND account_role = 'instructor';
    COMMIT;
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE delete_admin(
IN admin_id_input INT
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;
    DELETE FROM admin WHERE admin_id = admin_id_input;
    DELETE FROM account
    WHERE account_id = admin_id_input AND account_role = 'admin';
    COMMIT;
END //

DELIMITER ;



DELIMITER //

CREATE PROCEDURE add_student(
IN account_password_hash VARCHAR(255),
IN first_name VARCHAR(30),
IN last_name VARCHAR(30),
IN tot_cred NUMERIC(3,0),
IN advisor_id INT,
IN department_name VARCHAR(30)
)
BEGIN
    DECLARE new_student_id INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    IF account_password_hash IS NULL OR account_password_hash = '' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A password hash is required';
    END IF;

    START TRANSACTION;
    INSERT INTO account (account_password, account_role)
    VALUES (account_password_hash, 'student');
    SET new_student_id = LAST_INSERT_ID();

    INSERT INTO student (
        student_id,
        first_name,
        last_name,
        tot_cred,
        advisor_id,
        department_name
    )
    VALUES (
        new_student_id,
        first_name,
        last_name,
        tot_cred,
        advisor_id,
        department_name
    );
    COMMIT;

    SELECT new_student_id AS student_id;
END //

DELIMITER ;


DELIMITER //
CREATE PROCEDURE get_students(
)
BEGIN
SELECT student_id, first_name, last_name,
       tot_cred, advisor_id, department_name
FROM student;
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE update_student_credits(
IN student_id_input BIGINT UNSIGNED,
IN new_tot_cred NUMERIC(3,0)
)
BEGIN
UPDATE student SET tot_cred = new_tot_cred WHERE student_id = student_id_input;
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE delete_student(
IN student_id_input INT
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;
    DELETE FROM takes WHERE student_id = student_id_input;
    DELETE FROM student WHERE student_id = student_id_input;
    DELETE FROM account
    WHERE account_id = student_id_input AND account_role = 'student';
    COMMIT;
END //

DELIMITER ;



DELIMITER //

CREATE PROCEDURE add_section(
IN course_id VARCHAR(8),
IN semester VARCHAR(30),
IN year INT,
IN time_slot_id INT
)
BEGIN
INSERT INTO section (course_id, semester, year, time_slot_id)
VALUES (course_id, semester, year, time_slot_id);
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE get_sections()
BEGIN
SELECT * FROM section;
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE update_section_time(
IN section_id_input INT,
IN new_semester VARCHAR(30),
IN new_year INT
)
BEGIN
UPDATE section SET semester = new_semester, year = new_year 
WHERE section_id = section_id_input;
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE delete_section(
IN section_id_input INT
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;
    DELETE FROM takes WHERE section_id = section_id_input;
    DELETE FROM teaches WHERE section_id = section_id_input;
    DELETE FROM section WHERE section_id = section_id_input;
    COMMIT;
END //

DELIMITER ;



DELIMITER //

CREATE PROCEDURE enroll_student(
IN student_id_input INT,
IN section_id_input INT
)
BEGIN
INSERT INTO takes (student_id, section_id)
VALUES (student_id_input, section_id_input);
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE assign_instructor(
IN instructor_id_input INT,
IN section_id_input INT
)
BEGIN
INSERT INTO teaches (instructor_id, section_id)
VALUES (instructor_id_input, section_id_input);
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE drop_section(
IN student_id_input INT,
IN section_id_input INT
)
BEGIN
DELETE FROM takes WHERE student_id = student_id_input 
AND section_id = section_id_input;
END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE assign_grade(
IN student_id_input INT,
IN section_id_input INT,
IN grade_input VARCHAR(5)
)
BEGIN
UPDATE takes 
SET grade = grade_input WHERE student_id = student_id_input 
AND section_id = section_id_input;
END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE add_classroom(
IN classroom_id INT,
IN room_number INT,
IN building_id INT,
IN capacity NUMERIC(4,0)
)
BEGIN

INSERT INTO classroom (classroom_id, room_number, building_id, capacity)
VALUES (classroom_id, room_number, building_id, capacity);

END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE remove_classroom (
IN classroom_id_input INT,
IN section_id_input INT
)
BEGIN

DELETE FROM classroom WHERE classroom_id = classroom_id_input;

END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE add_department(
IN department_name VARCHAR(30),
IN budget NUMERIC(12,2),
IN building_id INT
)
BEGIN

INSERT INTO classroom (department_name, budget, building_id)
VALUES (department_name, budget, building_id);

END //

DELIMITER //

CREATE PROCEDURE remove_department (
IN department_name VARCHAR(30)
)
BEGIN

DELETE FROM department WHERE department_name = department_name;

END //

DELIMITER //

CREATE PROCEDURE add_time_slot(
IN time_slot_id INT,
IN day VARCHAR(10),
IN start_hour INT,
IN start_minute INT,
IN end_hour INT,
IN end_minute INT
)
BEGIN

INSERT INTO time_slot (time_slot_id, day, start_hour, start_minute, end_hour, end_minute)
VALUES (time_slot_id, day, start_hour, start_minute, end_hour, end_minute);

END //

DELIMITER //

CREATE PROCEDURE remove_time_slot (
IN time_slot_id INT
)
BEGIN

DELETE FROM time_slot WHERE time_slot_id = time_slot_id;

END //


DELIMITER //

CREATE PROCEDURE update_section(
    IN p_section_id INT,
    IN p_course_id VARCHAR(8),
    IN p_semester VARCHAR(30),
    IN p_year INT,
    IN p_time_slot_id INT
)
BEGIN
    DECLARE section_exists INT DEFAULT 0;

    SELECT COUNT(*)
    INTO section_exists
    FROM section
    WHERE section_id = p_section_id;

    IF section_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Section does not exist';
    END IF;

    IF p_course_id IS NULL OR p_course_id = ''
       OR p_semester IS NULL OR p_semester = ''
       OR p_year IS NULL OR p_year < 1900 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid section information';
    END IF;

    UPDATE section
    SET course_id = p_course_id,
        semester = p_semester,
        year = p_year,
        time_slot_id = p_time_slot_id
    WHERE section_id = p_section_id;

END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE update_classroom(
    IN p_classroom_id INT,
    IN p_room_number INT,
    IN p_building_id INT,
    IN p_capacity INT
)
BEGIN
    DECLARE classroom_exists INT DEFAULT 0;
    DECLARE building_exists INT DEFAULT 0;
    DECLARE duplicate_room INT DEFAULT 0;

    SELECT COUNT(*)
    INTO classroom_exists
    FROM classroom
    WHERE classroom_id = p_classroom_id;

    IF classroom_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Classroom does not exist';
    END IF;

    IF p_room_number IS NULL OR p_room_number < 1 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Room number must be positive';
    END IF;

    IF p_capacity IS NULL OR p_capacity < 1 OR p_capacity > 9999 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Capacity must be between 1 and 9999';
    END IF;

    SELECT COUNT(*)
    INTO building_exists
    FROM building
    WHERE building_id = p_building_id;

    IF building_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Building does not exist';
    END IF;

    SELECT COUNT(*)
    INTO duplicate_room
    FROM classroom
    WHERE room_number = p_room_number
      AND building_id = p_building_id
      AND classroom_id <> p_classroom_id;

    IF duplicate_room > 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'That room number already exists in this building';
    END IF;

    UPDATE classroom
    SET room_number = p_room_number,
        building_id = p_building_id,
        capacity = p_capacity
    WHERE classroom_id = p_classroom_id;

END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE update_department(
    IN p_old_department_name VARCHAR(30),
    IN p_new_department_name VARCHAR(30),
    IN p_budget DECIMAL(12,2),
    IN p_building_id INT
)
BEGIN
    DECLARE department_exists INT DEFAULT 0;
    DECLARE building_exists INT DEFAULT 0;
    DECLARE duplicate_department INT DEFAULT 0;
    DECLARE department_referenced INT DEFAULT 0;

    SELECT COUNT(*)
    INTO department_exists
    FROM department
    WHERE department_name = p_old_department_name;

    IF department_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Department does not exist';
    END IF;

    IF p_new_department_name IS NULL
       OR TRIM(p_new_department_name) = ''
       OR CHAR_LENGTH(p_new_department_name) > 30 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Department name must be between 1 and 30 characters';
    END IF;

    IF p_budget IS NULL OR p_budget <= 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Budget must be greater than zero';
    END IF;

    SELECT COUNT(*)
    INTO building_exists
    FROM building
    WHERE building_id = p_building_id;

    IF building_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Building does not exist';
    END IF;

    SELECT COUNT(*)
    INTO duplicate_department
    FROM department
    WHERE department_name = p_new_department_name
      AND department_name <> p_old_department_name;

    IF duplicate_department > 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'That department name already exists';
    END IF;

    IF p_new_department_name <> p_old_department_name THEN

        SELECT
            (SELECT COUNT(*) FROM student
             WHERE department_name = p_old_department_name)
            +
            (SELECT COUNT(*) FROM instructor
             WHERE department_name = p_old_department_name)
            +
            (SELECT COUNT(*) FROM course
             WHERE department_name = p_old_department_name)
        INTO department_referenced;

        IF department_referenced > 0 THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT =
                'Cannot rename a department assigned to students, instructors, or courses';
        END IF;

    END IF;

    UPDATE department
    SET department_name = p_new_department_name,
        budget = p_budget,
        building_id = p_building_id
    WHERE department_name = p_old_department_name;

END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE update_time_slot(
    IN p_time_slot_id INT,
    IN p_day VARCHAR(10),
    IN p_start_hour INT,
    IN p_start_minute INT,
    IN p_end_hour INT,
    IN p_end_minute INT
)
BEGIN
    DECLARE slot_exists INT DEFAULT 0;

    SELECT COUNT(*)
    INTO slot_exists
    FROM time_slot
    WHERE time_slot_id = p_time_slot_id;

    IF slot_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Time slot does not exist';
    END IF;

    IF p_day IS NULL OR p_day NOT IN (
        'Monday', 'Tuesday', 'Wednesday', 'Thursday',
        'Friday', 'Saturday', 'Sunday'
    ) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid day selected';
    END IF;

    IF p_start_hour IS NULL OR p_start_hour < 0 OR p_start_hour > 23
       OR p_end_hour IS NULL OR p_end_hour < 0 OR p_end_hour > 23
       OR p_start_minute IS NULL OR p_start_minute < 0 OR p_start_minute > 59
       OR p_end_minute IS NULL OR p_end_minute < 0 OR p_end_minute > 59 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid time values';
    END IF;

    IF (p_end_hour * 60 + p_end_minute)
       <= (p_start_hour * 60 + p_start_minute) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'End time must be later than start time';
    END IF;

    UPDATE time_slot
    SET day = p_day,
        start_hour = p_start_hour,
        start_minute = p_start_minute,
        end_hour = p_end_hour,
        end_minute = p_end_minute
    WHERE time_slot_id = p_time_slot_id;

END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE update_instructor(
    IN p_instructor_id INT,
    IN p_first_name VARCHAR(30),
    IN p_last_name VARCHAR(30),
    IN p_salary DECIMAL(10,2),
    IN p_department_name VARCHAR(30)
)
BEGIN
    DECLARE instructor_exists INT DEFAULT 0;
    DECLARE department_exists INT DEFAULT 0;

    SELECT COUNT(*)
    INTO instructor_exists
    FROM instructor
    WHERE instructor_id = p_instructor_id;

    IF instructor_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Instructor does not exist';
    END IF;

    IF p_first_name IS NULL OR TRIM(p_first_name) = ''
       OR CHAR_LENGTH(p_first_name) > 30 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid first name';
    END IF;

    IF p_last_name IS NULL OR TRIM(p_last_name) = ''
       OR CHAR_LENGTH(p_last_name) > 30 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Invalid last name';
    END IF;

    IF p_salary IS NULL OR p_salary <= 29000
       OR p_salary > 99999999.99 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Salary must be greater than 29000';
    END IF;

    SELECT COUNT(*)
    INTO department_exists
    FROM department
    WHERE department_name = p_department_name;

    IF department_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Department does not exist';
    END IF;

    UPDATE instructor
    SET first_name = TRIM(p_first_name),
        last_name = TRIM(p_last_name),
        salary = p_salary,
        department_name = p_department_name
    WHERE instructor_id = p_instructor_id;

END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE update_student(
    IN p_student_id INT,
    IN p_first_name VARCHAR(30),
    IN p_last_name VARCHAR(30),
    IN p_tot_cred INT,
    IN p_advisor_id INT,
    IN p_department_name VARCHAR(30)
)
BEGIN
    DECLARE student_exists INT DEFAULT 0;

    SELECT COUNT(*)
    INTO student_exists
    FROM student
    WHERE student_id = p_student_id;

    IF student_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Student does not exist';
    END IF;

    IF p_first_name IS NULL OR p_first_name = ''
       OR p_last_name IS NULL OR p_last_name = '' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'First and last names are required';
    END IF;

    IF p_tot_cred IS NULL OR p_tot_cred < 0 OR p_tot_cred > 999 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Credits must be between 0 and 999';
    END IF;

    UPDATE student
    SET first_name = p_first_name,
        last_name = p_last_name,
        tot_cred = p_tot_cred,
        advisor_id = p_advisor_id,
        department_name = p_department_name
    WHERE student_id = p_student_id;

END //

DELIMITER ;

DELIMITER //

CREATE PROCEDURE update_account_password(
    IN p_account_id INT,
    IN p_new_password_hash VARCHAR(255)
)
BEGIN
    DECLARE account_exists INT DEFAULT 0;

    SELECT COUNT(*)
    INTO account_exists
    FROM account
    WHERE account_id = p_account_id;

    IF account_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Account does not exist';
    END IF;

    IF p_new_password_hash IS NULL OR p_new_password_hash = '' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Password hash is required';
    END IF;

    UPDATE account
    SET account_password = p_new_password_hash
    WHERE account_id = p_account_id;

END //

DELIMITER ;


DELIMITER //

CREATE PROCEDURE instructor_remove_student(
    IN instructor_id_input INT,
    IN student_id_input INT,
    IN section_id_input INT
)
BEGIN
    DECLARE instructor_assigned INT DEFAULT 0;
    DECLARE enrollment_exists INT DEFAULT 0;

    SELECT COUNT(*)
    INTO instructor_assigned
    FROM teaches
    WHERE instructor_id = instructor_id_input
      AND section_id = section_id_input;

    IF instructor_assigned = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'You are not assigned to teach this section';
    END IF;

    SELECT COUNT(*)
    INTO enrollment_exists
    FROM takes
    WHERE student_id = student_id_input
      AND section_id = section_id_input;

    IF enrollment_exists = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Student is not enrolled in this section';
    END IF;

    DELETE FROM takes
    WHERE student_id = student_id_input
      AND section_id = section_id_input;

END //

DELIMITER ;
