import sqlite3
from datetime import datetime


class DatabaseManager:
    def __init__(self, db_name="parking.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self._create_tables()

    def _create_tables(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS parking_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plate TEXT,
                entry_time TEXT,
                exit_time TEXT,
                duration REAL,
                amount REAL
            )
        """)
        self.conn.commit()

    def log_entry(self, plate):
        entry_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute("""
            INSERT INTO parking_logs (plate, entry_time)
            VALUES (?, ?)
        """, (plate, entry_time))
        self.conn.commit()
        print(f"🗄 DB: Entry logged for {plate}")

    def log_exit(self, plate, duration, amount):
        exit_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        self.cursor.execute("""
            UPDATE parking_logs
            SET exit_time = ?, duration = ?, amount = ?
            WHERE plate = ? AND exit_time IS NULL
        """, (exit_time, duration, amount, plate))

        self.conn.commit()
        print(f"🗄 DB: Exit logged for {plate}")

    def get_all_logs(self):
        self.cursor.execute("SELECT * FROM parking_logs")
        return self.cursor.fetchall()

    def close(self):
        self.conn.close()
