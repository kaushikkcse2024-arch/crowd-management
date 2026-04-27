"""
YOLOv8 Person Detector.
Loads the model once and exposes detect_frame().
"""
import numpy as np

try:
    from ultralytics import YOLO
    _YOLO_AVAILABLE = True
except ImportError:
    _YOLO_AVAILABLE = False
    print("[detector] ultralytics not installed — running in mock mode.")


MODEL_PATH = "yolov8n.pt"   # auto-downloaded on first run
_model = None


def _load_model():
    global _model
    if _model is None:
        if _YOLO_AVAILABLE:
            print(f"[detector] Loading YOLO model: {MODEL_PATH}")
            _model = YOLO(MODEL_PATH)
            print("[detector] Model loaded.")
        else:
            _model = "MOCK"
    return _model


def detect_frame(frame: np.ndarray, conf_threshold: float = 0.4) -> int:
    """
    Run YOLO inference on a single BGR frame.
    Returns the number of detected persons.
    """
    model = _load_model()

    if model == "MOCK":
        # Mock mode: return random count for testing without GPU
        import random
        return random.randint(0, 15)

    results = model.predict(
        source=frame,
        classes=[0],           # class 0 = person in COCO
        conf=conf_threshold,
        verbose=False,
    )

    count = 0
    for result in results:
        count += len(result.boxes)
    return count


def detect_frame_with_annotated(frame: np.ndarray, conf_threshold: float = 0.4):
    """
    Like detect_frame but also returns an annotated frame (for display).
    Returns (count, annotated_frame)
    """
    model = _load_model()

    if model == "MOCK":
        import random
        return random.randint(0, 15), frame

    results = model.predict(
        source=frame,
        classes=[0],
        conf=conf_threshold,
        verbose=False,
    )
    count = sum(len(r.boxes) for r in results)
    annotated = results[0].plot() if results else frame
    return count, annotated
