from flask import Blueprint, Response
import cv2
import time

stream_bp = Blueprint("stream", __name__)

slot_detector_ref = None

def set_slot_detector(detector):
    global slot_detector_ref
    slot_detector_ref = detector

def mjpeg_generator():
    while True:
        if slot_detector_ref is None:
            time.sleep(0.2)
            continue

        frame = slot_detector_ref.get_latest_frame()
        if frame is None:
            time.sleep(0.05)
            continue

        ret, jpeg = cv2.imencode('.jpg', frame)
        if not ret:
            continue

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')

@stream_bp.route("/stream/slot")
def slot_stream():
    return Response(
        mjpeg_generator(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )
