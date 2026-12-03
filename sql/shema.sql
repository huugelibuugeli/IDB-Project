CREATE TABLE building
(
building_id INT,
building_name VARCHAR(30) UNIQUE NOT NULL,
PRIMARY KEY (building_id)
);


CREATE TABLE department
(
department_name VARCHAR(30) NOT NULL,
budget NUMERIC(12, 2) CHECK (budget > 0),
building_id INT NOT NULL,
PRIMARY KEY (department_name),
FOREIGN KEY (building_id) REFERENCES building(building_id)
);

CREATE TABLE account
(
    account_id INT AUTO_INCREMENT PRIMARY KEY,
    account_password VARCHAR(255),
    account_role ENUM('admin', 'instructor', 'student') NOT NULL,
    UNIQUE KEY uq_account_role (account_id, account_role)
);

CREATE TABLE admin
(
    admin_id INT PRIMARY KEY,
    account_role ENUM('admin', 'instructor', 'student') NOT NULL DEFAULT 'admin',
    first_name VARCHAR(30) NOT NULL,
    last_name VARCHAR(30) NOT NULL,
    CONSTRAINT chk_admin_role CHECK (account_role = 'admin'),
    FOREIGN KEY (admin_id, account_role)
        REFERENCES account(account_id, account_role)
);

CREATE TABLE instructor
(
instructor_id INT,
account_role ENUM('admin', 'instructor', 'student') NOT NULL DEFAULT 'instructor',
first_name VARCHAR(30) NOT NULL,
last_name VARCHAR(30) NOT NULL,
salary NUMERIC (10,2) NOT NULL CHECK (salary > 29000),
department_name VARCHAR(30) NOT NULL,
PRIMARY KEY (instructor_id),
CONSTRAINT chk_instructor_role CHECK (account_role = 'instructor'),
FOREIGN KEY (instructor_id, account_role)
    REFERENCES account(account_id, account_role),
FOREIGN KEY(department_name) REFERENCES department(department_name)
);


CREATE TABLE student
(
student_id INT,
account_role ENUM('admin', 'instructor', 'student') NOT NULL DEFAULT 'student',
first_name VARCHAR(30) NOT NULL,
last_name VARCHAR(30) NOT NULL,
tot_cred NUMERIC (3,0) NOT NULL CHECK (tot_cred >= 0),
advisor_id INT,
department_name VARCHAR(30),
PRIMARY KEY (student_id),
CONSTRAINT chk_student_role CHECK (account_role = 'student'),
FOREIGN KEY (student_id, account_role)
    REFERENCES account(account_id, account_role),
FOREIGN KEY(advisor_id) REFERENCES instructor(instructor_id),
FOREIGN KEY(department_name) REFERENCES department(department_name)
);


CREATE TABLE course 
(
Course_id VARCHAR(8),
title VARCHAR(30) NOT NULL,
credits NUMERIC (2,0) NOT NULL CHECK (credits > 0),
department_name VARCHAR(30) NOT NULL,
PRIMARY KEY (course_id),
FOREIGN KEY(department_name) REFERENCES department(department_name)
);


CREATE TABLE prereq
(
course_id VARCHAR(8),
prereq_id VARCHAR(8),
PRIMARY KEY (course_id, prereq_id),
FOREIGN KEY (course_id) REFERENCES course(course_id),
FOREIGN KEY (prereq_id) REFERENCES course(course_id)
);


CREATE TABLE classroom
(
classroom_id INT,
room_number INT NOT NULL,
building_id INT NOT NULL,
capacity NUMERIC (4,0) NOT NULL CHECK (capacity > 0),
PRIMARY KEY (classroom_id),
FOREIGN KEY(building_id) REFERENCES building(building_id)
);
CREATE TABLE time_slot 
(
time_slot_id INT,
day VARCHAR(10),
start_hour INT NOT NULL,
start_minute INT NOT NULL,
end_hour INT NOT NULL,
end_minute INT NOT NULL,
PRIMARY KEY (time_slot_id)
);



CREATE TABLE section
(
section_id INT AUTO_INCREMENT,
course_id VARCHAR(8) NOT NULL,
semester VARCHAR(30) NOT NULL,
year INT NOT NULL,
time_slot_id INT,
PRIMARY KEY (section_id),
FOREIGN KEY (time_slot_id) REFERENCES time_slot(time_slot_id),
FOREIGN KEY (course_id) REFERENCES course(course_id)
);


CREATE TABLE takes
(
student_id INT,
section_id INT,
grade VARCHAR(5),
PRIMARY KEY (student_id, section_id),
FOREIGN KEY (student_id) REFERENCES student(student_id),
FOREIGN KEY (section_id) REFERENCES section(section_id)
);


CREATE TABLE teaches
(
instructor_id INT,
section_id INT,
PRIMARY KEY (instructor_id, section_id),
FOREIGN KEY (instructor_id) REFERENCES instructor(instructor_id),
FOREIGN KEY (section_id) REFERENCES section(section_id)
);
