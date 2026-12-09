from time import monotonic

import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, UploadFile

from backend.database.biometric_db import (
    get_biometric_templates
)
from backend.database.db import get_db_connection
from backend.services.biometric_security import DuplicateBiometric, active_key, gate
from backend.services.token_service import get_current_user
from biometrics.backend.enrollment.enrollment_layer import EnrollmentManager
from biometrics.backend.verification.verification_layer import Verifier


router = APIRouter()

enrollment_manager = EnrollmentManager(required_captures=7)

verification_sessions = {}
verified_users = set()
verified_at = {}

MAX_IMAGE_BYTES = 3 * 1024 * 1024
MAX_SESSION_SECONDS = 120
VERIFICATION_VALID_SECONDS = 30

MIN_BRIGHTNESS = 40
MAX_BRIGHTNESS = 215
MIN_SHARPNESS = 30.0

_enrollment_lock = gate
_enrollment_started = {}

_verification_lock = gate


async def get_frame(file: UploadFile):
    try:
        image_bytes = await file.read(MAX_IMAGE_BYTES + 1)

        if (
            not image_bytes
            or len(image_bytes) > MAX_IMAGE_BYTES
        ):
            return None

        return cv2.imdecode(
            np.frombuffer(image_bytes, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )

    finally:
        await file.close()


def frame_quality_ok(frame):
    if frame is None or frame.size == 0:
        return False

    height, width = frame.shape[:2]

    if height < 240 or width < 240:
        return False

    center = frame[
        height // 5:height * 4 // 5,
        width // 5:width * 4 // 5
    ]

    if center.size == 0:
        return False

    gray = cv2.cvtColor(
        center,
        cv2.COLOR_BGR2GRAY
    )

    gray = cv2.resize(
        gray,
        (320, 320),
        interpolation=cv2.INTER_AREA
    )

    brightness = float(np.mean(gray))

    if not MIN_BRIGHTNESS <= brightness <= MAX_BRIGHTNESS:
        return False

    sharpness = float(
        cv2.Laplacian(
            gray,
            cv2.CV_64F
        ).var()
    )

    return sharpness >= MIN_SHARPNESS


def clear_enrollment(user_id):
    enrollment_manager.sessions.pop(user_id, None)
    _enrollment_started.pop(user_id, None)


def clear_verification(user_id):
    verifier = verification_sessions.pop(
        user_id,
        None
    )

    if verifier is not None:
        verifier.close()


def revoke_verification(user_id):
    with _verification_lock:
        verified_users.discard(user_id)
        verified_at.pop(user_id, None)


def consume_verification(user_id):
    with _verification_lock:
        completed_at = verified_at.get(user_id)

        valid = (
            user_id in verified_users
            and completed_at is not None
            and monotonic() - completed_at <= VERIFICATION_VALID_SECONDS
        )

        revoke_verification(user_id)

        return valid


@router.get("/biometric-test")
def biometric_test():
    return {
        "status": "working",
        "version": "DUAL_BIOMETRIC_LIVENESS_V2",
        "liveness_required": True,
        "verification_valid_seconds": VERIFICATION_VALID_SECONDS
    }


def is_already_enrolled(user_id):
    conn = get_db_connection()

    try:
        row = conn.execute(
            """
            SELECT 1
            FROM face_profiles
            WHERE user_id = ?
              AND embedding_path IS NOT NULL
            LIMIT 1
            """,
            (user_id,)
        ).fetchone()

        return row is not None

    finally:
        conn.close()


@router.post("/enroll/start")
def start_frame_enrollment(
    current_user=Depends(get_current_user)
):
    user_id = current_user["user_id"]

    with _enrollment_lock:
        active_key()
        if is_already_enrolled(user_id):
            clear_enrollment(user_id)

            return {
                "status": "already_enrolled",
                "message": (
                    "Face already enrolled. "
                    "You cannot enroll again."
                )
            }

        clear_enrollment(user_id)

        enrollment_manager.sessions[user_id] = []
        _enrollment_started[user_id] = monotonic()

    with _verification_lock:
        clear_verification(user_id)
        revoke_verification(user_id)

    return {
        "status": "ready",
        "captures": 0,
        "required": enrollment_manager.required_captures
    }


@router.post("/enroll/frame")
def enroll_frame(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user)
):
    user_id = current_user["user_id"]
    required = enrollment_manager.required_captures

    try:
        data = file.file.read(MAX_IMAGE_BYTES + 1)

        if not data or len(data) > MAX_IMAGE_BYTES:
            return {
                "status": "invalid_frame",
                "message": "Frame is empty or exceeds 3 MB."
            }

        frame = cv2.imdecode(
            np.frombuffer(data, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )

        if frame is None:
            return {
                "status": "invalid_frame",
                "message": "Cannot decode image."
            }

        with _enrollment_lock:
            active_key()
            if is_already_enrolled(user_id):
                clear_enrollment(user_id)

                return {
                    "status": "already_enrolled",
                    "message": (
                        "Face already enrolled. "
                        "You cannot enroll again."
                    )
                }

            started = _enrollment_started.get(user_id)

            if started is None:
                return {
                    "status": "session_not_started",
                    "message": (
                        "Start enrollment before sending frames."
                    )
                }

            if monotonic() - started > MAX_SESSION_SECONDS:
                clear_enrollment(user_id)

                return {
                    "status": "session_expired",
                    "message": (
                        "Enrollment expired. Please restart the scan."
                    )
                }

            if not frame_quality_ok(frame):
                return {
                    "status": "low_quality",
                    "captures": len(
                        enrollment_manager.sessions.get(
                            user_id, []
                        )
                    ),
                    "required": required,
                    "message": (
                        "Improve lighting or hold the camera steady."
                    )
                }

            try:
                result = enrollment_manager.process(
                    user_id,
                    frame
                )

            except Exception:
                clear_enrollment(user_id)
                raise

            if result.get("status") == "enrolled":
                clear_enrollment(user_id)

                with _verification_lock:
                    clear_verification(user_id)
                    revoke_verification(user_id)

            return result

    except DuplicateBiometric:
        return {
            "status": "enrollment_error",
            "message": "A biometric enrollment already exists."
        }

    except Exception:
        print(
            "[ENROLL] Frame processing failed for user:",
            user_id,
            flush=True
        )

        return {
            "status": "enrollment_error",
            "message": "Unable to process enrollment frame."
        }

    finally:
        file.file.close()


@router.post("/enroll/cancel")
def cancel_frame_enrollment(
    current_user=Depends(get_current_user)
):
    user_id = current_user["user_id"]

    with _enrollment_lock:
        clear_enrollment(user_id)

    return {
        "status": "cancelled"
    }


@router.post("/verify")
async def verify_face(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user)
):
    user_id = current_user["user_id"]

    frame = await get_frame(file)

    if frame is None:
        return {
            "status": "invalid_frame"
        }

    with _verification_lock:
        active_key()
        if user_id not in verification_sessions:

            revoke_verification(user_id)

            templates = get_biometric_templates(user_id)
            stored_embedding = templates["face"]

            if stored_embedding is None:
                print(
                    f"[VERIFY] User={user_id} face not enrolled",
                    flush=True
                )

                return {
                    "status": "face_not_enrolled"
                }

            stored_periocular = templates["periocular"]

            try:
                verification_sessions[user_id] = Verifier(
                    stored_embedding=stored_embedding,
                    stored_periocular_embedding=stored_periocular
                )

            except Exception:
                print(
                    f"[VERIFY] User={user_id} "
                    "failed to initialize verifier",
                    flush=True
                )
                raise

            print(
                f"[VERIFY] User={user_id} session started | "
                f"Periocular stored: "
                f"{stored_periocular is not None}",
                flush=True
            )

        verifier = verification_sessions[user_id]

        try:
            result = verifier.process(frame)

        except Exception:
            clear_verification(user_id)
            revoke_verification(user_id)
            raise

        status = result.get("status", "unknown")

        if status == "verified":

            if result.get("liveness") != "passed":
                clear_verification(user_id)
                revoke_verification(user_id)

                print(
                    f"[VERIFY] User={user_id} rejected: "
                    "liveness not confirmed",
                    flush=True
                )

                return {
                    "status": "liveness_failed",
                    "reason": "liveness_not_completed"
                }

            clear_verification(user_id)

            verified_users.add(user_id)
            verified_at[user_id] = monotonic()

            print(
                f"[VERIFY] User={user_id} "
                "identity and liveness verified",
                flush=True
            )

        elif status == "liveness_failed":
            clear_verification(user_id)
            revoke_verification(user_id)

            print(
                f"[VERIFY] User={user_id} liveness failed",
                flush=True
            )

        return result


@router.post("/verify/cancel")
def cancel_verification(
    current_user=Depends(get_current_user)
):
    user_id = current_user["user_id"]

    with _verification_lock:
        clear_verification(user_id)
        revoke_verification(user_id)

    print(
        f"[VERIFY] User={user_id} verification cancelled",
        flush=True
    )

    return {
        "status": "cancelled"
    }


def clear_biometric_runtime():
    with gate:
        enrollment_manager.sessions.clear()
        _enrollment_started.clear()
        verified_users.clear()
        verified_at.clear()
        for user_id in list(verification_sessions):
            clear_verification(user_id)