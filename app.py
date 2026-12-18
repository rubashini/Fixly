
import os
import mysql.connector

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "fixly-development-key")


# Database connection
def get_db_connection():
    return mysql.connector.connect(
        host="127.0.0.1",
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        use_pure=True
    )


# Login protection
def login_required(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return route(*args, **kwargs)
    return wrapper


# Admin protection
def admin_required(route):
    @wraps(route)
    @login_required
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("dashboard"))
        return route(*args, **kwargs)
    return wrapper


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:
            flash("Enter all details. Password must be at least 8 characters.", "danger")
            return render_template("register.html")

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                (name, email, hashed_password)
            )
            connection.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        except mysql.connector.IntegrityError:
            flash("This email is already registered.", "danger")

        finally:
            cursor.close()
            connection.close()

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )
        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


# User dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT * FROM tickets
        WHERE user_id = %s
        ORDER BY created_at DESC
        """,
        (session["user_id"],)
    )
    tickets = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("dashboard.html", tickets=tickets)


# Create support ticket
@app.route("/create-ticket", methods=["GET", "POST"])
@login_required
def create_ticket():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "")
        priority = request.form.get("priority", "Medium")

        if not title or not description:
            flash("Please complete all required fields.", "danger")
            return render_template("create_ticket.html")

        if category not in ["Hardware", "Software", "Network"]:
            flash("Select a valid category.", "danger")
            return render_template("create_ticket.html")

        if priority not in ["Low", "Medium", "High"]:
            flash("Select a valid priority.", "danger")
            return render_template("create_ticket.html")

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO tickets
            (user_id, title, description, category, priority)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                session["user_id"],
                title,
                description,
                category,
                priority
            )
        )

        connection.commit()
        cursor.close()
        connection.close()

        flash("Your support ticket has been created!", "success")
        return redirect(url_for("dashboard"))

    return render_template("create_ticket.html")


# Admin dashboard
@app.route("/admin")
@admin_required
def admin_dashboard():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT tickets.*, users.name AS user_name, users.email
        FROM tickets
        JOIN users ON tickets.user_id = users.id
        ORDER BY tickets.created_at DESC
        """
    )
    tickets = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("admin.html", tickets=tickets)


# Update ticket status
@app.route("/update-ticket/<int:ticket_id>", methods=["POST"])
@admin_required
def update_ticket(ticket_id):
    status = request.form.get("status")

    if status not in ["Open", "In Progress", "Resolved"]:
        flash("Invalid ticket status.", "danger")
        return redirect(url_for("admin_dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "UPDATE tickets SET status = %s WHERE id = %s",
        (status, ticket_id)
    )
    connection.commit()

    cursor.close()
    connection.close()

    flash("Ticket status updated.", "success")
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
