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
SELECT * FROM student;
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