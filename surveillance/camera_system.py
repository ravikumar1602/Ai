from pathlib import Path
import cv2
import threading
import time
import sqlite3
import datetime
import json
import os
import numpy as np

from loguru import logger
from ultralytics import YOLO
import insightface
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
import uvicorn

from server.security_config import (
    SecurityConfigError,
    build_uvicorn_ssl_kwargs,
    load_security_settings,
    verify_access_token,
)
from surveillance.vision_pipeline import VisionPipeline


BASE_DIR = Path("C:/JARVIS/surveillance")
ALERT_DIR = BASE_DIR / "alerts"
RECORD_DIR = BASE_DIR / "recordings"
DB_FILE = BASE_DIR / "faces.db"
STREAM_PORT = 8766
STREAM_FPS = 25
JPEG_QUALITY = 80

ALERT_DIR.mkdir(parents=True, exist_ok=True)
RECORD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI()


class CameraSystem:

    def __init__(self, speak_callback=None):

        self.speak = speak_callback

        self.model = YOLO("yolov8n.pt")
        self.vision_pipeline = VisionPipeline(model_path="yolov8n.pt", detector=self.model)

        # Initialize InsightFace
        try:
            self.face_app = insightface.app.FaceAnalysis(name='buffalo_l')
            self.face_app.prepare(ctx_id=0, det_size=(640, 640))
        except Exception as e:
            logger.warning(f"InsightFace not available: {e}")
            self.face_app = None

        self.cameras = {}
        self.frames = {}
        self.jpeg_frames = {}

        self.unknown_counter = {}
        self.last_gesture_alert = {}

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
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap.set(cv2.CAP_PROP_FPS, STREAM_FPS)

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

            frame_count += 1
            display_frame = frame

            if frame_count % 3 == 0:

                results = self.model(frame, verbose=False)

                persons = []

                for r in results:

                    for box in r.boxes:

                        cls = int(box.cls)

                        if cls == 0:

                            x1, y1, x2, y2 = map(int, box.xyxy[0])

                            persons.append((x1, y1, x2, y2))

                            cv2.rectangle(
                                display_frame,
                                (x1, y1),
                                (x2, y2),
                                (0, 255, 0),
                                2
                            )

                # Clean single-line status update
                if persons:
                    person_count = len(persons)
                    print(f"\rCamera {cam_id}: {person_count} person(s) detected", end="", flush=True)
                else:
                    print(f"\rCamera {cam_id}: No persons detected     ", end="", flush=True)

                if persons:

                    self._process_faces(display_frame, cam_id)

                # Advanced scene understanding pass for telemetry.
                try:
                    scene = self.vision_pipeline.analyze(display_frame)
                    if scene.gestures and self.speak:
                        now = time.time()
                        last = self.last_gesture_alert.get(cam_id, 0)
                        if now - last >= 20:
                            self.last_gesture_alert[cam_id] = now
                            self.speak(f"Gesture detected on camera {cam_id}")
                except Exception as e:
                    logger.debug(f"Vision pipeline error: {e}")

                self._record_frame(display_frame, cam_id)

            self.frames[cam_id] = display_frame

            ok, jpeg = cv2.imencode(
                ".jpg",
                display_frame,
                [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY]
            )

            if ok:
                self.jpeg_frames[cam_id] = jpeg.tobytes()

    # -------------------------------------------------------
    # FACE PROCESSING
    # -------------------------------------------------------

    def _process_faces(self, frame, cam_id):

        # Use InsightFace for face detection and recognition
        if self.face_app is None:
            return
            
        faces = self.face_app.get(frame)

        known = self._load_known_faces()

        for face in faces:

            if face.det_score < 0.5:  # Confidence threshold
                continue

            # Get face embedding
            embedding = face.embedding

            match = self._match_face(embedding, known)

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

    def _match_face(self, embedding, known):

        for name, enc in known:

            # Convert stored embedding back to numpy array
            stored_emb = np.array(enc)

            # Calculate cosine similarity
            similarity = np.dot(embedding, stored_emb) / (np.linalg.norm(embedding) * np.linalg.norm(stored_emb))

            if similarity > 0.6:  # Threshold for match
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

        if frame is None or self.face_app is None:
            return

        # Use InsightFace for face detection and enrollment
        faces = self.face_app.get(frame)

        if not faces:
            return

        # Get the first face with good confidence
        for face in faces:
            if face.det_score > 0.5:
                embedding = face.embedding.tolist()
                
                conn = sqlite3.connect(DB_FILE)

                cur = conn.cursor()

                cur.execute(
                    "INSERT INTO faces VALUES (?,?)",
                    (name, json.dumps(embedding))
                )

                conn.commit()
                conn.close()

                if self.speak:
                    self.speak(f"{name} added to known faces")
                return

    # -------------------------------------------------------
    # MJPEG STREAM
    # -------------------------------------------------------

    def _start_stream_server(self):

        @app.get("/camera/{cam_id}")
        def stream(cam_id: int, request: Request, token: str | None = None):
            self._authorize_media_request(request, token)

            def generate():
                frame_interval = 1 / STREAM_FPS

                while True:

                    jpeg = self.jpeg_frames.get(cam_id)

                    if jpeg is None:
                        time.sleep(frame_interval)
                        continue

                    yield (
                        b"--frame\r\n"
                        b"Content-Type: image/jpeg\r\n\r\n" +
                        jpeg +
                        b"\r\n"
                    )

                    time.sleep(frame_interval)

            return StreamingResponse(
                generate(),
                media_type="multipart/x-mixed-replace; boundary=frame",
                headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"}
            )

        @app.get("/camera/{cam_id}/snapshot")
        def snapshot(cam_id: int, request: Request, token: str | None = None):
            self._authorize_media_request(request, token)

            frame = self.frames.get(cam_id)

            if frame is None:
                raise HTTPException(status_code=404, detail="Camera frame not available")

            ok, jpeg = cv2.imencode(".jpg", frame)

            if not ok:
                raise HTTPException(status_code=500, detail="Unable to encode frame")

            return Response(
                content=jpeg.tobytes(),
                media_type="image/jpeg",
                headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"}
            )

        @app.get("/alerts/{filename}")
        def alert_image(filename: str, request: Request, token: str | None = None):
            self._authorize_media_request(request, token)

            alert_path = (ALERT_DIR / filename).resolve()

            if alert_path.parent != ALERT_DIR.resolve() or not alert_path.exists():
                raise HTTPException(status_code=404, detail="Alert image not found")

            return FileResponse(
                path=alert_path,
                media_type="image/jpeg",
                headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"}
            )

        settings = load_security_settings()
        logger.info(
            f"Starting camera stream server on "
            f"{settings.http_scheme}://0.0.0.0:{STREAM_PORT}"
        )
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=STREAM_PORT,
            **build_uvicorn_ssl_kwargs(),
        )

    def _authorize_media_request(self, request: Request, token: str | None) -> None:
        client_host = request.client.host if request.client else None

        if client_host in {"127.0.0.1", "::1"}:
            return

        if not token:
            raise HTTPException(status_code=401, detail="Missing media token")

        try:
            verify_access_token(token)
        except SecurityConfigError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

    # -------------------------------------------------------
    # VOICE COMMANDS
    # -------------------------------------------------------

    def handle_command(self, text):

        text = text.lower()

        if "show camera" in text:

            cam = int(text.split()[-1])

            os.system(
                f"start http://localhost:{STREAM_PORT}/camera/{cam}"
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
