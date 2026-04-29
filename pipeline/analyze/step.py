from __future__ import annotations

import cv2
import numpy as np

try:
    import mediapipe as mp
except Exception:  # pragma: no cover
    mp = None

try:
    from deepface import DeepFace
except Exception:  # pragma: no cover
    DeepFace = None


class AnalyzeStep:
    name = "analyze"

    def __init__(self, scene_threshold: float = 0.35, peak_threshold: float = 0.8) -> None:
        self.scene_threshold = scene_threshold
        self.peak_threshold = peak_threshold

    def run(self, video_path: str, context: dict) -> str:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video for analysis: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

        face_detector = None
        haar_detector = None
        if mp is not None:
            face_detector = mp.solutions.face_detection.FaceDetection(
                model_selection=1,
                min_detection_confidence=0.6,
            )
        else:
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            haar_detector = cv2.CascadeClassifier(cascade_path)

        scenes: list[dict] = []
        faces: list[dict] = []
        emotions: list[dict] = []
        peaks: list[dict] = []

        prev_hist = None
        scene_start = 0.0
        sample_step = max(int(fps // 2), 1)  # roughly 2 fps analysis

        frame_idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            timestamp = frame_idx / fps
            if frame_idx % sample_step != 0:
                frame_idx += 1
                continue

            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
            cv2.normalize(hist, hist)
            if prev_hist is not None:
                corr = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
                diff = 1.0 - corr
                if diff > self.scene_threshold:
                    scenes.append({"start": scene_start, "end": timestamp})
                    scene_start = timestamp
            prev_hist = hist

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            detections: list[tuple[int, int, int, int]] = []
            if face_detector is not None:
                detection_result = face_detector.process(rgb_frame)
                if detection_result and detection_result.detections:
                    h, w = frame.shape[:2]
                    for det in detection_result.detections:
                        b = det.location_data.relative_bounding_box
                        x = max(int(b.xmin * w), 0)
                        y = max(int(b.ymin * h), 0)
                        bw = min(int(b.width * w), w - x)
                        bh = min(int(b.height * h), h - y)
                        detections.append((x, y, bw, bh))
            else:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                for x, y, bw, bh in haar_detector.detectMultiScale(gray, 1.2, 5):
                    detections.append((int(x), int(y), int(bw), int(bh)))

            for x, y, bw, bh in detections:
                face = {"time": timestamp, "bbox": [x, y, bw, bh]}
                faces.append(face)

                if DeepFace is not None and bw > 20 and bh > 20:
                    crop = frame[y : y + bh, x : x + bw]
                    try:
                        result = DeepFace.analyze(
                            crop,
                            actions=["emotion"],
                            enforce_detection=False,
                            detector_backend="skip",
                        )
                        emotion_data = result[0] if isinstance(result, list) else result
                        emotion_type = emotion_data["dominant_emotion"]
                        score = float(emotion_data["emotion"][emotion_type]) / 100.0
                    except Exception:
                        emotion_type = "unknown"
                        score = 0.0
                else:
                    emotion_type = "unknown"
                    score = 0.0

                emotion = {"time": timestamp, "type": emotion_type, "score": score}
                emotions.append(emotion)
                if score > self.peak_threshold:
                    peaks.append(emotion)

            frame_idx += 1

        cap.release()
        if face_detector is not None:
            face_detector.close()
        video_duration = total_frames / fps if fps > 0 else 0.0
        if video_duration > scene_start:
            scenes.append({"start": scene_start, "end": video_duration})

        context["scenes"] = scenes
        context["faces"] = faces
        context["emotions"] = emotions
        context["peaks"] = peaks
        context["analysis"] = {
            "fps": fps,
            "frames": total_frames,
            "sample_step": sample_step,
        }
        return video_path

