import requests
import time


class GateController:
    def __init__(self, entry_ip, exit_ip, timeout=2, retries=3):
        self.entry_ip = entry_ip
        self.exit_ip = exit_ip
        self.timeout = timeout
        self.retries = retries

    # =========================
    # Internal request helper
    # =========================
    def _send_request(self, url):
        for attempt in range(1, self.retries + 1):
            try:
                r = requests.get(url, timeout=self.timeout)
                if r.status_code == 200:
                    return True
            except Exception as e:
                print(f"⚠ Gate request failed (Attempt {attempt}/{self.retries}):", e)

            time.sleep(0.5)

        return False

    # =========================
    # ENTRY Gate
    # =========================
    def open_entry_gate(self):
        url = f"http://{self.entry_ip}/open"
        success = self._send_request(url)
        if success:
            print("🚪 ENTRY gate opened")
        else:
            print("❌ Failed to open ENTRY gate")

    def close_entry_gate(self):
        url = f"http://{self.entry_ip}/close"
        success = self._send_request(url)
        if success:
            print("🚪 ENTRY gate closed")
        else:
            print("❌ Failed to close ENTRY gate")

    # =========================
    # EXIT Gate
    # =========================
    def open_exit_gate(self):
        url = f"http://{self.exit_ip}/open"
        success = self._send_request(url)
        if success:
            print("🚪 EXIT gate opened")
        else:
            print("❌ Failed to open EXIT gate")

    def close_exit_gate(self):
        url = f"http://{self.exit_ip}/close"
        success = self._send_request(url)
        if success:
            print("🚪 EXIT gate closed")
        else:
            print("❌ Failed to close EXIT gate")
