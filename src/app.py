import os
import secrets
from datetime import date
from decimal import Decimal, InvalidOperation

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

GRADE_POINT_SQL = """
CASE UPPER(TRIM(t.grade))
    WHEN 'A+' THEN 4.0
    WHEN 'A' THEN 4.0
    WHEN 'A-' THEN 3.7
    WHEN 'B+' THEN 3.3
    WHEN 'B' THEN 3.0
    WHEN 'B-' THEN 2.7
    WHEN 'C+' THEN 2.3
    WHEN 'C' THEN 2.0
    WHEN 'C-' THEN 1.7
    WHEN 'D+' THEN 1.3
    WHEN 'D' THEN 1.0
    WHEN 'D-' THEN 0.7
    WHEN 'F' THEN 0.0
    ELSE NULL
END
"""
SEMESTER_ORDER_SQL = """
CASE s.semester
    WHEN 'Spring' THEN 1
    WHEN 'Summer' THEN 2
    WHEN 'Fall' THEN 3
    ELSE 0
END
"""


def get_user_role(cursor, user_id):
    for role, table, id_column in ROLE_TABLES:
        cursor.execute(
            f"SELECT 1 FROM `{table}` WHERE `{id_column}` = %s LIMIT 1",
            (user_id,),
        )
        if cursor.fetchone():
            return role
    return None


def require_role(cursor, expected_role):
    user_id = session.get("id")
    if not session.get("loggedin") or user_id is None:
        return redirect(url_for("login"))

    role = get_user_role(cursor, user_id)
    if role is None:
        session.clear()
        return redirect(url_for("login"))
    if role != expected_role:
        abort(403)
    return None


def fetch_procedure_rows(cursor, procedure_name, args=()):
    cursor.callproc(procedure_name, args)
    rows = cursor.fetchall()
    drain_procedure_results(cursor)
    return rows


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


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out successfully.", "success")
    return redirect(url_for("login"))


@app.route("/change-password", methods=["POST"])
def change_password():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, session.get("role"))
        if response is not None:
            return response
        account_id = session.get("id")
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not current_password or not new_password or not confirm_password:
            flash("All password fields are required.", "error")
            return redirect(url_for("personal_info"))
        if len(new_password) < 8:
            flash("New password must contain at least 8 characters.", "error")
            return redirect(url_for("personal_info"))
        if new_password != confirm_password:
            flash("New passwords do not match.", "error")
            return redirect(url_for("personal_info"))

        cursor.execute(
            """
            SELECT account_password
            FROM account
            WHERE account_id = %s
            """,
            (account_id,)
        )
        account = cursor.fetchone()
        if account is None or not check_password_hash(
            account[0], current_password
        ):
            flash("Your current password is incorrect.", "error")
            return redirect(url_for("personal_info"))
        new_password_hash = generate_password_hash(new_password)
        cursor.callproc(
            "update_account_password",
            (account_id, new_password_hash)
        )

        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("Password changed successfully.", "success")
        return redirect(url_for("personal_info"))
    finally:
        if not committed:
            config.dbserver.rollback()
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


@app.route("/personal_info", methods=["GET", "POST"])
def personal_info():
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

        table, id_column = ROLE_TABLE_BY_NAME[role]
        if request.method == "POST":
            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            if not first_name or len(first_name) > 30:
                flash("Enter a first name between 1 and 30 characters.", "error")
                return redirect(url_for("personal_info"))
            if not last_name or len(last_name) > 30:
                flash("Enter a last name between 1 and 30 characters.", "error")
                return redirect(url_for("personal_info"))

            cursor.execute(
                f"""
                UPDATE `{table}`
                SET first_name = %s, last_name = %s
                WHERE `{id_column}` = %s
                """,
                (first_name, last_name, user_id),
            )
            config.dbserver.commit()
            committed = True
            flash("Personal information updated successfully.", "success")
            return redirect(url_for("personal_info"))

        cursor.execute(
            f"""
            SELECT first_name, last_name
            FROM `{table}`
            WHERE `{id_column}` = %s
            """,
            (user_id,),
        )
        person = cursor.fetchone()
        if person is None:
            abort(403)
        return render_template(
            "personal_info.html",
            first_name=person[0],
            last_name=person[1],
        )
    finally:
        if not committed:
            config.dbserver.rollback()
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
                    "student_id": str(row[1]),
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

@app.route("/remove_student_from_section", methods=["POST"])
def remove_student_from_section():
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
        student_id = request.form.get("student_id")
        section_id = request.form.get("section_id")
        if not student_id or not section_id:
            flash("Missing student or section information.", "error")
            return redirect(url_for("instructor_section"))
        cursor.callproc(
            "instructor_remove_student",
            (user_id, student_id, section_id)
        )
        config.dbserver.commit()
        flash("Student successfully removed from section.", "success")
    except Exception as e:
        config.dbserver.rollback()
        print("Error removing student from section:", e)
        flash(f"Unable to remove student from section: {e}", "error")
    finally:
        cursor.close()
    return redirect(url_for("instructor_section"))


def get_student_section_list(
    cursor,
    student_id=None,
    enrollment_state="all",
    semester=None,
    year=None,
):
    if enrollment_state not in {"all", "available", "enrolled"}:
        raise ValueError("Unsupported section enrollment filter.")

    filters = []
    parameters = []
    if enrollment_state != "all":
        if student_id is None:
            raise ValueError("A student ID is required for enrollment filters.")
        filters.append(
            """
            NOT EXISTS (
                SELECT 1 FROM takes AS enrolled
                WHERE enrolled.section_id = s.section_id
                  AND enrolled.student_id = %s
            )
            """
            if enrollment_state == "available"
            else """
            EXISTS (
                SELECT 1 FROM takes AS enrolled
                WHERE enrolled.section_id = s.section_id
                  AND enrolled.student_id = %s
            )
            """
        )
        parameters.append(student_id)
    if semester:
        filters.append("s.semester = %s")
        parameters.append(semester)
    if year is not None:
        filters.append("s.year = %s")
        parameters.append(year)
    where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

    cursor.execute(
        f"""
        SELECT s.section_id, s.course_id, c.title, s.semester, s.year,
               ts.day, ts.start_hour, ts.start_minute, ts.end_hour,
               ts.end_minute,
               (
                   SELECT GROUP_CONCAT(
                       CONCAT(i.first_name, ' ', i.last_name)
                       ORDER BY i.last_name, i.first_name
                       SEPARATOR ', '
                   )
                   FROM teaches AS t
                   JOIN instructor AS i ON i.instructor_id = t.instructor_id
                   WHERE t.section_id = s.section_id
               ) AS instructors
        FROM section AS s
        JOIN course AS c ON c.course_id = s.course_id
        LEFT JOIN time_slot AS ts ON ts.time_slot_id = s.time_slot_id
        {where_clause}
        ORDER BY s.year DESC, s.semester, s.course_id, s.section_id
        """,
        tuple(parameters),
    )
    sections = []
    for row in cursor.fetchall():
        time_slot = None
        if row[5] is not None:
            time_slot = (
                f"{row[5]} {int(row[6]):02d}:{int(row[7]):02d}-"
                f"{int(row[8]):02d}:{int(row[9]):02d}"
            )
        sections.append(
            {
                "section_id": row[0],
                "course_id": row[1],
                "title": row[2],
                "semester": row[3],
                "year": row[4],
                "time_slot": time_slot,
                "instructor": row[10],
            }
        )
    return sections


