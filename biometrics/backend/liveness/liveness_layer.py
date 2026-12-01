
import random
from math import hypot
from time import monotonic

import cv2
import mediapipe as mp

# Mask-compatible challenges.
# Both are required, but their order is randomized.
CHALLENGES = ("blink", "turn_head")

# Must remain below the 7-second challenge timeout
# currently enforced by verification_layer.py.
CHALLENGE_SECONDS = 6.0
NUMBER_OF_CHALLENGES = 2

MIN_DISTANCE = 1e-6

LEFT_EYE = (33, 160, 158, 133, 153, 144)
RIGHT_EYE = (362, 385, 387, 263, 373, 380)

FACE_LEFT = 234
FACE_RIGHT = 454

# Upper nasal bridge: generally more visible
# with a lower-face covering than the nose tip.
NOSE_BRIDGE = 168

def _distance(points, a, b):
    ax, ay = points[a]
    bx, by = points[b]

    return hypot(ax - bx, ay - by)

def _eye_ratio(points, indices):
    p1, p2, p3, p4, p5, p6 = indices

    width = _distance(points, p1, p4)

    if width < MIN_DISTANCE:
        return None

    vertical = (
        _distance(points, p2, p6)
        + _distance(points, p3, p5)
    )

    return vertical / (2.0 * width)

class LivenessSession:

    def __init__(self):
        if (
            not hasattr(mp, "solutions")
            or not hasattr(mp.solutions, "face_mesh")
        ):
            raise RuntimeError(
                "Compatible MediaPipe Face Mesh "
                "installation required."
            )

        # Initialize Face Mesh once per liveness session.
        self.mesh = mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        self.actions = random.SystemRandom().sample(
            CHALLENGES,
            NUMBER_OF_CHALLENGES,
        )

        self.index = 0
        self.step_started = monotonic()

        self.baseline = None
        self.closed_seen = False
        self.finished = False

    def close(self):
        if self.mesh is not None:
            self.mesh.close()
            self.mesh = None

    def _measure(self, frame):
        if (
            self.mesh is None
            or frame is None
            or frame.size == 0
        ):
            return None

        # Convert camera frame to RGB for MediaPipe.
        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB,
        )

        rgb.flags.writeable = False

        result = self.mesh.process(rgb)

        if (
            not result.multi_face_landmarks
            or len(result.multi_face_landmarks) != 1
        ):
            return None

        height, width = frame.shape[:2]
        landmarks = result.multi_face_landmarks[0].landmark

        action = self.actions[self.index]

        if action == "blink":
            needed = set(LEFT_EYE + RIGHT_EYE)

        elif action == "turn_head":
            needed = {
                FACE_LEFT,
                FACE_RIGHT,
                NOSE_BRIDGE,
            }

        else:
            return None

        # Calculate pixel coordinates only for the
        # landmarks required by the current challenge.
        points = {
            i: (
                landmarks[i].x * width,
                landmarks[i].y * height,
            )
            for i in needed
        }

        if action == "blink":
            left_eye = _eye_ratio(
                points,
                LEFT_EYE,
            )

            right_eye = _eye_ratio(
                points,
                RIGHT_EYE,
            )

            if (
                left_eye is None
                or right_eye is None
            ):
                return None

            return {
                "eyes": (
                    left_eye + right_eye
                ) / 2.0,
            }

        face_width = _distance(
            points,
            FACE_LEFT,
            FACE_RIGHT,
        )

        if face_width < MIN_DISTANCE:
            return None

        left_to_bridge = _distance(
            points,
            FACE_LEFT,
            NOSE_BRIDGE,
        )

        bridge_to_right = _distance(
            points,
            NOSE_BRIDGE,
            FACE_RIGHT,
        )

        yaw = (
            left_to_bridge - bridge_to_right
        ) / face_width

        return {
            "yaw": yaw,
        }

    def _pending_result(self, remaining=None):
        if remaining is None:
            remaining = max(
                0.0,
                CHALLENGE_SECONDS
                - (monotonic() - self.step_started),
            )

        return {
            "status": "liveness_pending",
            "action": self.actions[self.index],
            "step": self.index + 1,
            "total_steps": len(self.actions),
            "seconds_remaining": remaining,
        }

    def process(self, frame):
        if self.finished:
            return {
                "status": "liveness_failed",
                "reason": "session_finished",
            }

        now = monotonic()

        remaining = (
            CHALLENGE_SECONDS
            - (now - self.step_started)
        )

        if remaining <= 0:
            self.finished = True
            self.close()

            return {
                "status": "liveness_failed",
                "reason": "challenge_timeout",
            }

        result = self._pending_result(remaining)

        metrics = self._measure(frame)

        if metrics is None:
            return result

        action = self.actions[self.index]

        if self.baseline is None:
            # Start the blink challenge with
            # visibly open eyes.
            if (
                action == "blink"
                and metrics["eyes"] < 0.20
            ):
                return result

            self.baseline = metrics
            return result

        baseline = self.baseline
        completed = False

        if action == "blink":
            current_eyes = metrics["eyes"]
            baseline_eyes = baseline["eyes"]

            closed_threshold = min(
                0.18,
                baseline_eyes * 0.72,
            )

            if current_eyes < closed_threshold:
                self.closed_seen = True

            elif (
                self.closed_seen
                and current_eyes
                > baseline_eyes * 0.85
            ):
                completed = True

        elif action == "turn_head":
            yaw_change = abs(
                metrics["yaw"] - baseline["yaw"]
            )

            completed = yaw_change > 0.16

        if not completed:
            return result

        self.index += 1

        if self.index >= len(self.actions):
            self.finished = True
            self.close()

            return {
                "status": "liveness_passed",
                "steps_completed": len(self.actions),
            }

        # Reset state for the next challenge.
        self.baseline = None
        self.closed_seen = False
        self.step_started = monotonic()

        return self._pending_result(
            CHALLENGE_SECONDS
        )