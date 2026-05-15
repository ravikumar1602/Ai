from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

import cv2
from loguru import logger

try:
    from ultralytics import YOLO  # type: ignore
except Exception:
    YOLO = None

try:
    import mediapipe as mp  # type: ignore
except Exception:
    mp = None

try:
    import pytesseract  # type: ignore
except Exception:
    pytesseract = None


@dataclass(slots=True)
class VisionFrameResult:
    objects: List[Dict[str, Any]]
    faces: List[Dict[str, Any]]
    ocr_text: str
    gestures: List[str]
    scene_summary: str


class VisionPipeline:
    def __init__(self, model_path: str = "yolov8n.pt", detector=None) -> None:
        self.detector = detector if detector is not None else (YOLO(model_path) if YOLO is not None else None)
        self.hands = mp.solutions.hands.Hands() if mp is not None else None

    def analyze(self, frame) -> VisionFrameResult:
        objects = self._detect_objects(frame)
        faces = self._detect_faces(frame)
        ocr_text = self._extract_text(frame)
        gestures = self._detect_gestures(frame)
        scene_summary = self._summarize_scene(objects, faces, ocr_text, gestures)
        return VisionFrameResult(
            objects=objects,
            faces=faces,
            ocr_text=ocr_text,
            gestures=gestures,
            scene_summary=scene_summary,
        )

    def _detect_objects(self, frame) -> List[Dict[str, Any]]:
        if self.detector is None:
            return []
        out = []
        try:
            result = self.detector(frame, verbose=False)[0]
            names = result.names
            for box in result.boxes:
                cls = int(box.cls)
                conf = float(box.conf)
                out.append({"label": names.get(cls, str(cls)), "confidence": conf})
        except Exception as exc:
            logger.warning(f"Object detection failed: {exc}")
        return out

    def _detect_faces(self, frame) -> List[Dict[str, Any]]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = cascade.detectMultiScale(gray, 1.1, 4)
        return [{"x": int(x), "y": int(y), "w": int(w), "h": int(h)} for x, y, w, h in faces]

    def _extract_text(self, frame) -> str:
        if pytesseract is None:
            return ""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            return pytesseract.image_to_string(gray).strip()
        except Exception:
            return ""

    def _detect_gestures(self, frame) -> List[str]:
        if self.hands is None:
            return []
        gestures = []
        try:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = self.hands.process(rgb)
            if result.multi_hand_landmarks:
                gestures.append("hand_detected")
        except Exception:
            pass
        return gestures

    @staticmethod
    def _summarize_scene(objects: List[Dict[str, Any]], faces: List[Dict[str, Any]], ocr_text: str, gestures: List[str]) -> str:
        return (
            f"Objects={len(objects)}, Faces={len(faces)}, "
            f"OCR={'yes' if bool(ocr_text) else 'no'}, Gestures={','.join(gestures) if gestures else 'none'}"
        )