@app.route("/courses", methods=["GET"])
def student_courses():
    cursor = config.dbserver.cursor()
    try:
        response = require_role(cursor, "student")
        if response is not None:
            return response

        semester = request.args.get("semester", "").strip()
        year_value = request.args.get("year", "").strip()
        if semester and semester not in {"Fall", "Spring", "Summer"}:
            abort(400)
        try:
            year = int(year_value) if year_value else None
        except ValueError:
            abort(400)
        if year is not None and (year < 1900 or year > 9999):
            abort(400)

        cursor.execute("SELECT DISTINCT year FROM section ORDER BY year DESC")
        years = [row[0] for row in cursor.fetchall()]
        sections = get_student_section_list(
            cursor,
            semester=semester or None,
            year=year,
        )
        return render_template(
            "student/student_courses.html",
            sections=sections,
            years=years,
            selected_semester=semester,
            selected_year=year_value,
        )
    finally:
        config.dbserver.rollback()
        cursor.close()


@app.route("/grades/final", methods=["GET"])
def student_grades():
    user_id = session.get("id")
    cursor = config.dbserver.cursor()
    try:
        response = require_role(cursor, "student")
        if response is not None:
            return response

        cursor.execute(
            """
            SELECT s.course_id, c.title, s.semester, s.year, s.section_id, t.grade
            FROM takes AS t
            JOIN section AS s ON s.section_id = t.section_id
            JOIN course AS c ON c.course_id = s.course_id
            WHERE t.student_id = %s
            ORDER BY s.year DESC, s.semester, s.course_id, s.section_id
            """,
            (user_id,),
        )
        courses_taken = [
            {
                "course_id": row[0],
                "title": row[1],
                "semester": row[2],
                "year": row[3],
                "section_id": row[4],
                "grade": row[5],
            }
            for row in cursor.fetchall()
        ]
        return render_template(
            "student/student_grades.html",
            courses_taken=courses_taken,
        )
    finally:
        config.dbserver.rollback()
        cursor.close()


@app.route("/sections", methods=["GET"])
def student_sections():
    cursor = config.dbserver.cursor()
    try:
        response = require_role(cursor, "student")
        if response is not None:
            return response
        return render_template(
            "student/student_sections.html",
            sections=get_student_section_list(cursor),
        )
    finally:
        config.dbserver.rollback()
        cursor.close()


