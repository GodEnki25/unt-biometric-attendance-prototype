
import random
from math import hypot
from time import monotonic

import cv2
import mediapipe as mp

# ==========================================
# CONFIGURATION
# ==========================================

CHALLENGES = (
    "blink",
    "open_mouth",
    "turn_head",
    "smile",
)

NUMBER_OF_CHALLENGES = 2

# Maximum time allowed for each challenge.
# Must remain below the verification layer's
# existing 7-second challenge timeout.
CHALLENGE_SECONDS = 6.0

# Resize large images before MediaPipe inference.
# This reduces the amount of image data processed.
MAX_FRAME_DIMENSION = 480

MIN_DISTANCE = 1e-6

# Eye landmarks
LEFT_EYE = (33, 160, 158, 133, 153, 144)
RIGHT_EYE = (362, 385, 387, 263, 373, 380)

# Mouth landmarks
MOUTH_LEFT = 61
MOUTH_RIGHT = 291
UPPER_LIP = 13
LOWER_LIP = 14

# Head movement landmarks
FACE_LEFT = 234
FACE_RIGHT = 454
NOSE_TIP = 1

# ==========================================
# HELPER FUNCTIONS
# ==========================================

def _distance(points, a, b):
    ax, ay = points[a]
    bx, by = points[b]

    return hypot(
        ax - bx,
        ay - by
    )

def _eye_ratio(points, indices):
    p1, p2, p3, p4, p5, p6 = indices

    width = _distance(
        points,
        p1,
        p4
    )

    if width < MIN_DISTANCE:
        return None

    vertical = (
        _distance(points, p2, p6)
        + _distance(points, p3, p5)
    )

    return vertical / (2.0 * width)

def _resize_frame(frame):
    height, width = frame.shape[:2]

    largest_dimension = max(
        height,
        width
    )

    if largest_dimension <= MAX_FRAME_DIMENSION:
        return frame

    scale = (
        MAX_FRAME_DIMENSION
        / largest_dimension
    )

    new_width = max(
        1,
        int(width * scale)
    )

    new_height = max(
        1,
        int(height * scale)
    )

    return cv2.resize(
        frame,
        (new_width, new_height),
        interpolation=cv2.INTER_AREA
    )

# ==========================================
# LIVENESS SESSION
# ==========================================

