import cv2
import torch
import re
import time
import threading
from paddleocr import PaddleOCR


class DualANPRSystem:
    def __init__(
        self,
        entry_stream,
        exit_stream,
        on_entry_callback,
        on_exit_callback,
        weights="best.pt",
        conf_thres=0.15,
        cooldown=5
    ):
        self.entry_stream = entry_stream
        self.exit_stream = exit_stream
        self.on_entry_callback = on_entry_callback
        self.on_exit_callback = on_exit_callback
        self.cooldown = cooldown

        print("🔄 Loading YOLO model...")
        self.model = torch.hub.load(
            "ultralytics/yolov5",
            "custom",
            path=weights,
            force_reload=False
        )
        self.model.conf = conf_thres
        self.model.eval()

        print("🔄 Loading OCR...")
        self.ocr = PaddleOCR(use_angle_cls=False, lang="en", show_log=False)

        self.cap_entry = cv2.VideoCapture(self.entry_stream)
        self.cap_exit = cv2.VideoCapture(self.exit_stream)

        if not self.cap_entry.isOpened():
            raise RuntimeError("❌ Entry camera not accessible")

        if not self.cap_exit.isOpened():
            raise RuntimeError("❌ Exit camera not accessible")

        self.last_seen = {}
        self.running = False

        self.entry_thread = None
        self.exit_thread = None

        print("✅ ANPR system ready")

    # ==========================
    # HELPERS
    # ==========================
    def _fix_orientation(self, img):
        return cv2.flip(img, 1)

    def _clean_plate(self, text):
        text = text.upper()
        text = re.sub(r"[^A-Z0-9]", "", text)
        text = text.replace("IND", "").replace("IN", "")

        patterns = [
            r"[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}",
            r"[0-9]{2}[A-Z]{2}[0-9]{4}[A-Z]?"
        ]

        for p in patterns:
            m = re.search(p, text)
            if m:
                return m.group()

        return ""

    # ==========================
    # CORE LOGIC
    # ==========================
    def _process_frame(self, frame, cam_type):
        results = self.model(frame)
        detections = results.xyxy[0].cpu().numpy()

        for det in detections:
            x1, y1, x2, y2, conf, cls = det
            x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])

            crop = frame[y1:y2, x1:x2]
            if crop.size == 0:
                continue

            crop = self._fix_orientation(crop)

            ocr_result = self.ocr.ocr(crop, cls=False)

            raw_text = ""
            if ocr_result:
                for line in ocr_result:
                    if line is None:
                        continue
                    for word in line:
                        raw_text += word[1][0] + " "

            plate = self._clean_plate(raw_text)

            if plate:
                now = time.time()

                if plate in self.last_seen and now - self.last_seen[plate] < self.cooldown:
                    continue

                self.last_seen[plate] = now

                if cam_type == "ENTRY":
                    print(f"📥 Detected ENTRY: {plate}")
                    self.on_entry_callback(plate)

                elif cam_type == "EXIT":
                    print(f"📤 Detected EXIT: {plate}")
                    self.on_exit_callback(plate)

                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(
                    frame,
                    plate,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    (0, 255, 0),
                    2
                )

        return frame

    # ==========================
    # THREAD LOOPS
    # ==========================
    def _entry_loop(self):
        while self.running:
            ret, frame = self.cap_entry.read()
            if not ret:
                continue

            frame = self._process_frame(frame, "ENTRY")
            cv2.imshow("ENTRY CAMERA", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                self.stop()
                break

    def _exit_loop(self):
        while self.running:
            ret, frame = self.cap_exit.read()
            if not ret:
                continue

            frame = self._process_frame(frame, "EXIT")
            cv2.imshow("EXIT CAMERA", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                self.stop()
                break

    # ==========================
    # PUBLIC API
    # ==========================
    def start(self):
        self.running = True

        self.entry_thread = threading.Thread(target=self._entry_loop, daemon=True)
        self.exit_thread = threading.Thread(target=self._exit_loop, daemon=True)

        self.entry_thread.start()
        self.exit_thread.start()

        print("🚀 ANPR system started")

    def stop(self):
        self.running = False

        if self.cap_entry:
            self.cap_entry.release()
        if self.cap_exit:
            self.cap_exit.release()

        cv2.destroyAllWindows()
        print("🛑 ANPR system stopped")
