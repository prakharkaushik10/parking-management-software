from flask import Blueprint, render_template, session, redirect, url_for, jsonify, request
import sqlite3

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

DB = "../parking.db"

gate_controller = None
slot_detector_ref = None

def set_gate_controller(gate):
    global gate_controller
    gate_controller = gate

def set_slot_detector(detector):
    global slot_detector_ref
    slot_detector_ref = detector

def admin_required():
    return "user" in session and session.get("role") == "admin"

# ========== Pages ==========

@admin_bp.route("/dashboard")
def dashboard():
    if not admin_required():
        return redirect(url_for("auth.login"))
    return render_template("admin_overview.html")

@admin_bp.route("/logs")
def logs_page():
    if not admin_required():
        return redirect(url_for("auth.login"))
    return render_template("admin_logs.html")

@admin_bp.route("/users")
def users_page():
    if not admin_required():
        return redirect(url_for("auth.login"))

    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("SELECT email FROM users")
    users = cur.fetchall()
    conn.close()

    return render_template("admin_users.html", users=users)

@admin_bp.route("/streams")
def streams_page():
    if not admin_required():
        return redirect(url_for("auth.login"))
    return render_template("admin_streams.html")

@admin_bp.route("/revenue")
def revenue_page():
    if not admin_required():
        return redirect(url_for("auth.login"))
    return render_template("admin_revenue.html")

# ========== APIs ==========

@admin_bp.route("/api/stats")
def api_stats():
    if not admin_required():
        return jsonify({"error": "unauthorized"}), 403

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("SELECT SUM(amount) FROM parking_logs")
    revenue = cur.fetchone()[0] or 0

    cur.execute("SELECT COUNT(*) FROM parking_logs WHERE exit_time IS NULL")
    inside = cur.fetchone()[0]

    conn.close()

    slots = slot_detector_ref.get_available_count() if slot_detector_ref else "N/A"

    return jsonify({
        "revenue": revenue,
        "inside": inside,
        "slots": slots
    })

@admin_bp.route("/api/logs/search")
def search_logs():
    if not admin_required():
        return jsonify({"error": "unauthorized"}), 403

    plate = request.args.get("plate", "")
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")

    query = "SELECT * FROM parking_logs WHERE 1=1"
    params = []

    if plate:
        query += " AND plate LIKE ?"
        params.append(f"%{plate}%")

    if start_date:
        query += " AND entry_time >= ?"
        params.append(start_date)

    if end_date:
        query += " AND entry_time <= ?"
        params.append(end_date)

    query += " ORDER BY id DESC LIMIT 500"

    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute(query, params)
    logs = cur.fetchall()
    conn.close()

    return jsonify(logs)

@admin_bp.route("/api/charts")
def api_charts():
    if not admin_required():
        return jsonify({"error": "unauthorized"}), 403

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
        SELECT substr(entry_time,1,10), SUM(amount)
        FROM parking_logs GROUP BY substr(entry_time,1,10)
    """)
    rows = cur.fetchall()

    dates = [r[0] for r in rows]
    revenue = [r[1] or 0 for r in rows]

    cur.execute("""
        SELECT substr(entry_time,12,2), COUNT(*)
        FROM parking_logs GROUP BY substr(entry_time,12,2)
    """)
    peak_rows = cur.fetchall()

    hours = [r[0] for r in peak_rows]
    peak = [r[1] for r in peak_rows]

    conn.close()

    return jsonify({
        "dates": dates,
        "revenue": revenue,
        "vehicles": revenue,  # placeholder
        "hours": hours,
        "peak": peak
    })

# ========== Gate Controls ==========

@admin_bp.route("/gate/entry/open")
def open_entry_gate():
    if not admin_required():
        return "Unauthorized", 403
    if gate_controller:
        gate_controller.open_entry_gate()
        return "Entry gate opened"
    return "Gate controller missing", 500

@admin_bp.route("/gate/exit/open")
def open_exit_gate():
    if not admin_required():
        return "Unauthorized", 403
    if gate_controller:
        gate_controller.open_exit_gate()
        return "Exit gate opened"
    return "Gate controller missing", 500
