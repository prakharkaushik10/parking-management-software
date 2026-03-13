from flask import Blueprint, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint("auth", __name__)

DB = "../parking.db"

ADMIN_EMAIL = "admin@parking.com"
ADMIN_PASSWORD = "admin123"

def get_db():
    return sqlite3.connect(DB)

@auth_bp.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        # Admin login
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            session["user"] = email
            session["role"] = "admin"
            return redirect(url_for("admin.dashboard"))

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT email, password FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user[1], password):
            session["user"] = email
            session["role"] = "user"
            return redirect(url_for("user.dashboard"))

        return "Invalid credentials"

    return render_template("login.html")

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS users (email TEXT, password TEXT)")
        cur.execute("INSERT INTO users VALUES (?,?)", (email, password))
        conn.commit()
        conn.close()

        return redirect(url_for("auth.login"))

    return render_template("register.html")

@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
