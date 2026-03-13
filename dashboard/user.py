from flask import Blueprint, render_template, session, redirect, url_for
import sqlite3

user_bp = Blueprint("user", __name__, url_prefix="/user")

DB = "../parking.db"

def user_required():
    return "user" in session and session.get("role") == "user"

@user_bp.route("/dashboard")
def dashboard():
    if not user_required():
        return redirect(url_for("auth.login"))

    email = session["user"]

    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("SELECT * FROM parking_logs ORDER BY id DESC LIMIT 200")
    logs = cur.fetchall()
    conn.close()

    return render_template("user_dashboard.html", logs=logs, email=email)
