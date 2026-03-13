import csv
import os
from datetime import datetime


class CSVLogger:
    def __init__(self, filename="parking_log.csv"):
        self.filename = filename
        self._init_file()

    def _init_file(self):
        if not os.path.exists(self.filename):
            with open(self.filename, mode="w", newline="") as file:
                writer = csv.writer(file)
                writer.writerow([
                    "Plate",
                    "Event",
                    "Timestamp",
                    "Amount"
                ])

    def log_entry(self, plate):
        self._write_row(plate, "ENTRY", 0)

    def log_exit(self, plate, amount):
        self._write_row(plate, "EXIT", amount)

    def _write_row(self, plate, event, amount):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open(self.filename, mode="a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([
                plate,
                event,
                timestamp,
                amount
            ])

        print(f"📝 CSV Logged: {plate}, {event}, ₹{amount}")
