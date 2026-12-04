import os
import secrets

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

if __package__:
    from . import config
else:
    import config


app = Flask(
    __name__,
    template_folder="../client/templates",
    static_folder="../client/assets",
    static_url_path="/assets",
)

app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY")
if not app.config["SECRET_KEY"]:
    app.config["SECRET_KEY"] = secrets.token_hex(32)
    app.logger.warning(
        "FLASK_SECRET_KEY is not set; a temporary key is being used and sessions "
        "will be invalidated when the app restarts."
    )


@app.errorhandler(403)
def access_denied(_error):
    return render_template("denied.html"), 403


ROLE_TABLES = (
    ("admin", "admin", "admin_id"),
    ("instructor", "instructor", "instructor_id"),
    ("student", "student", "student_id"),
)
ROLE_TABLE_BY_NAME = {
    role: (table, id_column)
    for role, table, id_column in ROLE_TABLES
}

HOME_TEMPLATES = {
    "admin": ("admin/admin_home.html", "admin_first_name", "admin_last_name"),
    "instructor": (
        "instructor/instructor_home.html",
        "instructor_first_name",
        "instructor_last_name",
    ),
}


def get_user_role(cursor, user_id):
    for role, table, id_column in ROLE_TABLES:
        cursor.execute(
            f"SELECT 1 FROM `{table}` WHERE `{id_column}` = %s LIMIT 1",
            (user_id,),
        )
        if cursor.fetchone():
            return role
    return None


def get_instructor_grade_data(cursor, instructor_id):
    cursor.execute(
        """
        SELECT s.section_id, s.course_id, c.title, s.semester, s.year
        FROM teaches AS t
        JOIN section AS s ON s.section_id = t.section_id
        JOIN course AS c ON c.course_id = s.course_id
        WHERE t.instructor_id = %s
        ORDER BY s.year DESC, s.semester, s.course_id, s.section_id
        """,
        (instructor_id,),
    )
    sections = [
        {
            "value": str(row[0]),
            "label": f"{row[1]} - {row[2]} (Section {row[0]})",
            "semester": row[3],
            "year": row[4],
        }
        for row in cursor.fetchall()
    ]
    students_by_section = {
        section["value"]: [] for section in sections
    }

    cursor.execute(
        """
        SELECT t.section_id, st.student_id, st.first_name, st.last_name, t.grade
        FROM teaches AS assigned
        JOIN section AS s ON s.section_id = assigned.section_id
        JOIN takes AS t ON t.section_id = s.section_id
        JOIN student AS st ON st.student_id = t.student_id
        WHERE assigned.instructor_id = %s
        ORDER BY t.section_id, st.last_name, st.first_name, st.student_id
        """,
        (instructor_id,),
    )
    for row in cursor.fetchall():
        students_by_section[str(row[0])].append(
            {
                "value": str(row[1]),
                "label": f"{row[2]} {row[3]} ({row[1]})",
                "grade": row[4],
            }
        )

    return sections, students_by_section


def render_instructor_grades(
    cursor,
    instructor_id,
    message=None,
    status=200,
    semester="",
    year="",
    section_id="",
):
    sections, students_by_section = get_instructor_grade_data(cursor, instructor_id)
    return (
        render_template(
            "instructor/instructor_grades.html",
            sections=sections,
            students_by_section=students_by_section,
            msg=message,
            selected_semester=semester,
            selected_year=year,
            selected_section_id=section_id,
        ),
        status,
    )


def get_instructor_advisor_students(cursor, instructor_id):
    cursor.execute(
        """
        SELECT student_id, first_name, last_name
        FROM student
        WHERE advisor_id IS NULL
        ORDER BY last_name, first_name, student_id
        """
    )
    available_students = [
        {
            "value": str(row[0]),
            "label": f"{row[1]} {row[2]} (ID: {row[0]})",
        }
        for row in cursor.fetchall()
    ]

    cursor.execute(
        """
        SELECT student_id, first_name, last_name
        FROM student
        WHERE advisor_id = %s
        ORDER BY last_name, first_name, student_id
        """,
        (instructor_id,),
    )
    advisees = [
        {
            "value": str(row[0]),
            "label": f"{row[1]} {row[2]} (ID: {row[0]})",
        }
        for row in cursor.fetchall()
    ]

    return available_students, advisees


