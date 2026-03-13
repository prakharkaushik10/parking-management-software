import time
from datetime import datetime


class BillingSystem:
    def __init__(self, rate_per_hour=50):
        self.rate_per_hour = rate_per_hour
        self.active_sessions = {}  # plate -> entry_time

    def start_billing(self, plate):
        if plate not in self.active_sessions:
            self.active_sessions[plate] = time.time()
            print(f"💰 Billing started for {plate}")
        else:
            print(f"⚠ Billing already running for {plate}")

    def stop_billing(self, plate):
        if plate not in self.active_sessions:
            print(f"⚠ No active billing session for {plate}")
            return None

        entry_time = self.active_sessions.pop(plate)
        exit_time = time.time()

        duration_seconds = exit_time - entry_time
        duration_hours = duration_seconds / 3600

        amount = self.rate_per_hour * duration_hours
        amount = round(amount, 2)

        return {
            "plate": plate,
            "entry_time": entry_time,
            "exit_time": exit_time,
            "duration_seconds": duration_seconds,
            "amount": amount
        }
def duration_minutes(seconds):
    return seconds / 60
