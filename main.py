import time
import threading

from slots.slot_detector import SlotDetector
from anpr.anpr_system import DualANPRSystem
from billing.billing import BillingSystem
from csv_logging.csv_logger import CSVLogger
from database.db_manager import DatabaseManager
from barrier.servo_controller import GateController

# Flask dashboard
from dashboard.app import app, attach_systems


# ==============================
# CONFIG
# ==============================
PI_IP = "192.168.1.50"
SRT_PORT = 9000
MASK_PATH = "mask_1920_1080.png"

ENTRY_STREAM = "http://192.168.1.101/stream"
EXIT_STREAM  = "http://192.168.1.102/stream"

ENTRY_GATE_IP = "192.168.1.101"
EXIT_GATE_IP  = "192.168.1.102"

YOLO_WEIGHTS = "best.pt"
CONF_THRES = 0.15

RATE_PER_HOUR = 50


# ==============================
# SYSTEM STATE
# ==============================
vehicles_inside = set()


# ==============================
# INIT MODULES
# ==============================
slot_detector = SlotDetector(
    pi_ip=PI_IP,
    port=SRT_PORT,
    mask_path=MASK_PATH
)

billing = BillingSystem(rate_per_hour=RATE_PER_HOUR)
csv_logger = CSVLogger(filename="parking_log.csv")
db = DatabaseManager(db_name="parking.db")

gate = GateController(
    entry_ip=ENTRY_GATE_IP,
    exit_ip=EXIT_GATE_IP
)


# ==============================
# CALLBACKS
# ==============================
def on_vehicle_entry(plate_number):
    global vehicles_inside

    available = slot_detector.get_available_count()
    print(f"📥 Entry request: {plate_number}")

    if available > 0:
        if plate_number not in vehicles_inside:
            vehicles_inside.add(plate_number)

            print(f"🟢 ENTRY ALLOWED: {plate_number}")
            billing.start_billing(plate_number)
            csv_logger.log_entry(plate_number)
            db.log_entry(plate_number)

            gate.open_entry_gate()

        else:
            print(f"⚠ Already inside: {plate_number}")
    else:
        print("❌ Parking FULL — Entry Denied")


def on_vehicle_exit(plate_number):
    global vehicles_inside

    print(f"📤 Exit request: {plate_number}")

    if plate_number in vehicles_inside:
        vehicles_inside.remove(plate_number)

        bill = billing.stop_billing(plate_number)
        if bill:
            print(f"💰 Final Bill: ₹{bill['amount']}")
            csv_logger.log_exit(plate_number, bill["amount"])
            db.log_exit(
                plate_number,
                bill["duration_seconds"],
                bill["amount"]
            )

            gate.open_exit_gate()

    else:
        print(f"⚠ Unknown vehicle exit: {plate_number}")


# ==============================
# START SLOT DETECTOR
# ==============================
slot_detector.start()


# ==============================
# START ANPR
# ==============================
anpr = DualANPRSystem(
    entry_stream=ENTRY_STREAM,
    exit_stream=EXIT_STREAM,
    on_entry_callback=on_vehicle_entry,
    on_exit_callback=on_vehicle_exit,
    weights=YOLO_WEIGHTS,
    conf_thres=CONF_THRES
)

anpr.start()


# ==============================
# CONNECT TO DASHBOARD (CRITICAL)
# ==============================
attach_systems(slot_detector, gate)


# ==============================
# START FLASK DASHBOARD
# ==============================
def start_dashboard():
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

dashboard_thread = threading.Thread(target=start_dashboard, daemon=True)
dashboard_thread.start()


print("🚀 Smart Parking System Started")
print("🌐 Dashboard: http://localhost:5000")
print("👑 Admin: admin@parking.com / admin123")


# ==============================
# STATUS LOOP
# ==============================
try:
    while True:
        available = slot_detector.get_available_count()
        total = slot_detector.get_total_slots()

        print("=" * 40)
        print(f"🅿 Available Slots: {available}/{total}")
        print(f"🚗 Vehicles inside: {len(vehicles_inside)}")
        print("=" * 40)

        time.sleep(2)

except KeyboardInterrupt:
    print("Stopping system...")
    slot_detector.stop()
    anpr.stop()
    db.close()