@app.route("/", methods=["GET"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    print(username)
    print(password)
    password_hash = generate_password_hash(password)
    print(password_hash)
    if not username or not password:
        return render_template(
            "login.html",
            msg="Enter your university ID and password.",
        ), 400

    cursor = config.dbserver.cursor()
    try:
        cursor.execute(
            "SELECT account_id, account_password FROM account WHERE account_id = %s LIMIT 1",
            (username,),
        )
        account = cursor.fetchone()
        print(account)

        if account is None or not account[1] or not check_password_hash(account[1], password):
            return render_template(
                "login.html",
                msg="Incorrect university ID or password.",
            ), 401

        role = get_user_role(cursor, account[0])
        if role is None:
            return render_template(
                "login.html",
                msg="This account is not assigned to a student, instructor, or admin record.",
            ), 403

        session.clear()
        session["loggedin"] = True
        session["id"] = account[0]
        session["username"] = str(account[0])
        session["role"] = role
        return redirect(url_for("home"))
    finally:
        cursor.close()

@app.route("/home", methods=["GET"])
def home():
    user_id = session.get("id")
    if not session.get("loggedin") or user_id is None:
        return redirect(url_for("login"))

    cursor = config.dbserver.cursor()
    try:
        role = get_user_role(cursor, user_id)
        if role is None:
            session.clear()
            return redirect(url_for("login"))

        if role == "student":
            cursor.execute(
                """
                SELECT s.first_name, s.last_name,
                       i.first_name, i.last_name, i.department_name
                FROM student AS s
                LEFT JOIN instructor AS i ON i.instructor_id = s.advisor_id
                WHERE s.student_id = %s
                """,
                (user_id,),
            )
            student = cursor.fetchone()
            if student is None:
                abort(403)

            return render_template(
                "student/student_home.html",
                student_first_name=student[0],
                student_last_name=student[1],
                advisor_first_name=student[2] or "",
                advisor_last_name=student[3] or "",
                advisor_email="",
                advisor_department=student[4] or "",
            )

        template, first_name_key, last_name_key = HOME_TEMPLATES[role]
        table, id_column = ROLE_TABLE_BY_NAME[role]
        cursor.execute(
            f"SELECT first_name, last_name FROM `{table}` WHERE `{id_column}` = %s",
            (user_id,),
        )
        person = cursor.fetchone()
        if person is None:
            abort(403)

        return render_template(
            template,
            **{
                first_name_key: person[0],
                last_name_key: person[1],
            },
        )
    finally:
        cursor.close()

# INSTRUCTION GRADES HANDLER
@app.route("/instructor_grades", methods=["GET", "POST"])
def instructor_grades():
    user_id = session.get("id")
    if not session.get("loggedin") or user_id is None:
        return redirect(url_for("login"))

    cursor = config.dbserver.cursor()
    committed = False
    try:
        role = get_user_role(cursor, user_id)
        if role is None:
            session.clear()
            return redirect(url_for("login"))
        if role != "instructor":
            abort(403)

        if request.method == "GET":
            return render_instructor_grades(cursor, user_id)

        semester = request.form.get("semester", "").strip()
        year_value = request.form.get("year", "").strip()
        section_value = request.form.get("section_id", "").strip()
        action = request.form.get("grade_action", "")
        student_values = request.form.getlist("student_ids")
        grade_values = [value.strip() for value in request.form.getlist("grades")]

        try:
            section_id = int(section_value)
            year = int(year_value)
            student_ids = [int(value) for value in student_values]
        except ValueError:
            return render_instructor_grades(
                cursor,
                user_id,
                "Select a valid semester, year, and section.",
                400,
                semester,
                year_value,
                section_value,
            )

        if (
            action not in {"submit", "change"}
            or not semester
            or len(student_ids) != len(grade_values)
            or len(set(student_ids)) != len(student_ids)
        ):
            return render_instructor_grades(
                cursor,
                user_id,
                "The grade submission is incomplete or invalid.",
                400,
                semester,
                year_value,
                section_value,
            )

        if any(len(grade) > 5 for grade in grade_values):
            return render_instructor_grades(
                cursor,
                user_id,
                "Grades must be no more than 5 characters.",
                400,
                semester,
                year_value,
                section_value,
            )

        cursor.execute(
            """
            SELECT s.semester, s.year
            FROM teaches AS t
            JOIN section AS s ON s.section_id = t.section_id
            WHERE t.instructor_id = %s AND s.section_id = %s
            """,
            (user_id, section_id),
        )
        section = cursor.fetchone()
        if section is None:
            abort(403)
        if section[0] != semester or int(section[1]) != year:
            return render_instructor_grades(
                cursor,
                user_id,
                "The selected section does not match that semester and year.",
                400,
                semester,
                year_value,
                section_value,
            )

        cursor.execute(
            "SELECT student_id, grade FROM takes WHERE section_id = %s",
            (section_id,),
        )
        roster = {int(row[0]): row[1] for row in cursor.fetchall()}
        if set(student_ids) != set(roster):
            return render_instructor_grades(
                cursor,
                user_id,
                "The submitted roster does not match the students enrolled in this section.",
                400,
                semester,
                year_value,
                section_value,
            )

        grades_to_save = []
        for student_id, grade in zip(student_ids, grade_values):
            current_grade = roster[student_id]
            has_current_grade = current_grade not in (None, "")

            if action == "submit":
                if not has_current_grade:
                    if not grade:
                        return render_instructor_grades(
                            cursor,
                            user_id,
                            "Enter a grade for every student without a submitted grade.",
                            400,
                            semester,
                            year_value,
                            section_value,
                        )
                    grades_to_save.append((student_id, grade))
            elif has_current_grade:
                if not grade:
                    return render_instructor_grades(
                        cursor,
                        user_id,
                        "A submitted grade cannot be cleared. Enter its replacement grade.",
                        400,
                        semester,
                        year_value,
                        section_value,
                    )
                grades_to_save.append((student_id, grade))
            elif grade:
                return render_instructor_grades(
                    cursor,
                    user_id,
                    "Use Submit Grades for students who do not have a grade yet.",
                    400,
                    semester,
                    year_value,
                    section_value,
                )

        if not grades_to_save:
            message = (
                "There are no unsubmitted grades for this section."
                if action == "submit"
                else "There are no submitted grades to change."
            )
            return render_instructor_grades(
                cursor,
                user_id,
                message,
                400,
                semester,
                year_value,
                section_value,
            )

        for student_id, grade in grades_to_save:
            if action == "submit":
                cursor.execute(
                    """
                    UPDATE takes SET grade = %s
                    WHERE student_id = %s AND section_id = %s
                      AND (grade IS NULL OR grade = '')
                    """,
                    (grade, student_id, section_id),
                )
            else:
                cursor.execute(
                    """
                    UPDATE takes SET grade = %s
                    WHERE student_id = %s AND section_id = %s
                      AND grade IS NOT NULL AND grade <> ''
                    """,
                    (grade, student_id, section_id),
                )

        config.dbserver.commit()
        committed = True
        flash(
            "Grades submitted successfully."
            if action == "submit"
            else "Grades changed successfully.",
            "success",
        )
        return redirect(url_for("instructor_grades"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()

# INSTRUCTOR ADVISOR HANDLER
@app.route("/advisor-hub", methods=["GET", "POST"])
def instructor_advisor():
    user_id = session.get("id")
    if not session.get("loggedin") or user_id is None:
        return redirect(url_for("login"))

    cursor = config.dbserver.cursor()
    committed = False
    try:
        role = get_user_role(cursor, user_id)
        if role is None:
            session.clear()
            return redirect(url_for("login"))
        if role != "instructor":
            abort(403)

        if request.method == "GET":
            available_students, advisees = get_instructor_advisor_students(
                cursor,
                user_id,
            )
            return render_template(
                "instructor/instructor_advisor.html",
                available_students=available_students,
                advisees=advisees,
            )

        action = request.form.get("advisor_action", "")
        student_value = request.form.get("student_id", "").strip()
        try:
            student_id = int(student_value)
        except ValueError:
            flash("Select a valid student.", "error")
            return redirect(url_for("instructor_advisor"))

        if action == "add":
            cursor.execute(
                """
                UPDATE student SET advisor_id = %s
                WHERE student_id = %s AND advisor_id IS NULL
                """,
                (user_id, student_id),
            )
            if cursor.rowcount != 1:
                flash(
                    "That student is unavailable or already has an advisor.",
                    "error",
                )
                return redirect(url_for("instructor_advisor"))
            success_message = "Student added as your advisee."
        elif action == "remove":
            cursor.execute(
                """
                UPDATE student SET advisor_id = NULL
                WHERE student_id = %s AND advisor_id = %s
                """,
                (student_id, user_id),
            )
            if cursor.rowcount != 1:
                flash("That student is not currently your advisee.", "error")
                return redirect(url_for("instructor_advisor"))
            success_message = "Student removed from your advisees."
        else:
            flash("Choose whether to add or remove a student.", "error")
            return redirect(url_for("instructor_advisor"))

        config.dbserver.commit()
        committed = True
        flash(success_message, "success")
        return redirect(url_for("instructor_advisor"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()

# INSTRUCTOR SECTION HANDLER
@app.route("/instructor_section", methods=["GET"])
def instructor_section():
    user_id = session.get("id")
    if not session.get("loggedin") or user_id is None:
        return redirect(url_for("login"))

    cursor = config.dbserver.cursor()
    try:
        role = get_user_role(cursor, user_id)
        if role is None:
            session.clear()
            return redirect(url_for("login"))
        if role != "instructor":
            abort(403)

        cursor.execute(
            """
            SELECT s.section_id, s.course_id, c.title, s.semester, s.year
            FROM teaches AS t
            JOIN section AS s ON s.section_id = t.section_id
            JOIN course AS c ON c.course_id = s.course_id
            WHERE t.instructor_id = %s
            ORDER BY s.year DESC, s.semester, s.course_id, s.section_id
            """,
            (user_id,),
        )
        section_rows = cursor.fetchall()
        sections = [
            {
                "value": str(row[0]),
                "label": (
                    f"{row[1]} - {row[2]} "
                    f"({row[3]} {row[4]}, Section {row[0]})"
                ),
                "year": row[4],
            }
            for row in section_rows
        ]
        students_by_section = {
            section["value"]: [] for section in sections
        }

        cursor.execute(
            """
            SELECT t.section_id, st.student_id, st.first_name, st.last_name
            FROM teaches AS assigned
            JOIN takes AS t ON t.section_id = assigned.section_id
            JOIN student AS st ON st.student_id = t.student_id
            WHERE assigned.instructor_id = %s
            ORDER BY t.section_id, st.last_name, st.first_name, st.student_id
            """,
            (user_id,),
        )
        for row in cursor.fetchall():
            students_by_section[str(row[0])].append(
                {
                    "value": str(row[1]),
                    "label": f"{row[2]} {row[3]} (ID: {row[1]})",
                }
            )

        return render_template(
            "instructor/instructor_section.html",
            sections=sections,
            students_by_section=students_by_section,
        )
    finally:
        config.dbserver.rollback()
        cursor.close()

# ADMIN ADD COURSES HANDLER
def get_admin_course_data(cursor):
    cursor.execute(
        """
        SELECT course_id, title, credits
        FROM course
        ORDER BY course_id
        """
    )
    courses = [
        {
            "value": row[0],
            "label": f"{row[0]} - {row[1]} ({row[2]} credits)",
        }
        for row in cursor.fetchall()
    ]
    cursor.execute(
        """
        SELECT course_id, title
        FROM course
        ORDER BY course_id
        """
    )
    prerequisite_courses = [
        {"value": row[0], "label": f"{row[0]} - {row[1]}"}
        for row in cursor.fetchall()
    ]
    cursor.execute(
        "SELECT department_name FROM department ORDER BY department_name"
    )
    departments = [
        {"value": row[0], "label": row[0]}
        for row in cursor.fetchall()
    ]

    return courses, prerequisite_courses, departments


@app.route("/admin_course", methods=["GET", "POST"])
def admin_course():
    user_id = session.get("id")
    if not session.get("loggedin") or user_id is None:
        return redirect(url_for("login"))

    cursor = config.dbserver.cursor()
    committed = False
    try:
        role = get_user_role(cursor, user_id)
        if role is None:
            session.clear()
            return redirect(url_for("login"))
        if role != "admin":
            abort(403)

        if request.method == "GET":
            courses, prerequisite_courses, departments = get_admin_course_data(cursor)
            return render_template(
                "admin/admin_courses.html",
                courses=courses,
                prerequisite_courses=prerequisite_courses,
                departments=departments,
            )

        action = request.form.get("course_action", "")
        if action == "add":
            course_id = request.form.get("course_id", "").strip().upper()
            title = request.form.get("title", "").strip()
            department = request.form.get("department", "").strip()
            prerequisite_ids = list(
                dict.fromkeys(
                    value.strip()
                    for value in request.form.getlist("prerequisites")
                    if value.strip()
                )
            )
            try:
                credits = int(request.form.get("credits", "").strip())
            except ValueError:
                flash("Credits must be a whole number.", "error")
                return redirect(url_for("admin_course"))

            if not course_id or len(course_id) > 8:
                flash("Enter a course ID between 1 and 8 characters.", "error")
                return redirect(url_for("admin_course"))
            if not title or len(title) > 30:
                flash("Enter a course title between 1 and 30 characters.", "error")
                return redirect(url_for("admin_course"))
            if credits < 1 or credits > 99:
                flash("Credits must be between 1 and 99.", "error")
                return redirect(url_for("admin_course"))

            cursor.execute(
                "SELECT 1 FROM department WHERE department_name = %s",
                (department,),
            )
            if not cursor.fetchone():
                flash("Select a valid department.", "error")
                return redirect(url_for("admin_course"))

            cursor.execute(
                "SELECT 1 FROM course WHERE course_id = %s",
                (course_id,),
            )
            if cursor.fetchone():
                flash("That course ID is already in use.", "error")
                return redirect(url_for("admin_course"))

            if course_id in prerequisite_ids:
                flash("A course cannot be its own prerequisite.", "error")
                return redirect(url_for("admin_course"))
            if prerequisite_ids:
                placeholders = ", ".join("%s" for _ in prerequisite_ids)
                cursor.execute(
                    f"SELECT course_id FROM course WHERE course_id IN ({placeholders})",
                    tuple(prerequisite_ids),
                )
                found_prerequisites = {row[0] for row in cursor.fetchall()}
                if found_prerequisites != set(prerequisite_ids):
                    flash("Select only existing prerequisite courses.", "error")
                    return redirect(url_for("admin_course"))

            cursor.execute(
                """
                INSERT INTO course (course_id, title, credits, department_name)
                VALUES (%s, %s, %s, %s)
                """,
                (course_id, title, credits, department),
            )
            for prerequisite_id in prerequisite_ids:
                cursor.execute(
                    """
                    INSERT INTO prereq (course_id, prereq_id)
                    VALUES (%s, %s)
                    """,
                    (course_id, prerequisite_id),
                )
            success_message = "Course added successfully."
        elif action == "remove":
            course_id = request.form.get("course_id", "").strip()
            if not course_id:
                flash("Select a course to remove.", "error")
                return redirect(url_for("admin_course"))

            cursor.execute(
                "SELECT 1 FROM course WHERE course_id = %s",
                (course_id,),
            )
            if not cursor.fetchone():
                flash("That course does not exist.", "error")
                return redirect(url_for("admin_course"))

            cursor.execute(
                "SELECT 1 FROM section WHERE course_id = %s LIMIT 1",
                (course_id,),
            )
            if cursor.fetchone():
                flash(
                    "This course is used by sections. Remove those sections first.",
                    "error",
                )
                return redirect(url_for("admin_course"))

            cursor.execute(
                "SELECT 1 FROM prereq WHERE prereq_id = %s LIMIT 1",
                (course_id,),
            )
            if cursor.fetchone():
                flash(
                    "This course is a prerequisite for another course and cannot be removed.",
                    "error",
                )
                return redirect(url_for("admin_course"))

            cursor.execute("DELETE FROM prereq WHERE course_id = %s", (course_id,))
            cursor.execute("DELETE FROM course WHERE course_id = %s", (course_id,))
            success_message = "Course removed successfully."
        else:
            flash("Choose whether to add or remove a course.", "error")
            return redirect(url_for("admin_course"))

        config.dbserver.commit()
        committed = True
        flash(success_message, "success")
        return redirect(url_for("admin_course"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


def drain_procedure_results(cursor):
    while True:
        cursor.fetchall()
        if not cursor.nextset():
            break


def get_admin_classroom_data(cursor):
    cursor.execute(
        "SELECT building_id, building_name FROM building ORDER BY building_name"
    )
    buildings = [
        {"value": str(row[0]), "label": row[1]}
        for row in cursor.fetchall()
    ]

    cursor.execute(
        """
        SELECT c.classroom_id, c.room_number, c.capacity, c.building_id,
               b.building_name
        FROM classroom AS c
        JOIN building AS b ON b.building_id = c.building_id
        ORDER BY b.building_name, c.room_number, c.classroom_id
        """
    )
    classrooms = [
        {
            "value": str(row[0]),
            "label": f"Room {row[1]} - Capacity {row[2]}",
            "building_value": str(row[3]),
        }
        for row in cursor.fetchall()
    ]
    return buildings, classrooms

# ADMIN CLASSROOM HANDLER
@app.route("/admin_classrooms", methods=["GET", "POST"])
def admin_classroom():
    user_id = session.get("id")
    if not session.get("loggedin") or user_id is None:
        return redirect(url_for("login"))

    cursor = config.dbserver.cursor()
    committed = False
    try:
        role = get_user_role(cursor, user_id)
        if role is None:
            session.clear()
            return redirect(url_for("login"))
        if role != "admin":
            abort(403)

        if request.method == "GET":
            buildings, classrooms = get_admin_classroom_data(cursor)
            return render_template(
                "admin/admin_classrooms.html",
                buildings=buildings,
                classrooms=classrooms,
            )

        action = request.form.get("classroom_action", "")
        if action == "add":
            try:
                room_number = int(request.form.get("room_number", "").strip())
                capacity = int(request.form.get("capacity", "").strip())
                building_id = int(request.form.get("building_id", "").strip())
            except ValueError:
                flash(
                    "Room number, capacity, and building must be valid whole numbers.",
                    "error",
                )
                return redirect(url_for("admin_classroom"))

            if room_number < 1:
                flash("Room number must be a positive whole number.", "error")
                return redirect(url_for("admin_classroom"))
            if capacity < 1 or capacity > 9999:
                flash("Capacity must be between 1 and 9999.", "error")
                return redirect(url_for("admin_classroom"))

            cursor.execute(
                "SELECT 1 FROM building WHERE building_id = %s",
                (building_id,),
            )
            if not cursor.fetchone():
                flash("Select a valid building.", "error")
                return redirect(url_for("admin_classroom"))

            cursor.execute(
                """
                SELECT 1 FROM classroom
                WHERE room_number = %s AND building_id = %s
                """,
                (room_number, building_id),
            )
            if cursor.fetchone():
                flash("That room number already exists in this building.", "error")
                return redirect(url_for("admin_classroom"))

            cursor.execute(
                "SELECT COALESCE(MAX(classroom_id), 0) + 1 FROM classroom"
            )
            classroom_id = int(cursor.fetchone()[0])
            cursor.callproc(
                "add_classroom",
                (classroom_id, room_number, building_id, capacity),
            )
            drain_procedure_results(cursor)
            success_message = "Classroom added successfully."
        elif action == "remove":
            try:
                classroom_id = int(
                    request.form.get("classroom_id", "").strip()
                )
                building_id = int(request.form.get("building_id", "").strip())
            except ValueError:
                flash("Select a building and classroom to remove.", "error")
                return redirect(url_for("admin_classroom"))

            cursor.execute(
                """
                SELECT 1 FROM classroom
                WHERE classroom_id = %s AND building_id = %s
                """,
                (classroom_id, building_id),
            )
            if not cursor.fetchone():
                flash(
                    "That classroom does not belong to the selected building.",
                    "error",
                )
                return redirect(url_for("admin_classroom"))

            cursor.callproc("remove_classroom", (classroom_id, None))
            drain_procedure_results(cursor)
            success_message = "Classroom removed successfully."
        else:
            flash("Choose whether to add or remove a classroom.", "error")
            return redirect(url_for("admin_classroom"))

        config.dbserver.commit()
        committed = True
        flash(success_message, "success")
        return redirect(url_for("admin_classroom"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()

if __name__ == "__main__":
    app.run()
