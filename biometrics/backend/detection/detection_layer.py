
import os
import threading
from time import perf_counter

import cv2
import numpy as np
from insightface.app import FaceAnalysis

# ==========================================
# CONFIGURATION
# ==========================================

# Start with 512x512 for better CPU performance.
# Set GEOFACE_DETECTION_SIZE=640 to restore
# the original detection resolution.
DETECTION_SIZE_VALUE = int(
    os.getenv("GEOFACE_DETECTION_SIZE", "512")
)

if DETECTION_SIZE_VALUE not in (320, 512, 640):
    raise ValueError(
        "GEOFACE_DETECTION_SIZE must be 320, 512, or 640."
    )

DETECTION_SIZE = (
    DETECTION_SIZE_VALUE,
    DETECTION_SIZE_VALUE,
)

DETECTION_THRESHOLD = 0.40
MIN_FACE_SIZE = 60
EMBEDDING_DIM = 512

# Run lighting enhancement only when the image
# appears dark and no face was detected.
LOW_LIGHT_THRESHOLD = 85.0

# Optional performance diagnostics.
ENABLE_TIMING = (
    os.getenv("GEOFACE_DETECTION_TIMING", "0") == "1"
)

# ==========================================
# INITIALIZE MODELS ONCE
# ==========================================

face_app = FaceAnalysis(
    providers=["CPUExecutionProvider"],
    allowed_modules=[
        "detection",
        "recognition",
    ],
)

face_app.prepare(
    ctx_id=-1,
    det_thresh=DETECTION_THRESHOLD,
    det_size=DETECTION_SIZE,
)

# Protect the shared model instance from
# concurrent access across backend threads.
face_app_lock = threading.Lock()

# Reuse CLAHE instead of creating it per frame.
clahe = cv2.createCLAHE(
    clipLimit=2.0,
    tileGridSize=(8, 8),
)

# ==========================================
# FRAME VALIDATION
# ==========================================

def valid_frame(frame):
    if frame is None:
        return False

    if not isinstance(frame, np.ndarray):
        return False

    if frame.ndim != 3:
        return False

    if frame.shape[2] != 3:
        return False

    if frame.dtype != np.uint8:
        return False

    if frame.size == 0:
        return False

    height, width = frame.shape[:2]

    if height < 160 or width < 160:
        return False

    return True

# ==========================================
# LIGHTING ENHANCEMENT
# ==========================================

def enhance_lighting(frame):
    lab = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2LAB,
    )

    l, a, b = cv2.split(lab)

    enhanced_l = clahe.apply(l)

    enhanced = cv2.merge(
        (enhanced_l, a, b)
    )

    return cv2.cvtColor(
        enhanced,
        cv2.COLOR_LAB2BGR,
    )

def is_low_light(frame):
    # OpenCV calculates the mean channel
    # values without a grayscale conversion.
    mean_bgr = cv2.mean(frame)

    # Approximate perceived brightness.
    brightness = (
        0.114 * mean_bgr[0]
        + 0.587 * mean_bgr[1]
        + 0.299 * mean_bgr[2]
    )

    return brightness < LOW_LIGHT_THRESHOLD

# ==========================================
# FACE VALIDATION
# ==========================================

def valid_face(face, frame_shape):
    height, width = frame_shape[:2]

    bbox = getattr(
        face,
        "bbox",
        None,
    )

    if bbox is None:
        return False

    bbox = np.asarray(
        bbox,
        dtype=np.float32,
    )

    if bbox.shape != (4,):
        return False

    if not np.isfinite(bbox).all():
        return False

    x1, y1, x2, y2 = bbox

    face_width = max(
        0.0,
        min(float(x2), width)
        - max(float(x1), 0.0),
    )

    face_height = max(
        0.0,
        min(float(y2), height)
        - max(float(y1), 0.0),
    )

    if (
        face_width < MIN_FACE_SIZE
        or face_height < MIN_FACE_SIZE
    ):
        return False

    embedding = getattr(
        face,
        "normed_embedding",
        None,
    )

    if embedding is None:
        return False

    embedding = np.asarray(
        embedding,
        dtype=np.float32,
    )

    if embedding.shape != (EMBEDDING_DIM,):
        return False

    if not np.isfinite(embedding).all():
        return False

    norm = float(
        np.linalg.norm(embedding)
    )

    if norm <= 1e-8:
        return False

    return True

# ==========================================
# MODEL INFERENCE
# ==========================================

def run_face_detection(frame):
    # The shared InsightFace model may be
    # called by different FastAPI requests.
    #
    # Serializing access avoids simultaneous
    # use of the same model instance.
    with face_app_lock:
        return face_app.get(frame)

# ==========================================
# MAIN FACE DETECTION
# ==========================================

def detect_faces(frame):
    if not valid_frame(frame):
        return []

    start_time = perf_counter()

    # First attempt: original camera frame.
    faces = run_face_detection(frame)

    # If the detector found faces, do not
    # repeat inference on an enhanced image.
    #
    # Returning all valid detections preserves
    # the caller's single-face requirement.
    if faces:
        valid_faces = [
            face
            for face in faces
            if valid_face(face, frame.shape)
        ]

        if ENABLE_TIMING:
            elapsed_ms = (
                perf_counter() - start_time
            ) * 1000.0

            print(
                f"[DETECTION] "
                f"{elapsed_ms:.1f} ms | "
                f"faces={len(valid_faces)} | "
                f"enhanced=False",
                flush=True,
            )

        return valid_faces

    # No face was detected.
    #
    # Skip expensive enhancement when
    # lighting is already sufficient.
    if not is_low_light(frame):
        if ENABLE_TIMING:
            elapsed_ms = (
                perf_counter() - start_time
            ) * 1000.0

            print(
                f"[DETECTION] "
                f"{elapsed_ms:.1f} ms | "
                f"faces=0 | "
                f"enhanced=False",
                flush=True,
            )

        return []

    # Second attempt: lighting-enhanced
    # image, only for low-light frames.
    enhanced = enhance_lighting(frame)

    enhanced_faces = run_face_detection(
        enhanced
    )

    valid_faces = [
        face
        for face in enhanced_faces
        if valid_face(face, enhanced.shape)
    ]

    if ENABLE_TIMING:
        elapsed_ms = (
            perf_counter() - start_time
        ) * 1000.0

        print(
            f"[DETECTION] "
            f"{elapsed_ms:.1f} ms | "
            f"faces={len(valid_faces)} | "
            f"enhanced=True",
            flush=True,
        )

    return valid_faces