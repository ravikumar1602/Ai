from pathlib import Path
import cv2
import threading
import time
import sqlite3
import datetime
import json
import os

from loguru import logger
from ultralytics import YOLO
import face_recognition
from fastapi import FastAPI, Response
import uvicorn


BASE_DIR = Path("C:/JARVIS/surveillance")
ALERT_DIR = BASE_DIR / "alerts"
RECORD_DIR = BASE_DIR / "recordings"
DB_FILE = BASE_DIR / "faces.db"

ALERT_DIR.mkdir(parents=True, exist_ok=True)
RECORD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI()


class CameraSystem:

    def __init__(self, speak_callback=None):

        self.speak = speak_callback

        self.model = YOLO("yolov8n.pt")

        self.cameras = {}
        self.frames = {}

        self.unknown_counter = {}

        self._init_db()

        self._detect_usb_cameras()

        threading.Thread(target=self._start_stream_server, daemon=True).start()

    # -------------------------------------------------------
    # DATABASE
    # -------------------------------------------------------

    def _init_db(self):

        conn = sqlite3.connect(DB_FILE)

        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS faces(
            name TEXT,
            encoding BLOB
        )
        """)

        conn.commit()
        conn.close()

    # -------------------------------------------------------
    # CAMERA DETECTION
    # -------------------------------------------------------

    def _detect_usb_cameras(self):

        index = 0

        while index < 5:

            cap = cv2.VideoCapture(index)

            if cap.read()[0]:

                self._start_camera(index, cap)

            index += 1

    # -------------------------------------------------------
    # START CAMERA THREAD
    # -------------------------------------------------------

    def _start_camera(self, cam_id, cap):

        thread = threading.Thread(
            target=self._camera_loop,
            args=(cam_id, cap),
            daemon=True
        )

        thread.start()

        self.cameras[cam_id] = cap

        logger.info(f"Camera {cam_id} started")

    # -------------------------------------------------------
    # CAMERA LOOP
    # -------------------------------------------------------

    def _camera_loop(self, cam_id, cap):

        frame_count = 0

        writer = None

        while True:

            ret, frame = cap.read()

            if not ret:
                time.sleep(1)
                continue

            self.frames[cam_id] = frame

            frame_count += 1

            if frame_count % 3 != 0:
                continue

            results = self.model(frame)

            persons = []

            for r in results:

                for box in r.boxes:

                    cls = int(box.cls)

                    if cls == 0:

                        x1, y1, x2, y2 = map(int, box.xyxy[0])

                        persons.append((x1, y1, x2, y2))

                        cv2.rectangle(
                            frame,
                            (x1, y1),
                            (x2, y2),
                            (0, 255, 0),
                            2
                        )

            if persons:

                self._process_faces(frame, cam_id)

            self._record_frame(frame, cam_id)

    # -------------------------------------------------------
    # FACE PROCESSING
    # -------------------------------------------------------

    def _process_faces(self, frame, cam_id):

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        faces = face_recognition.face_locations(rgb)

        encodings = face_recognition.face_encodings(rgb, faces)

        known = self._load_known_faces()

        for enc in encodings:

            match = self._match_face(enc, known)

            if match:

                logger.info(f"Known person: {match}")

            else:

                self._handle_unknown(frame, cam_id)

    # -------------------------------------------------------

    def _load_known_faces(self):

        conn = sqlite3.connect(DB_FILE)

        cur = conn.cursor()

        cur.execute("SELECT name,encoding FROM faces")

        rows = cur.fetchall()

        conn.close()

        known = []

        for name, enc in rows:

            known.append((name, json.loads(enc)))

        return known

    # -------------------------------------------------------

    def _match_face(self, encoding, known):

        for name, enc in known:

            if face_recognition.compare_faces([enc], encoding)[0]:

                return name

        return None

    # -------------------------------------------------------
    # UNKNOWN FACE HANDLER
    # -------------------------------------------------------

    def _handle_unknown(self, frame, cam_id):

        self.unknown_counter.setdefault(cam_id, 0)

        self.unknown_counter[cam_id] += 1

        self._save_alert(frame, cam_id)

        if self.unknown_counter[cam_id] == 1:

            if self.speak:

                self.speak(
                    f"Sir, unrecognized person at camera {cam_id}"
                )

        if self.unknown_counter[cam_id] >= 3:

            if self.speak:

                self.speak(
                    "Sir, recurring unknown individual detected"
                )

    # -------------------------------------------------------
    # ALERT SCREENSHOT
    # -------------------------------------------------------

    def _save_alert(self, frame, cam_id):

        name = f"alert_cam{cam_id}_{int(time.time())}.jpg"

        path = ALERT_DIR / name

        cv2.imwrite(str(path), frame)

    # -------------------------------------------------------
    # RECORDING
    # -------------------------------------------------------

    def _record_frame(self, frame, cam_id):

        now = datetime.datetime.now()

        fname = f"cam{cam_id}_{now.strftime('%Y%m%d_%H')}.mp4"

        path = RECORD_DIR / fname

        if not path.exists():

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")

            writer = cv2.VideoWriter(
                str(path),
                fourcc,
                10,
                (frame.shape[1], frame.shape[0])
            )

            writer.write(frame)

        self._cleanup_old_recordings()

    # -------------------------------------------------------

    def _cleanup_old_recordings(self):

        cutoff = time.time() - (7 * 86400)

        for f in RECORD_DIR.glob("*.mp4"):

            if f.stat().st_mtime < cutoff:

                f.unlink()

    # -------------------------------------------------------
    # FACE ENROLLMENT
    # -------------------------------------------------------

    def remember_person(self, name, cam_id=0):

        frame = self.frames.get(cam_id)

        if frame is None:
            return

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        faces = face_recognition.face_locations(rgb)

        enc = face_recognition.face_encodings(rgb, faces)

        if not enc:
            return

        conn = sqlite3.connect(DB_FILE)

        cur = conn.cursor()

        cur.execute(
            "INSERT INTO faces VALUES (?,?)",
            (name, json.dumps(enc[0].tolist()))
        )

        conn.commit()
        conn.close()

        if self.speak:
            self.speak(f"{name} added to known faces")

    # -------------------------------------------------------
    # MJPEG STREAM
    # -------------------------------------------------------

    def _start_stream_server(self):

        @app.get("/camera/{cam_id}")
        def stream(cam_id: int):

            def generate():

                while True:

                    frame = self.frames.get(cam_id)

                    if frame is None:
                        continue

                    _, jpeg = cv2.imencode(".jpg", frame)

                    yield (
                        b"--frame\r\n"
                        b"Content-Type: image/jpeg\r\n\r\n" +
                        jpeg.tobytes() +
                        b"\r\n"
                    )

            return Response(
                generate(),
                media_type="multipart/x-mixed-replace; boundary=frame"
            )

        uvicorn.run(app, host="0.0.0.0", port=8765)

    # -------------------------------------------------------
    # VOICE COMMANDS
    # -------------------------------------------------------

    def handle_command(self, text):

        text = text.lower()

        if "show camera" in text:

            cam = int(text.split()[-1])

            os.system(
                f"start http://localhost:8765/camera/{cam}"
            )

        if "surveillance status" in text:

            cams = len(self.cameras)

            alerts = len(list(ALERT_DIR.glob("*.jpg")))

            if self.speak:

                self.speak(
                    f"Sir, {cams} cameras active. {alerts} alerts recorded."
                )

        if "remember this person as" in text:

            name = text.split("as")[-1].strip()

            self.remember_person(name)