class LivenessSession:

    def __init__(self):

        if (
            not hasattr(mp, "solutions")
            or not hasattr(
                mp.solutions,
                "face_mesh"
            )
        ):
            raise RuntimeError(
                "Compatible MediaPipe Face Mesh "
                "installation required."
            )

        # One FaceMesh instance per liveness session.
        self.mesh = mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        # Randomly select two different challenges.
        self.actions = random.SystemRandom().sample(
            CHALLENGES,
            NUMBER_OF_CHALLENGES
        )

        self.index = 0

        self.step_started = monotonic()

        self.baseline = None
        self.closed_seen = False

        self.finished = False

        print(
            "[LIVENESS] Challenges initialized: "
            + ", ".join(self.actions),
            flush=True
        )

    # ======================================
    # CLEANUP
    # ======================================

    def close(self):

        if self.mesh is not None:
            self.mesh.close()
            self.mesh = None

    # ======================================
    # CURRENT CHALLENGE
    # ======================================

    def _current_action(self):
        return self.actions[self.index]

    # ======================================
    # REQUIRED LANDMARKS
    # ======================================

    def _required_landmarks(self, action):

        if action == "blink":
            return set(
                LEFT_EYE + RIGHT_EYE
            )

        if action == "open_mouth":
            return {
                MOUTH_LEFT,
                MOUTH_RIGHT,
                UPPER_LIP,
                LOWER_LIP
            }

        if action == "turn_head":
            return {
                FACE_LEFT,
                FACE_RIGHT,
                NOSE_TIP
            }

        if action == "smile":
            return {
                FACE_LEFT,
                FACE_RIGHT,
                MOUTH_LEFT,
                MOUTH_RIGHT
            }

        return set()

    # ======================================
    # MEASURE FACIAL ACTION
    # ======================================

    def _measure(self, frame):

        if (
            self.mesh is None
            or frame is None
            or frame.size == 0
        ):
            return None

        # Reduce camera image resolution before
        # running MediaPipe inference.
        frame = _resize_frame(frame)

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        rgb.flags.writeable = False

        result = self.mesh.process(rgb)

        if (
            not result.multi_face_landmarks
            or len(result.multi_face_landmarks) != 1
        ):
            return None

        landmarks = (
            result.multi_face_landmarks[0].landmark
        )

        height, width = frame.shape[:2]

        action = self._current_action()

        required = self._required_landmarks(
            action
        )

        # Only convert the coordinates needed
        # by the currently selected challenge.
        points = {
            index: (
                landmarks[index].x * width,
                landmarks[index].y * height
            )
            for index in required
        }

        # ==================================
        # BLINK
        # ==================================

        if action == "blink":

            left_eye = _eye_ratio(
                points,
                LEFT_EYE
            )

            right_eye = _eye_ratio(
                points,
                RIGHT_EYE
            )

            if (
                left_eye is None
                or right_eye is None
            ):
                return None

            return {
                "eyes": (
                    left_eye + right_eye
                ) / 2.0
            }

        # ==================================
        # OPEN MOUTH
        # ==================================

        if action == "open_mouth":

            mouth_width = _distance(
                points,
                MOUTH_LEFT,
                MOUTH_RIGHT
            )

            if mouth_width < MIN_DISTANCE:
                return None

            mouth_open = _distance(
                points,
                UPPER_LIP,
                LOWER_LIP
            )

            return {
                "mouth_open": (
                    mouth_open / mouth_width
                )
            }

        # ==================================
        # TURN HEAD
        # ==================================

        if action == "turn_head":

            face_width = _distance(
                points,
                FACE_LEFT,
                FACE_RIGHT
            )

            if face_width < MIN_DISTANCE:
                return None

            left_to_nose = _distance(
                points,
                FACE_LEFT,
                NOSE_TIP
            )

            nose_to_right = _distance(
                points,
                NOSE_TIP,
                FACE_RIGHT
            )

            yaw = (
                left_to_nose - nose_to_right
            ) / face_width

            return {
                "yaw": yaw
            }

        # ==================================
        # SMILE
        # ==================================

        if action == "smile":

            face_width = _distance(
                points,
                FACE_LEFT,
                FACE_RIGHT
            )

            if face_width < MIN_DISTANCE:
                return None

            mouth_width = _distance(
                points,
                MOUTH_LEFT,
                MOUTH_RIGHT
            )

            return {
                "smile": (
                    mouth_width / face_width
                )
            }

        return None

    # ======================================
    # PENDING RESPONSE
    # ======================================

    def _pending_result(self):

        remaining = max(
            0.0,
            CHALLENGE_SECONDS - (
                monotonic() - self.step_started
            )
        )

        return {
            "status": "liveness_pending",
            "action": self._current_action(),
            "step": self.index + 1,
            "total_steps": len(self.actions),
            "seconds_remaining": remaining
        }

    # ======================================
    # MOVE TO NEXT CHALLENGE
    # ======================================

    def _complete_challenge(self):

        completed_action = self._current_action()

        print(
            f"[LIVENESS] Completed: "
            f"{completed_action}",
            flush=True
        )

        self.index += 1

        if self.index >= len(self.actions):

            self.finished = True
            self.close()

            print(
                "[LIVENESS] All challenges passed.",
                flush=True
            )

            return {
                "status": "liveness_passed",
                "steps_completed": len(
                    self.actions
                )
            }

        # Reset action-specific measurements.
        self.baseline = None
        self.closed_seen = False
        self.step_started = monotonic()

        return self._pending_result()

    # ======================================
    # PROCESS FRAME
    # ======================================

    def process(self, frame):

        if self.finished:
            return {
                "status": "liveness_failed",
                "reason": "session_finished"
            }

        elapsed = (
            monotonic() - self.step_started
        )

        if elapsed >= CHALLENGE_SECONDS:

            self.finished = True
            self.close()

            return {
                "status": "liveness_failed",
                "reason": "challenge_timeout"
            }

        response = self._pending_result()

        # Analyze the frame only once.
        metrics = self._measure(frame)

        if metrics is None:
            return response

        action = self._current_action()

        # ==================================
        # BASELINE CALIBRATION
        # ==================================

        if self.baseline is None:

            # For a blink, establish a baseline
            # while the eyes appear open.
            if (
                action == "blink"
                and metrics["eyes"] < 0.20
            ):
                return response

            self.baseline = metrics

            return response

        baseline = self.baseline

        completed = False

        # ==================================
        # BLINK DETECTION
        # ==================================

        if action == "blink":

            current_eyes = metrics["eyes"]
            baseline_eyes = baseline["eyes"]

            closed_threshold = min(
                0.18,
                baseline_eyes * 0.72
            )

            if current_eyes < closed_threshold:
                self.closed_seen = True

            elif (
                self.closed_seen
                and current_eyes
                > baseline_eyes * 0.85
            ):
                completed = True

        # ==================================
        # MOUTH OPEN DETECTION
        # ==================================

        elif action == "open_mouth":

            completed = (
                metrics["mouth_open"]
                > max(
                    0.28,
                    baseline["mouth_open"] + 0.16
                )
            )

        # ==================================
        # HEAD TURN DETECTION
        # ==================================

        elif action == "turn_head":

            yaw_difference = abs(
                metrics["yaw"]
                - baseline["yaw"]
            )

            completed = (
                yaw_difference > 0.16
            )

        # ==================================
        # SMILE DETECTION
        # ==================================

        elif action == "smile":

            completed = (
                metrics["smile"]
                > baseline["smile"] * 1.12
            )

        # ==================================
        # RESULT
        # ==================================

        if not completed:
            return response

        return self._complete_challenge()