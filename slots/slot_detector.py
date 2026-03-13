import subprocess
import numpy as np
import cv2
import time
import threading
from utils import get_parking_spots_bboxes, empty_or_not


class SlotDetector:
    def __init__(
        self,
        pi_ip,
        port=9000,
        width=640,
        height=480,
        fps=25,
        mask_path="mask_1920_1080.png",
        step=30
    ):
        self.pi_ip = pi_ip
        self.port = port
        self.width = width
        self.height = height
        self.fps = fps
        self.mask_path = mask_path
        self.step = step

        self.running = False
        self.thread = None

        self.spots_status = []
        self.available_slots = 0
        self.total_slots = 0

        self.previous_frame = None
        self.frame_nmr = 0

        self._load_mask()
        self._init_stream()

    # =============================
    # Load mask and detect slots
    # =============================
    def _load_mask(self):
        mask = cv2.imread(self.mask_path, 0)
        if mask is None:
            raise RuntimeError(f"❌ Mask not found: {self.mask_path}")

        connected_components = cv2.connectedComponentsWithStats(mask, 4, cv2.CV_32S)
        self.spots = get_parking_spots_bboxes(connected_components)

        self.total_slots = len(self.spots)
        self.spots_status = [None for _ in self.spots]

        print(f"✅ Detected {self.total_slots} parking slots")

    # =============================
    # Init SRT stream
    # =============================
    def _init_stream(self):
        self.ffmpeg_cmd = [
            "ffmpeg",
            "-loglevel", "quiet",
            "-fflags", "+genpts",
            "-analyzeduration", "1000000",
            "-probesize", "1000000",
            "-i", f"srt://{self.pi_ip}:{self.port}?mode=caller&latency=120",
            "-vf", f"scale={self.width}:{self.height},fps={self.fps}",
            "-pix_fmt", "bgr24",
            "-f", "rawvideo",
            "-"
        ]

        self.pipe = subprocess.Popen(
            self.ffmpeg_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0
        )

        self.frame_size = self.width * self.height * 3
        self.buffer = b""

    # =============================
    # Frame difference logic
    # =============================
    def _calc_diff(self, im1, im2):
        return np.abs(np.mean(im1) - np.mean(im2))

    # =============================
    # Public API
    # =============================
    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        print("✅ SlotDetector started")

    def stop(self):
        self.running = False
        if self.pipe:
            self.pipe.terminate()
        print("🛑 SlotDetector stopped")

    def get_available_count(self):
        return self.available_slots

    def get_total_slots(self):
        return self.total_slots

    def get_status(self):
        return self.spots_status.copy()

    # =============================
    # Core loop
    # =============================
    def _run(self):
        last_frame_time = time.time()

        while self.running:
            chunk = self.pipe.stdout.read(self.frame_size - len(self.buffer))
            if not chunk:
                if time.time() - last_frame_time < 5:
                    continue
                print("❌ Stream ended")
                break

            self.buffer += chunk

            if len(self.buffer) < self.frame_size:
                continue

            raw = self.buffer[:self.frame_size]
            self.buffer = self.buffer[self.frame_size:]
            last_frame_time = time.time()

            frame = np.frombuffer(raw, np.uint8).reshape(
                (self.height, self.width, 3)
            ).copy()

            self._process_frame(frame)

            self.frame_nmr += 1

        self.stop()

    # =============================
    # Slot logic (from your test.py)
    # =============================
    def _process_frame(self, frame):
        if self.frame_nmr % self.step == 0 and self.previous_frame is not None:
            diffs = [None for _ in self.spots]

            for spot_indx, spot in enumerate(self.spots):
                x1, y1, w, h = spot
                spot_crop = frame[y1:y1 + h, x1:x1 + w, :]
                prev_crop = self.previous_frame[y1:y1 + h, x1:x1 + w, :]
                diffs[spot_indx] = self._calc_diff(spot_crop, prev_crop)

        if self.frame_nmr % self.step == 0:
            if self.previous_frame is None:
                arr_ = range(len(self.spots))
            else:
                max_diff = np.max(diffs) if np.max(diffs) != 0 else 1
                arr_ = [j for j in np.argsort(diffs) if diffs[j] / max_diff > 0.4]

            for spot_indx in arr_:
                x1, y1, w, h = self.spots[spot_indx]
                spot_crop = frame[y1:y1 + h, x1:x1 + w, :]
                spot_status = empty_or_not(spot_crop)
                self.spots_status[spot_indx] = spot_status

        if self.frame_nmr % self.step == 0:
            self.previous_frame = frame.copy()

        self.available_slots = sum(1 for s in self.spots_status if s)