@app.route("/register", methods=["GET", "POST"])
def student_register():
    user_id = session.get("id")
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "student")
        if response is not None:
            return response

        if request.method == "GET":
            return render_template(
                "student/student_register.html",
                available_sections=get_student_section_list(
                    cursor,
                    user_id,
                    enrollment_state="available",
                ),
            )

        try:
            section_id = int(request.form.get("section_id", "").strip())
        except ValueError:
            flash("Select a valid section.", "error")
            return redirect(url_for("student_register"))
        cursor.execute(
            "SELECT 1 FROM section WHERE section_id = %s",
            (section_id,),
        )
        if not cursor.fetchone():
            flash("That section does not exist.", "error")
            return redirect(url_for("student_register"))
        cursor.execute(
            "SELECT 1 FROM takes WHERE student_id = %s AND section_id = %s",
            (user_id, section_id),
        )
        if cursor.fetchone():
            flash("You are already registered for that section.", "error")
            return redirect(url_for("student_register"))

        cursor.callproc("enroll_student", (user_id, section_id))
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("You have registered for the section.", "success")
        return redirect(url_for("student_register"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


@app.route("/drop", methods=["GET", "POST"])
def student_drop():
    user_id = session.get("id")
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "student")
        if response is not None:
            return response

        if request.method == "GET":
            return render_template(
                "student/student_drop.html",
                enrolled_sections=get_student_section_list(
                    cursor,
                    user_id,
                    enrollment_state="enrolled",
                ),
            )

        try:
            section_id = int(request.form.get("section_id", "").strip())
        except ValueError:
            flash("Select a valid section to drop.", "error")
            return redirect(url_for("student_drop"))
        cursor.execute(
            "SELECT 1 FROM takes WHERE student_id = %s AND section_id = %s",
            (user_id, section_id),
        )
        if not cursor.fetchone():
            flash("You are not registered for that section.", "error")
            return redirect(url_for("student_drop"))

        cursor.callproc("drop_section", (user_id, section_id))
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("You have dropped the section.", "success")
        return redirect(url_for("student_drop"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


# ADMIN ADD COURSES HANDLER
def get_admin_course_data(cursor):
    cursor.execute(
        """
        SELECT course_id, title, credits, department_name
        FROM course
        ORDER BY course_id
        """
    )
    courses = [
        {
            "value": row[0],
            "title": row[1],
            "credits": row[2],
            "department": row[3],
            "label": f"{row[0]} - {row[1]} ({row[2]} credits)",
            "prerequisites": [],
        }
        for row in cursor.fetchall()
    ]

    cursor.execute(
        """
        SELECT course_id, prereq_id
        FROM prereq
        ORDER BY course_id, prereq_id
        """
    )

    prerequisites_by_course = {}
    for row in cursor.fetchall():
        prerequisites_by_course.setdefault(row[0], []).append(row[1])

    for course in courses:
        course["prerequisites"] = prerequisites_by_course.get(
            course["value"], []
        )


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


def get_admin_course_analytics(cursor, courses):
    cursor.execute("SELECT DISTINCT year FROM section ORDER BY year DESC")
    years = [row[0] for row in cursor.fetchall()]
    course_ids = {course["value"] for course in courses}
    semester_order = {"Spring": 1, "Summer": 2, "Fall": 3}

    selected_course_id = request.args.get("average_course_id", "").strip()
    start_semester = request.args.get("start_semester", "").strip()
    start_year_value = request.args.get("start_year", "").strip()
    end_semester = request.args.get("end_semester", "").strip()
    end_year_value = request.args.get("end_year", "").strip()
    average_error = None
    average_result = None
    average_values = (
        selected_course_id,
        start_semester,
        start_year_value,
        end_semester,
        end_year_value,
    )
    if any(average_values):
        if not all(average_values):
            average_error = "Choose a course and complete both ends of the semester range."
        elif (
            selected_course_id not in course_ids
            or start_semester not in semester_order
            or end_semester not in semester_order
        ):
            average_error = "Choose an existing course and valid semesters."
        else:
            try:
                start_year = int(start_year_value)
                end_year = int(end_year_value)
            except ValueError:
                average_error = "Enter valid years for the semester range."
            else:
                start_term = (start_year, semester_order[start_semester])
                end_term = (end_year, semester_order[end_semester])
                if (
                    not 1900 <= start_year <= 9999
                    or not 1900 <= end_year <= 9999
                    or start_term > end_term
                ):
                    average_error = "The semester range is invalid or reversed."
                else:
                    semester_rank = SEMESTER_ORDER_SQL
                    cursor.execute(
                        f"""
                        SELECT AVG({GRADE_POINT_SQL}), COUNT({GRADE_POINT_SQL})
                        FROM section AS s
                        JOIN takes AS t ON t.section_id = s.section_id
                        WHERE s.course_id = %s
                          AND (
                              s.year > %s
                              OR (s.year = %s AND {semester_rank} >= %s)
                          )
                          AND (
                              s.year < %s
                              OR (s.year = %s AND {semester_rank} <= %s)
                          )
                        """,
                        (
                            selected_course_id,
                            start_year,
                            start_year,
                            semester_order[start_semester],
                            end_year,
                            end_year,
                            semester_order[end_semester],
                        ),
                    )
                    average_row = cursor.fetchone()
                    course_title = next(
                        course["title"]
                        for course in courses
                        if course["value"] == selected_course_id
                    )
                    average_result = {
                        "course_id": selected_course_id,
                        "title": course_title,
                        "average_gpa": average_row[0],
                        "grade_count": average_row[1],
                        "start": f"{start_semester} {start_year}",
                        "end": f"{end_semester} {end_year}",
                    }

    selected_ranking_semester = request.args.get(
        "ranking_semester",
        "",
    ).strip()
    ranking_year_value = request.args.get("ranking_year", "").strip()
    ranking_error = None
    best_classes = []
    worst_classes = []
    if selected_ranking_semester or ranking_year_value:
        if selected_ranking_semester not in semester_order or not ranking_year_value:
            ranking_error = "Choose a valid semester and year."
        else:
            try:
                ranking_year = int(ranking_year_value)
            except ValueError:
                ranking_error = "Enter a valid year."
            else:
                if not 1900 <= ranking_year <= 9999:
                    ranking_error = "Enter a year between 1900 and 9999."
                else:
                    cursor.execute(
                        f"""
                        SELECT s.course_id, c.title,
                               AVG({GRADE_POINT_SQL}) AS average_gpa,
                               COUNT({GRADE_POINT_SQL}) AS grade_count
                        FROM section AS s
                        JOIN course AS c ON c.course_id = s.course_id
                        JOIN takes AS t ON t.section_id = s.section_id
                        WHERE s.semester = %s AND s.year = %s
                        GROUP BY s.course_id, c.title
                        HAVING COUNT({GRADE_POINT_SQL}) > 0
                        ORDER BY average_gpa DESC, s.course_id
                        """,
                        (selected_ranking_semester, ranking_year),
                    )
                    class_rows = cursor.fetchall()
                    if class_rows:
                        highest_gpa = max(row[2] for row in class_rows)
                        lowest_gpa = min(row[2] for row in class_rows)
                        best_classes = [
                            {
                                "course_id": row[0],
                                "title": row[1],
                                "average_gpa": row[2],
                                "grade_count": row[3],
                            }
                            for row in class_rows
                            if row[2] == highest_gpa
                        ]
                        worst_classes = [
                            {
                                "course_id": row[0],
                                "title": row[1],
                                "average_gpa": row[2],
                                "grade_count": row[3],
                            }
                            for row in class_rows
                            if row[2] == lowest_gpa
                        ]

    return {
        "years": years,
        "selected_course_id": selected_course_id,
        "start_semester": start_semester,
        "start_year": start_year_value,
        "end_semester": end_semester,
        "end_year": end_year_value,
        "average_error": average_error,
        "average_result": average_result,
        "selected_ranking_semester": selected_ranking_semester,
        "ranking_year": ranking_year_value,
        "ranking_error": ranking_error,
        "best_classes": best_classes,
        "worst_classes": worst_classes,
    }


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
            analytics = get_admin_course_analytics(cursor, courses)
            response_status = (
                400
                if analytics["average_error"] or analytics["ranking_error"]
                else 200
            )
            return (
                render_template(
                    "admin/admin_courses.html",
                    courses=courses,
                    prerequisite_courses=prerequisite_courses,
                    departments=departments,
                    **analytics,
                ),
                response_status,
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
        elif action == "update":
            course_id = request.form.get("course_id", "").strip()
            title = request.form.get("title", "").strip()
            department = request.form.get("department", "").strip()
            
            prerequisite_ids = list(
                dict.fromkeys(
                    value.strip()
                    for value in request.form.getlist("update_prerequisites")
                    if value.strip()
                )
            )
            try:
                credits = int(request.form.get("credits", "").strip())
            except ValueError:
                flash("Credits must be a whole number.", "error")
                return redirect(url_for("admin_course"))
            if not course_id:
                flash("Select a course to update.", "error")
                return redirect(url_for("admin_course"))
            if not title or len(title) > 30:
                flash("Enter a course title between 1 and 30 characters.", "error")
                return redirect(url_for("admin_course"))
            if credits < 1 or credits > 99:
                flash("Credits must be between 1 and 99.", "error")
                return redirect(url_for("admin_course"))
            cursor.execute(
                "SELECT 1 FROM course WHERE course_id = %s",
                (course_id,),
            )
            if not cursor.fetchone():
                flash("That course does not exist.", "error")
                return redirect(url_for("admin_course"))
            cursor.execute(
                "SELECT 1 FROM department WHERE department_name = %s",
                (department,),
            )
            if not cursor.fetchone():
                flash("Select a valid department.", "error")
                return redirect(url_for("admin_course"))
            if course_id in prerequisite_ids:
                flash("A course cannot be its own prerequisite.", "error")
                return redirect(url_for("admin_course"))
            if prerequisite_ids:
                placeholders = ", ".join("%s" for _ in prerequisite_ids)
                cursor.execute(
                    f"""
                    SELECT course_id
                    FROM course
                    WHERE course_id IN ({placeholders})
                    """,
                    tuple(prerequisite_ids),
                )
                found_prerequisites = {
                    row[0] for row in cursor.fetchall()
                }
                if found_prerequisites != set(prerequisite_ids):
                    flash(
                        "Select only existing prerequisite courses.",
                        "error",
                    )
                    return redirect(url_for("admin_course"))
            cursor.execute(
                """
                UPDATE course
                SET title = %s,
                    credits = %s,
                    department_name = %s
                WHERE course_id = %s
                """,
                (title, credits, department, course_id),
            )
            cursor.execute(
                "DELETE FROM prereq WHERE course_id = %s",
                (course_id,),
            )
            for prerequisite_id in prerequisite_ids:
                cursor.execute(
                    """
                    INSERT INTO prereq (course_id, prereq_id)
                    VALUES (%s, %s)
                    """,
                    (course_id, prerequisite_id),
                )
            success_message = "Course updated successfully."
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
            "value": row[0],
            "room_number": row[1],
            "building_value": str(row[3]),
            "capacity": row[2],
            "building_name": row[4],
            "label": f"{row[4]} - Room {row[1]}"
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
        elif action == "update":
            try:
                classroom_id = int(
                    request.form.get("classroom_id", "").strip()
                )
                room_number = int(
                    request.form.get("room_number", "").strip()
                )
                capacity = int(
                    request.form.get("capacity", "").strip()
                )
                building_id = int(
                    request.form.get("building_id", "").strip()
                )
            except (ValueError, AttributeError):
                flash(
                    "Select a classroom and enter valid room information.",
                    "error",
                )
                return redirect(url_for("admin_classroom"))

            if room_number < 1:
                flash("Room number must be positive.", "error")
                return redirect(url_for("admin_classroom"))

            if capacity < 1 or capacity > 9999:
                flash(
                    "Capacity must be between 1 and 9999.",
                    "error",
                )
                return redirect(url_for("admin_classroom"))

            # Verify classroom exists
            cursor.execute(
                "SELECT 1 FROM classroom WHERE classroom_id = %s",
                (classroom_id,),
            )
            if not cursor.fetchone():
                flash("Select a valid classroom.", "error")
                return redirect(url_for("admin_classroom"))

            # Verify building exists
            cursor.execute(
                "SELECT 1 FROM building WHERE building_id = %s",
                (building_id,),
            )
            if not cursor.fetchone():
                flash("Select a valid building.", "error")
                return redirect(url_for("admin_classroom"))

            # Check for duplicate room number in the same building
            cursor.execute(
                """
                SELECT 1 FROM classroom
                WHERE room_number = %s
                  AND building_id = %s
                  AND classroom_id <> %s
                """,
                (room_number, building_id, classroom_id),
            )
            if cursor.fetchone():
                flash(
                    "That room number already exists in this building.",
                    "error",
                )
                return redirect(url_for("admin_classroom"))

            # Execute stored procedure
            cursor.callproc(
                "update_classroom",
                (classroom_id, room_number, building_id, capacity),
            )
            drain_procedure_results(cursor)

            success_message = "Classroom updated successfully."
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


def get_admin_department_data(cursor):
    cursor.execute(
        "SELECT building_id, building_name FROM building ORDER BY building_name"
    )
    buildings = [
        {"value": str(row[0]), "label": row[1]}
        for row in cursor.fetchall()
    ]
    cursor.execute(
        """
        SELECT d.department_name, d.budget, d.building_id,
            b.building_name
        FROM department AS d
        JOIN building AS b ON b.building_id = d.building_id
        ORDER BY d.department_name
        """
    )
    departments = [
        {
            "value": row[0],
            "label": f"{row[0]} - {row[3]} (Budget: {row[1]})",
            "department_name": row[0],
            "budget": row[1],
            "building_value": str(row[2]),
        }
        for row in cursor.fetchall()
    ]
    return buildings, departments


def get_current_academic_term(today=None):
    today = today or date.today()
    if today.month <= 5:
        semester = "Spring"
    elif today.month <= 8:
        semester = "Summer"
    else:
        semester = "Fall"
    return semester, today.year


def get_admin_department_analytics(cursor, semester, year):
    cursor.execute(
        f"""
        SELECT d.department_name,
               AVG(student_metrics.average_gpa) AS average_gpa,
               COUNT(student_metrics.student_id) AS total_students,
               COALESCE(SUM(student_metrics.currently_enrolled), 0)
                   AS currently_enrolled
        FROM department AS d
        LEFT JOIN (
            SELECT st.student_id, st.department_name,
                   AVG({GRADE_POINT_SQL}) AS average_gpa,
                   MAX(
                       CASE
                           WHEN s.year = %s AND s.semester = %s THEN 1
                           ELSE 0
                       END
                   ) AS currently_enrolled
            FROM student AS st
            LEFT JOIN takes AS t ON t.student_id = st.student_id
            LEFT JOIN section AS s ON s.section_id = t.section_id
            GROUP BY st.student_id, st.department_name
        ) AS student_metrics
            ON student_metrics.department_name = d.department_name
        GROUP BY d.department_name
        ORDER BY d.department_name
        """,
        (year, semester),
    )
    return [
        {
            "department_name": row[0],
            "average_gpa": row[1],
            "total_students": row[2],
            "currently_enrolled": row[3],
        }
        for row in cursor.fetchall()
    ]


@app.route("/admin/departments", methods=["GET"])
def admin_departments():
    cursor = config.dbserver.cursor()
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        buildings, departments = get_admin_department_data(cursor)
        current_semester, current_year = get_current_academic_term()
        department_metrics = get_admin_department_analytics(
            cursor,
            current_semester,
            current_year,
        )
        return render_template(
            "admin/admin_departments.html",
            buildings=buildings,
            departments=departments,
            department_metrics=department_metrics,
            current_semester=current_semester,
            current_year=current_year,
        )
    finally:
        config.dbserver.rollback()
        cursor.close()


@app.route("/admin/departments/add", methods=["POST"])
def admin_department_add():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response

        department_name = request.form.get("department_name", "").strip()
        budget_value = request.form.get("budget", "").strip()
        try:
            budget = Decimal(budget_value)
            building_id = int(request.form.get("building_id", "").strip())
        except (InvalidOperation, ValueError):
            flash("Enter a valid budget and select a building.", "error")
            return redirect(url_for("admin_departments"))

        if not department_name or len(department_name) > 30:
            flash("Enter a department name between 1 and 30 characters.", "error")
            return redirect(url_for("admin_departments"))
        if (
            not budget.is_finite()
            or budget <= 0
            or budget > Decimal("9999999999.99")
            or budget.as_tuple().exponent < -2
        ):
            flash("Budget must be positive and have no more than two decimals.", "error")
            return redirect(url_for("admin_departments"))

        cursor.execute(
            "SELECT 1 FROM building WHERE building_id = %s",
            (building_id,),
        )
        if not cursor.fetchone():
            flash("Select a valid building.", "error")
            return redirect(url_for("admin_departments"))
        cursor.execute(
            "SELECT 1 FROM department WHERE department_name = %s",
            (department_name,),
        )
        if cursor.fetchone():
            flash("That department already exists.", "error")
            return redirect(url_for("admin_departments"))

        # The existing add_department procedure inserts into classroom by mistake.
        cursor.execute(
            """
            INSERT INTO department (department_name, budget, building_id)
            VALUES (%s, %s, %s)
            """,
            (department_name, budget, building_id),
        )
        config.dbserver.commit()
        committed = True
        flash("Department added successfully.", "success")
        return redirect(url_for("admin_departments"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


@app.route("/admin/departments/update", methods=["POST"])
def admin_department_update():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        old_department_name = request.form.get(
            "old_department_name", ""
        ).strip()
        new_department_name = request.form.get(
            "department_name", ""
        ).strip()
        budget_value = request.form.get("budget", "").strip()
        building_value = request.form.get("building_id", "").strip()
        if not old_department_name:
            flash("Select a department to update.", "error")
            return redirect(url_for("admin_departments"))
        if not new_department_name or len(new_department_name) > 30:
            flash(
                "Department name must be between 1 and 30 characters.",
                "error"
            )
            return redirect(url_for("admin_departments"))
        try:
            budget = Decimal(budget_value)
            building_id = int(building_value)
        except (InvalidOperation, ValueError):
            flash("Enter a valid budget and select a building.", "error")
            return redirect(url_for("admin_departments"))
        if (
            not budget.is_finite()
            or budget <= 0
            or budget > Decimal("9999999999.99")
            or budget.as_tuple().exponent < -2
        ):
            flash(
                "Budget must be positive and have no more than two decimals.",
                "error"
            )
            return redirect(url_for("admin_departments"))
        cursor.execute(
            "CALL update_department(%s, %s, %s, %s)",
            (
                old_department_name,
                new_department_name,
                budget,
                building_id
            )
        )
        config.dbserver.commit()
        committed = True
        flash("Department updated successfully.", "success")
        return redirect(url_for("admin_departments"))
    except Exception as error:
        flash(str(error), "error")
        return redirect(url_for("admin_departments"))
    finally:
        if not committed:
            config.dbserver.rollback()

        cursor.close()


@app.route("/admin/departments/remove", methods=["POST"])
def admin_department_remove():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response

        department_name = request.form.get("department_id", "").strip()
        if not department_name:
            flash("Select a department to remove.", "error")
            return redirect(url_for("admin_departments"))
        cursor.execute(
            "SELECT 1 FROM department WHERE department_name = %s",
            (department_name,),
        )
        if not cursor.fetchone():
            flash("That department does not exist.", "error")
            return redirect(url_for("admin_departments"))
        for table in ("course", "instructor", "student"):
            cursor.execute(
                f"SELECT 1 FROM `{table}` WHERE department_name = %s LIMIT 1",
                (department_name,),
            )
            if cursor.fetchone():
                flash(
                    "This department is assigned to courses, instructors, or students and cannot be removed.",
                    "error",
                )
                return redirect(url_for("admin_departments"))

        # The existing remove_department procedure's condition matches every row.
        cursor.execute(
            "DELETE FROM department WHERE department_name = %s",
            (department_name,),
        )
        config.dbserver.commit()
        committed = True
        flash("Department removed successfully.", "success")
        return redirect(url_for("admin_departments"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


def get_admin_instructor_data(cursor):
    instructors = fetch_procedure_rows(cursor, "get_instructors")
    instructor_options = [
        {
            "value": str(row[0]),
            "label": f"{row[2]} {row[3]} (ID: {row[0]})",
            "first_name": row[2],
            "last_name": row[3],
            "salary": row[4],
            "department_name": row[5],
        }
        for row in instructors
    ]
    cursor.execute(
        "SELECT department_name FROM department ORDER BY department_name"
    )
    departments = [
        {"value": row[0], "label": row[0]}
        for row in cursor.fetchall()
    ]
    return instructor_options, departments


@app.route("/admin/instructors", methods=["GET"])
def admin_instructors():
    cursor = config.dbserver.cursor()
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        instructors, departments = get_admin_instructor_data(cursor)
        return render_template(
            "admin/admin_instructors.html",
            instructors=instructors,
            departments=departments,
        )
    finally:
        config.dbserver.rollback()
        cursor.close()


@app.route("/admin/instructors/add", methods=["POST"])
def admin_instructor_add():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response

        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        department_name = request.form.get("department_name", "").strip()
        try:
            salary = Decimal(request.form.get("salary", "").strip())
        except InvalidOperation:
            flash("Enter a valid salary.", "error")
            return redirect(url_for("admin_instructors"))

        if not first_name or len(first_name) > 30:
            flash("Enter a first name between 1 and 30 characters.", "error")
            return redirect(url_for("admin_instructors"))
        if not last_name or len(last_name) > 30:
            flash("Enter a last name between 1 and 30 characters.", "error")
            return redirect(url_for("admin_instructors"))
        if (
            not salary.is_finite()
            or salary <= Decimal("29000")
            or salary > Decimal("999999.99")
            or salary.as_tuple().exponent < -2
        ):
            flash("Salary must be greater than 29000 and have at most two decimals.", "error")
            return redirect(url_for("admin_instructors"))
        cursor.execute(
            "SELECT 1 FROM department WHERE department_name = %s",
            (department_name,),
        )
        if not cursor.fetchone():
            flash("Select a valid department.", "error")
            return redirect(url_for("admin_instructors"))

        initial_password = secrets.token_urlsafe(9)
        cursor.callproc(
            "add_instructor",
            (
                generate_password_hash(initial_password),
                first_name,
                last_name,
                salary,
                department_name,
            ),
        )
        created_account = cursor.fetchone()
        drain_procedure_results(cursor)
        if created_account is None:
            raise RuntimeError("The add_instructor procedure did not return an ID.")
        config.dbserver.commit()
        committed = True
        flash(
            f"Instructor account {created_account[0]} created. "
            f"Initial password: {initial_password}",
            "success",
        )
        return redirect(url_for("admin_instructors"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


@app.route("/admin/instructors/update", methods=["POST"])
def admin_instructor_update():
    cursor = config.dbserver.cursor()
    committed = False

    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        try:
            instructor_id = int(
                request.form.get("instructor_id", "").strip()
            )
            salary = Decimal(
                request.form.get("salary", "").strip()
            )
        except (ValueError, InvalidOperation):
            flash("Enter a valid instructor and salary.", "error")
            return redirect(url_for("admin_instructors"))
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        department_name = request.form.get(
            "department_name", ""
        ).strip()
        if not first_name or len(first_name) > 30:
            flash("Enter a valid first name.", "error")
            return redirect(url_for("admin_instructors"))
        if not last_name or len(last_name) > 30:
            flash("Enter a valid last name.", "error")
            return redirect(url_for("admin_instructors"))
        if (
            not salary.is_finite()
            or salary <= Decimal("29000")
            or salary > Decimal("99999999.99")
            or salary.as_tuple().exponent < -2
        ):
            flash(
                "Salary must be greater than 29000 and have at most two decimals.",
                "error"
            )
            return redirect(url_for("admin_instructors"))
        cursor.callproc(
            "update_instructor",
            (
                instructor_id,
                first_name,
                last_name,
                salary,
                department_name,
            ),
        )
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("Instructor updated successfully.", "success")
        return redirect(url_for("admin_instructors"))
    except Exception:
        flash(
            "Unable to update instructor. Check the instructor and department information.",
            "error"
        )
        return redirect(url_for("admin_instructors"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


@app.route("/admin/instructors/remove", methods=["POST"])
def admin_instructor_remove():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        try:
            instructor_id = int(request.form.get("instructor_id", "").strip())
        except ValueError:
            flash("Select a valid instructor.", "error")
            return redirect(url_for("admin_instructors"))
        cursor.execute(
            "SELECT 1 FROM instructor WHERE instructor_id = %s",
            (instructor_id,),
        )
        if not cursor.fetchone():
            flash("That instructor does not exist.", "error")
            return redirect(url_for("admin_instructors"))

        cursor.callproc("delete_instructor", (instructor_id,))
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("Instructor removed successfully.", "success")
        return redirect(url_for("admin_instructors"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()



def get_admin_student_data(cursor):
    students = fetch_procedure_rows(cursor, "get_students")
    student_options = [
        {
            "value": str(row[0]),
            "first_name": row[1],
            "last_name": row[2],
            "tot_cred": row[3],
            "advisor_value": "" if row[4] is None else str(row[4]),
            "department_value": row[5] or "",
            "label": f"{row[1]} {row[2]} (ID: {row[0]})",
        }
        for row in students
    ]
    cursor.execute(
        "SELECT department_name FROM department ORDER BY department_name"
    )
    departments = [
        {"value": row[0], "label": row[0]}
        for row in cursor.fetchall()
    ]
    cursor.execute(
        """
        SELECT instructor_id, first_name, last_name
        FROM instructor
        ORDER BY last_name, first_name, instructor_id
        """
    )
    advisors = [
        {
            "value": str(row[0]),
            "label": f"{row[1]} {row[2]} (ID: {row[0]})",
        }
        for row in cursor.fetchall()
    ]
    return student_options, departments, advisors


@app.route("/admin/students", methods=["GET"])
def admin_students():
    cursor = config.dbserver.cursor()
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        students, departments, advisors = get_admin_student_data(cursor)
        return render_template(
            "admin/admin_students.html",
            students=students,
            departments=departments,
            advisors=advisors,
        )
    finally:
        config.dbserver.rollback()
        cursor.close()


@app.route("/admin/students/add", methods=["POST"])
def admin_student_add():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response

        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        department_name = request.form.get("department_id", "").strip()
        advisor_value = request.form.get("advisor_id", "").strip()
        try:
            credits = int(request.form.get("credits", "").strip())
            advisor_id = int(advisor_value) if advisor_value else None
        except ValueError:
            flash("Credits and advisor must be valid whole numbers.", "error")
            return redirect(url_for("admin_students"))
        if not first_name or len(first_name) > 30:
            flash("Enter a first name between 1 and 30 characters.", "error")
            return redirect(url_for("admin_students"))
        if not last_name or len(last_name) > 30:
            flash("Enter a last name between 1 and 30 characters.", "error")
            return redirect(url_for("admin_students"))
        if credits < 0 or credits > 999:
            flash("Credits must be between 0 and 999.", "error")
            return redirect(url_for("admin_students"))
        cursor.execute(
            "SELECT 1 FROM department WHERE department_name = %s",
            (department_name,),
        )
        if not cursor.fetchone():
            flash("Select a valid department.", "error")
            return redirect(url_for("admin_students"))
        if advisor_id is not None:
            cursor.execute(
                "SELECT 1 FROM instructor WHERE instructor_id = %s",
                (advisor_id,),
            )
            if not cursor.fetchone():
                flash("Select a valid advisor.", "error")
                return redirect(url_for("admin_students"))

        initial_password = secrets.token_urlsafe(9)
        cursor.callproc(
            "add_student",
            (
                generate_password_hash(initial_password),
                first_name,
                last_name,
                credits,
                advisor_id,
                department_name,
            ),
        )
        created_account = cursor.fetchone()
        drain_procedure_results(cursor)
        if created_account is None:
            raise RuntimeError("The add_student procedure did not return an ID.")
        config.dbserver.commit()
        committed = True
        flash(
            f"Student account {created_account[0]} created. "
            f"Initial password: {initial_password}",
            "success",
        )
        return redirect(url_for("admin_students"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


@app.route("/admin/students/update", methods=["POST"])
def admin_student_update():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        try:
            student_id = int(request.form.get("student_id", "").strip())
            credits = int(request.form.get("tot_cred", "").strip())
            advisor_value = request.form.get("advisor_id", "").strip()
            advisor_id = int(advisor_value) if advisor_value else None
        except ValueError:
            flash("Enter valid student information.", "error")
            return redirect(url_for("admin_students"))
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        department_name = request.form.get("department_name", "").strip() or None

        if not first_name or len(first_name) > 30:
            flash("Enter a first name between 1 and 30 characters.", "error")
            return redirect(url_for("admin_students"))
        if not last_name or len(last_name) > 30:
            flash("Enter a last name between 1 and 30 characters.", "error")
            return redirect(url_for("admin_students"))
        if credits < 0 or credits > 999:
            flash("Credits must be between 0 and 999.", "error")
            return redirect(url_for("admin_students"))
        cursor.execute(
            "SELECT 1 FROM student WHERE student_id = %s",
            (student_id,)
        )
        if not cursor.fetchone():
            flash("That student does not exist.", "error")
            return redirect(url_for("admin_students"))
        if advisor_id is not None:
            cursor.execute(
                "SELECT 1 FROM instructor WHERE instructor_id = %s",
                (advisor_id,)
            )
            if not cursor.fetchone():
                flash("Select a valid advisor.", "error")
                return redirect(url_for("admin_students"))
        if department_name is not None:
            cursor.execute(
                "SELECT 1 FROM department WHERE department_name = %s",
                (department_name,)
            )
            if not cursor.fetchone():
                flash("Select a valid department.", "error")
                return redirect(url_for("admin_students"))
        cursor.callproc(
            "update_student",
            (
                student_id,
                first_name,
                last_name,
                credits,
                advisor_id,
                department_name,
            )
        )
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("Student updated successfully.", "success")
        return redirect(url_for("admin_students"))
    
    finally:
        if not committed:
            config.dbserver.rollback()

        cursor.close()

@app.route("/admin/students/remove", methods=["POST"])
def admin_student_remove():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        try:
            student_id = int(request.form.get("student_id", "").strip())
        except ValueError:
            flash("Select a valid student.", "error")
            return redirect(url_for("admin_students"))
        cursor.execute(
            "SELECT 1 FROM student WHERE student_id = %s",
            (student_id,),
        )
        if not cursor.fetchone():
            flash("That student does not exist.", "error")
            return redirect(url_for("admin_students"))

        cursor.callproc("delete_student", (student_id,))
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("Student removed successfully.", "success")
        return redirect(url_for("admin_students"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


def get_admin_section_data(cursor):
    cursor.execute("SELECT course_id, title FROM course ORDER BY course_id")
    courses = [
        {"value": row[0], "label": f"{row[0]} - {row[1]}"}
        for row in cursor.fetchall()
    ]
    cursor.execute(
        """
        SELECT time_slot_id, day, start_hour, start_minute, end_hour, end_minute
        FROM time_slot
        ORDER BY day, start_hour, start_minute, time_slot_id
        """
    )
    time_slot_rows = cursor.fetchall()
    time_slots = {
        int(row[0]): (
            f"{row[1]} {int(row[2]):02d}:{int(row[3]):02d}-"
            f"{int(row[4]):02d}:{int(row[5]):02d}"
        )
        for row in time_slot_rows
    }
    instructors = fetch_procedure_rows(cursor, "get_instructors")
    instructor_options = [
        {
            "value": str(row[0]),
            "label": f"{row[2]} {row[3]} (ID: {row[0]})",
        }
        for row in instructors
    ]
    cursor.execute(
        """
        SELECT s.section_id, s.course_id, s.semester, s.year,
            s.time_slot_id, t.instructor_id
        FROM section AS s
        LEFT JOIN teaches AS t ON t.section_id = s.section_id
        ORDER BY s.section_id
        """
    )

    section_rows = cursor.fetchall()

    sections = [
        {
            "value": str(row[0]),
            "label": (
                f"{row[1]} ({row[2]} {row[3]}, Section {row[0]})"
                + (
                    f" - {time_slots[int(row[4])]} "
                    if row[4] is not None and int(row[4]) in time_slots
                    else ""
                )
            ),
            "course_id": row[1],
            "semester": row[2],
            "year": row[3],
            "time_slot_id": str(row[4]) if row[4] is not None else "",
            "instructor_id": str(row[5]) if row[5] is not None else "",
        }
        for row in section_rows
    ]
    return courses, time_slots, instructor_options, sections


@app.route("/admin/sections", methods=["GET"])
def admin_sections():
    cursor = config.dbserver.cursor()
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        courses, time_slots, instructors, sections = get_admin_section_data(cursor)
        return render_template(
            "admin/admin_sections.html",
            available_courses=courses,
            time_slots=[
                {"value": str(key), "label": value}
                for key, value in time_slots.items()
            ],
            instructors=instructors,
            sections=sections,
        )
    finally:
        config.dbserver.rollback()
        cursor.close()


@app.route("/admin/sections/add", methods=["POST"])
def admin_section_add():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response

        course_id = request.form.get("course_id", "").strip()
        semester = request.form.get("semester", "").strip()
        try:
            year = int(request.form.get("year", "").strip())
            time_slot_id = int(request.form.get("time_slot_id", "").strip())
            instructor_id = int(request.form.get("instructor_id", "").strip())
        except ValueError:
            flash("Select a valid course, year, time slot, and instructor.", "error")
            return redirect(url_for("admin_sections"))
        if semester not in {"Fall", "Spring", "Summer"}:
            flash("Select a valid semester.", "error")
            return redirect(url_for("admin_sections"))
        if year < 1900 or year > 9999:
            flash("Enter a year between 1900 and 9999.", "error")
            return redirect(url_for("admin_sections"))
        cursor.execute(
            "SELECT 1 FROM course WHERE course_id = %s",
            (course_id,),
        )
        if not cursor.fetchone():
            flash("Select a valid course.", "error")
            return redirect(url_for("admin_sections"))
        cursor.execute(
            "SELECT 1 FROM time_slot WHERE time_slot_id = %s",
            (time_slot_id,),
        )
        if not cursor.fetchone():
            flash("Select a valid time slot.", "error")
            return redirect(url_for("admin_sections"))
        cursor.execute(
            "SELECT 1 FROM instructor WHERE instructor_id = %s",
            (instructor_id,),
        )
        if not cursor.fetchone():
            flash("Select a valid instructor.", "error")
            return redirect(url_for("admin_sections"))

        cursor.callproc("add_section", (course_id, semester, year, time_slot_id))
        drain_procedure_results(cursor)
        cursor.execute("SELECT LAST_INSERT_ID()")
        section_id = cursor.fetchone()[0]
        if not section_id:
            raise RuntimeError("The add_section procedure did not create a section ID.")
        cursor.callproc("assign_instructor", (instructor_id, section_id))
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("Section added and instructor assigned successfully.", "success")
        return redirect(url_for("admin_sections"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


@app.route("/admin/sections/update", methods=["POST"])
def admin_section_update():
    cursor = config.dbserver.cursor()
    committed = False

    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response

        # Collect form information
        try:
            section_id = int(request.form.get("section_id", "").strip())
            year = int(request.form.get("year", "").strip())
            time_slot_id = int(request.form.get("time_slot_id", "").strip())
            instructor_value = request.form.get("instructor_id", "").strip()
            instructor_id = int(instructor_value) if instructor_value else None
        except (ValueError, AttributeError):
            flash("Select a valid section, year, and time slot.", "error")
            return redirect(url_for("admin_sections"))

        course_id = request.form.get("course_id", "").strip()
        semester = request.form.get("semester", "").strip()

        # Validate information
        if not course_id:
            flash("Select a valid course.", "error")
            return redirect(url_for("admin_sections"))

        if semester not in {"Fall", "Spring", "Summer"}:
            flash("Select a valid semester.", "error")
            return redirect(url_for("admin_sections"))

        if year < 1900 or year > 9999:
            flash("Enter a year between 1900 and 9999.", "error")
            return redirect(url_for("admin_sections"))

        # Verify section exists
        cursor.execute(
            "SELECT 1 FROM section WHERE section_id = %s",
            (section_id,)
        )
        if not cursor.fetchone():
            flash("Select a valid section.", "error")
            return redirect(url_for("admin_sections"))

        # Verify course exists
        cursor.execute(
            "SELECT 1 FROM course WHERE course_id = %s",
            (course_id,)
        )
        if not cursor.fetchone():
            flash("Select a valid course.", "error")
            return redirect(url_for("admin_sections"))

        # Verify time slot exists
        cursor.execute(
            "SELECT 1 FROM time_slot WHERE time_slot_id = %s",
            (time_slot_id,)
        )
        if not cursor.fetchone():
            flash("Select a valid time slot.", "error")
            return redirect(url_for("admin_sections"))
        # Verify instructor exists
        if instructor_id is not None:
            cursor.execute(
                "SELECT 1 FROM instructor WHERE instructor_id = %s",
                (instructor_id,)
            )
            if not cursor.fetchone():
                flash("Select a valid instructor.", "error")
                return redirect(url_for("admin_sections"))
        # Execute stored procedure
        cursor.callproc(
            "update_section",
            (section_id, course_id, semester, year, time_slot_id)
        )

        drain_procedure_results(cursor)

        # Remove previous instructor assignment
        cursor.execute(
            "DELETE FROM teaches WHERE section_id = %s",
            (section_id,)
        )
        # Assign the newly selected instructor
        if instructor_id is not None:
            cursor.execute(
                "INSERT INTO teaches (instructor_id, section_id) VALUES (%s, %s)",
                (instructor_id, section_id)
            )

        config.dbserver.commit()
        committed = True

        flash("Section updated successfully.", "success")
        return redirect(url_for("admin_sections"))

    except Exception as e:
        flash(f"Error updating section: {str(e)}", "error")
        return redirect(url_for("admin_sections"))

    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


@app.route("/admin/sections/drop", methods=["POST"])
def admin_section_drop():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        try:
            section_id = int(request.form.get("section_id", "").strip())
        except ValueError:
            flash("Select a valid section.", "error")
            return redirect(url_for("admin_sections"))
        cursor.execute(
            "SELECT 1 FROM section WHERE section_id = %s",
            (section_id,),
        )
        if not cursor.fetchone():
            flash("That section does not exist.", "error")
            return redirect(url_for("admin_sections"))

        cursor.callproc("delete_section", (section_id,))
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("Section removed successfully.", "success")
        return redirect(url_for("admin_sections"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


def get_admin_time_slot_data(cursor):
    cursor.execute(
        """
        SELECT time_slot_id, day, start_hour, start_minute, end_hour, end_minute
        FROM time_slot
        ORDER BY time_slot_id
        """
    )
    time_slots = [
        {
            "value": str(row[0]),
            "label": (
                f"{row[1]} {int(row[2]):02d}:{int(row[3]):02d}-"
                f"{int(row[4]):02d}:{int(row[5]):02d} (ID: {row[0]})"
            ),
            "day": row[1],
            "start_hour": int(row[2]),
            "start_minute": int(row[3]),
            "end_hour": int(row[4]),
            "end_minute": int(row[5]),
        }
        for row in cursor.fetchall()
    ]
    return time_slots


@app.route("/admin/time-slots", methods=["GET"])
def admin_time_slots():
    cursor = config.dbserver.cursor()
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        return render_template(
            "admin/admin_timeslots.html",
            time_slots=get_admin_time_slot_data(cursor),
        )
    finally:
        config.dbserver.rollback()
        cursor.close()


@app.route("/admin/time-slots/add", methods=["POST"])
def admin_time_slot_add():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        try:
            start_hour = int(request.form.get("start_hour", "").strip())
            start_minute = int(request.form.get("start_minute", "").strip())
            end_hour = int(request.form.get("end_hour", "").strip())
            end_minute = int(request.form.get("end_minute", "").strip())
        except ValueError:
            flash("Enter valid whole-number start and end times.", "error")
            return redirect(url_for("admin_time_slots"))

        allowed_days = {
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        }
        days = list(dict.fromkeys(request.form.getlist("days")))
        if not days or any(day not in allowed_days for day in days):
            flash("Select at least one valid day.", "error")
            return redirect(url_for("admin_time_slots"))
        if (
            not 0 <= start_hour <= 23
            or not 0 <= end_hour <= 23
            or not 0 <= start_minute <= 59
            or not 0 <= end_minute <= 59
        ):
            flash("Hours must be 0-23 and minutes must be 0-59.", "error")
            return redirect(url_for("admin_time_slots"))
        if (end_hour, end_minute) <= (start_hour, start_minute):
            flash("The end time must be later than the start time.", "error")
            return redirect(url_for("admin_time_slots"))

        cursor.execute("SELECT COALESCE(MAX(time_slot_id), 0) FROM time_slot")
        next_time_slot_id = int(cursor.fetchone()[0]) + 1
        for offset, day in enumerate(days):
            cursor.callproc(
                "add_time_slot",
                (
                    next_time_slot_id + offset,
                    day,
                    start_hour,
                    start_minute,
                    end_hour,
                    end_minute,
                ),
            )
            drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True
        flash("Time slot added successfully.", "success")
        return redirect(url_for("admin_time_slots"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()



@app.route("/admin/time-slots/update", methods=["POST"])
def admin_time_slot_update():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        try:
            time_slot_id = int(
                request.form.get("time_slot_id", "").strip()
            )
            start_hour = int(
                request.form.get("start_hour", "").strip()
            )
            start_minute = int(
                request.form.get("start_minute", "").strip()
            )
            end_hour = int(
                request.form.get("end_hour", "").strip()
            )
            end_minute = int(
                request.form.get("end_minute", "").strip()
            )
        except ValueError:
            flash("Enter valid whole-number time values.", "error")
            return redirect(url_for("admin_time_slots"))

        day = request.form.get("day", "").strip()
        allowed_days = {
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        }
        if day not in allowed_days:
            flash("Select a valid day.", "error")
            return redirect(url_for("admin_time_slots"))
        if (
            not 0 <= start_hour <= 23
            or not 0 <= end_hour <= 23
            or not 0 <= start_minute <= 59
            or not 0 <= end_minute <= 59
        ):
            flash(
                "Hours must be 0-23 and minutes must be 0-59.",
                "error"
            )
            return redirect(url_for("admin_time_slots"))
        if (end_hour, end_minute) <= (start_hour, start_minute):
            flash(
                "The end time must be later than the start time.",
                "error"
            )
            return redirect(url_for("admin_time_slots"))
        cursor.callproc(
            "update_time_slot",
            (
                time_slot_id,
                day,
                start_hour,
                start_minute,
                end_hour,
                end_minute,
            ),
        )
        drain_procedure_results(cursor)
        config.dbserver.commit()
        committed = True

        flash("Time slot updated successfully.", "success")
        return redirect(url_for("admin_time_slots"))
    except Exception:
        flash(
            "Unable to update time slot. Verify that it exists and that all values are valid.",
            "error"
        )
        return redirect(url_for("admin_time_slots"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()



@app.route("/admin/time-slots/remove", methods=["POST"])
def admin_time_slot_remove():
    cursor = config.dbserver.cursor()
    committed = False
    try:
        response = require_role(cursor, "admin")
        if response is not None:
            return response
        try:
            time_slot_id = int(request.form.get("time_slot_id", "").strip())
        except ValueError:
            flash("Select a valid time slot.", "error")
            return redirect(url_for("admin_time_slots"))
        cursor.execute(
            "SELECT 1 FROM time_slot WHERE time_slot_id = %s",
            (time_slot_id,),
        )
        if not cursor.fetchone():
            flash("That time slot does not exist.", "error")
            return redirect(url_for("admin_time_slots"))
        cursor.execute(
            "SELECT 1 FROM section WHERE time_slot_id = %s LIMIT 1",
            (time_slot_id,),
        )
        if cursor.fetchone():
            flash("This time slot is used by a section and cannot be removed.", "error")
            return redirect(url_for("admin_time_slots"))

        # The existing remove_time_slot procedure's condition matches every row.
        cursor.execute(
            "DELETE FROM time_slot WHERE time_slot_id = %s",
            (time_slot_id,),
        )
        config.dbserver.commit()
        committed = True
        flash("Time slot removed successfully.", "success")
        return redirect(url_for("admin_time_slots"))
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()


def get_instructor_prerequisite_data(cursor, instructor_id):
    cursor.execute(
        """
        SELECT department_name
        FROM instructor
        WHERE instructor_id = %s
        """,
        (instructor_id,)
    )
    instructor = cursor.fetchone()
    if instructor is None:
        abort(403)
    department_name = instructor[0]
    cursor.execute(
        """
        SELECT course_id, title
        FROM course
        WHERE department_name = %s
        ORDER BY course_id
        """,
        (department_name,)
    )
    courses = [
        {
            "value": row[0],
            "label": f"{row[0]} - {row[1]}"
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
    available_prerequisites = [
        {
            "value": row[0],
            "label": f"{row[0]} - {row[1]}"
        }
        for row in cursor.fetchall()
    ]
    cursor.execute(
        """
        SELECT course_id, prereq_id
        FROM prereq
        """
    )
    prerequisites = {}
    for row in cursor.fetchall():
        prerequisites.setdefault(row[0], []).append(row[1])
    return (
        department_name,
        courses,
        available_prerequisites,
        prerequisites
    )

@app.route("/instructor_prerequisites", methods=["GET", "POST"])
def instructor_prerequisites():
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
        if request.method == "POST":
            course_id = request.form.get(
                "course_id", ""
            ).strip()
            prerequisite_ids = list(
                dict.fromkeys(
                    value.strip()
                    for value in request.form.getlist("prerequisites")
                    if value.strip()
                )
            )

            cursor.execute(
                """
                SELECT 1
                FROM course AS c
                JOIN instructor AS i
                    ON i.department_name = c.department_name
                WHERE c.course_id = %s
                  AND i.instructor_id = %s
                """,
                (course_id, user_id)
            )
            if not cursor.fetchone():
                abort(403)
            if course_id in prerequisite_ids:
                flash(
                    "A course cannot be its own prerequisite.",
                    "error"
                )
                return redirect(url_for("instructor_prerequisites"))
            if prerequisite_ids:
                placeholders = ", ".join(
                    ["%s"] * len(prerequisite_ids)
                )
                cursor.execute(
                    f"""
                    SELECT course_id
                    FROM course
                    WHERE course_id IN ({placeholders})
                    """,
                    tuple(prerequisite_ids)
                )
                existing_ids = {
                    row[0] for row in cursor.fetchall()
                }
                if existing_ids != set(prerequisite_ids):
                    flash(
                        "Select only existing courses.",
                        "error"
                    )
                    return redirect(url_for("instructor_prerequisites"))
            cursor.execute(
                """
                DELETE FROM prereq
                WHERE course_id = %s
                """,
                (course_id,)
            )
            for prerequisite_id in prerequisite_ids:
                cursor.execute(
                    """
                    INSERT INTO prereq (course_id, prereq_id)
                    VALUES (%s, %s)
                    """,
                    (course_id, prerequisite_id)
                )
            config.dbserver.commit()
            committed = True
            flash(
                "Course prerequisites updated successfully.",
                "success"
            )
            return redirect(url_for("instructor_prerequisites"))
        (
            department_name,
            courses,
            available_prerequisites,
            prerequisites
        ) = get_instructor_prerequisite_data(cursor, user_id)
        return render_template(
            "instructor/instructor_prerequisites.html",
            department_name=department_name,
            courses=courses,
            available_prerequisites=available_prerequisites,
            prerequisites=prerequisites
        )
    finally:
        if not committed:
            config.dbserver.rollback()
        cursor.close()

if __name__ == "__main__":
    app.run()
