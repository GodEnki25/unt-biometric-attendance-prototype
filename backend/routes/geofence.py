from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from math import radians, sin, cos, sqrt, atan2
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from backend.database.db import get_db_connection
from backend.services.tile38_service import save_geofence, check_geofence, delete_geofence
from backend.services.token_service import get_current_user, require_instructor


# Dallas / Chicago Central Time.
# ZoneInfo automatically handles CST and CDT.
CENTRAL_TZ = ZoneInfo("America/Chicago")


router = APIRouter(
    prefix="/geofence",
    tags=["geofence"],
)


# Active instructor-controlled geofence session.
# This is kept in memory while the backend is running.
# If the backend restarts, restore_active_session()
# can rebuild it from SQLite.
ACTIVE_SESSION = {
    "id": None,
    "center_lat": 0.0,
    "center_lon": 0.0,
    "radius_m": 15,
    "is_open": False,
}

#Student presnece confirmation state.
#
# Raw GPS samples are never stored here or in SQLite.
# This only tracks enough temporary state to confirm
# meaningful INSIDE / OUTSIDE transitions.
PRESENCE_TRACKER = {}

CONFIRMATION_CHECKS = 3

def distance_between_meters(
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
) -> float:
    # Straight-line distance between two GPS points in meters.
    earth_radius_m = 6371000.0

    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)

    a = (
        sin(delta_lat / 2) ** 2
        + cos(lat1_rad)
        * cos(lat2_rad)
        * sin(delta_lon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1-a))

    return earth_radius_m * c

def get_confirmed_presence_state(attendance_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT event_type
            FROM geofence_status_changes
            WHERE attendance_id = ?
            ORDER BY status_change_id DESC
            LIMIT 1
            """,
            (attendance_id,),
        )

        event = cursor.fetchone()

        if not event:
            return "INSIDE"

        if event["event_type"] == "EXIT":
            return "OUTSIDE"

        return "INSIDE"

    finally:
        conn.close()

def expire_session_if_needed():
    """
    Automatically close the active attendance session when its 
    scheduled end time has passed.
    
    Returns True when a session was expired by this 
    Returns False when there is no active sesion or 
    has not yet reached its scheduled end.
    """

    if(
        not ACTIVE_SESSION["is_open"]
        or ACTIVE_SESSION["id"] is None
    ):
        return False

    session_id = int(ACTIVE_SESSION["id"])

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT
                session_id,
                scheduled_end_at,
                end_time
            FROM attendance_sessions
            WHERE session_id = ?
            LIMIT 1
            """,
            (session_id,),
        )

        session = cursor.fetchone()

        if not session:
            return False

        #Already closed in SQLite.
        if session["end_time"]:
            ACTIVE_SESSION["is_open"] = False
            return False

        scheduled_end_at = session["scheduled_end_at"]

        #Legacy sessions may not have a scheduled end.
        if not scheduled_end_at:
            return False

        scheduled_end = datetime.strptime(
            scheduled_end_at,
            "%Y-%m-%d %H:%M:%S",
        )

        now = datetime.now(
            CENTRAL_TZ
        ).replace(tzinfo=None)

        if now < scheduled_end:
            return False

        #Use the ACTUAL scheduled end time rather than "now".
        #If the next request arrives 20 minutes later, we still
        # want the session recorded as ending when it was supposed to.
        cursor.execute(
            """
            UPDATE attendance_sessions
            SET end_time = ?
            WHERE session_id = ?
                AND end_time IS NULL
            """,
            (
                scheduled_end.strftime(
                    "%H:%M:%S"
                ),
                session_id,
            ),
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    # Clear temporary student presence state.
    tracker_keys_to_remove = [
        key for key in PRESENCE_TRACKER.keys()
        if key[0] == session_id
    ]

    for key in tracker_keys_to_remove:
        del PRESENCE_TRACKER[key]

    # Remove the expired geofence from Tile38
    delete_geofence(
        session_id=str(session_id)
    )

    #Clear the in-memory active session.
    ACTIVE_SESSION["id"] = None
    ACTIVE_SESSION["center_lat"] = 0.0
    ACTIVE_SESSION["center_lon"] = 0.0
    ACTIVE_SESSION["radius_m"] = 15
    ACTIVE_SESSION["is_open"] = False

    return True

# =========================
# RESTORE ACTIVE SESSION
# =========================

def restore_active_session():
    """
    Restore an unfinished attendance session from SQLite
    after the backend restarts.

    A session is restored only when:
    - it belongs to today's Central date,
    - it has complete geofence information,
    - it has not already ended,
    - and its scheduled end time has not passed.

    If the scheduled end has already passed while the backend
    was offline, the session is closed at its scheduled end
    instead of being restored.
    """

    now = datetime.now(
        CENTRAL_TZ
    ).replace(tzinfo=None)

    today = now.strftime(
        "%Y-%m-%d"
    )

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT
                session_id,
                session_date,
                start_time,
                end_time,
                scheduled_end_at,
                geofence_lat,
                geofence_lng,
                geofence_radius

            FROM attendance_sessions

            WHERE end_time IS NULL
              AND session_date = ?
              AND geofence_lat IS NOT NULL
              AND geofence_lng IS NOT NULL
              AND geofence_radius IS NOT NULL

            ORDER BY session_id DESC

            LIMIT 1
            """,
            (today,),
        )

        session = cursor.fetchone()

        # No unfinished valid session exists.
        if not session:
            ACTIVE_SESSION["id"] = None
            ACTIVE_SESSION["center_lat"] = 0.0
            ACTIVE_SESSION["center_lon"] = 0.0
            ACTIVE_SESSION["radius_m"] = 15
            ACTIVE_SESSION["is_open"] = False

            return False

        session_id = int(
            session["session_id"]
        )

        scheduled_end_at = (
            session["scheduled_end_at"]
        )

        # -----------------------------------------------------
        # SESSION EXPIRED WHILE BACKEND WAS OFFLINE
        # -----------------------------------------------------

        if scheduled_end_at:
            scheduled_end = datetime.strptime(
                scheduled_end_at,
                "%Y-%m-%d %H:%M:%S",
            )

            if now >= scheduled_end:
                cursor.execute(
                    """
                    UPDATE attendance_sessions

                    SET end_time = ?

                    WHERE session_id = ?
                      AND end_time IS NULL
                    """,
                    (
                        scheduled_end.strftime(
                            "%H:%M:%S"
                        ),
                        session_id,
                    ),
                )

                conn.commit()

                # Remove any stale Tile38 geofence that may
                # still exist from before the backend restart.
                try:
                    delete_geofence(
                        session_id=str(
                            session_id
                        )
                    )
                except Exception:
                    # SQLite is the source of truth for whether
                    # this session is closed. A Tile38 cleanup
                    # failure should not resurrect the session.
                    pass

                ACTIVE_SESSION["id"] = None
                ACTIVE_SESSION["center_lat"] = 0.0
                ACTIVE_SESSION["center_lon"] = 0.0
                ACTIVE_SESSION["radius_m"] = 15
                ACTIVE_SESSION["is_open"] = False

                return False

        # -----------------------------------------------------
        # SESSION IS STILL VALID
        # -----------------------------------------------------

        session_id_str = str(
            session_id
        )

        # Re-create the Tile38 geofence.
        # This also handles a Tile38 restart.
        geofence_saved = save_geofence(
            session_id=session_id_str,
            center_lat=
                session["geofence_lat"],
            center_lon=
                session["geofence_lng"],
        )

        if not geofence_saved:
            ACTIVE_SESSION["id"] = None
            ACTIVE_SESSION["center_lat"] = 0.0
            ACTIVE_SESSION["center_lon"] = 0.0
            ACTIVE_SESSION["radius_m"] = 15
            ACTIVE_SESSION["is_open"] = False

            return False

        # Restore the same session into memory.
        ACTIVE_SESSION["id"] = (
            session_id_str
        )

        ACTIVE_SESSION["center_lat"] = (
            session["geofence_lat"]
        )

        ACTIVE_SESSION["center_lon"] = (
            session["geofence_lng"]
        )

        ACTIVE_SESSION["radius_m"] = (
            session["geofence_radius"]
        )

        ACTIVE_SESSION["is_open"] = True

        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

# =========================
# REQUEST MODELS
# =========================

class StartGeofenceSessionRequest(BaseModel):
    course_id: int
    room: str | None = None

    center_lat: float
    center_lon: float

    # Classroom radius may be customized between
    # approximately 32 ft and 82 ft.
    radius_m: float = Field(ge=10, le=25)

class UpdateGeofenceSessionRequest(BaseModel):
    radius_m: float = Field(ge=10, le=25)


class GeofenceCheckRequest(BaseModel):
    lat: float
    lon: float

    # GPS accuracy reported by the student's device.
    accuracy_m: float = Field(ge=0, le=20000)


# =========================
# GET ACTIVE SESSION
# =========================

@router.get("/session")
def get_active_geofence_session(
    course_id: int | None = None,
    current_user=Depends(get_current_user),
):
    expire_session_if_needed()
    
    if ACTIVE_SESSION["id"] is None:
        return ACTIVE_SESSION

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT
                course_id,
                session_date,
                start_time,
                end_time
            FROM attendance_sessions
            WHERE session_id = ?
            """,
            (int(ACTIVE_SESSION["id"]),),
        )

        session = cursor.fetchone()

        if not session:
            return ACTIVE_SESSION

        expire_session_if_needed()

        if (
            course_id is not None
            and session["course_id"] != course_id
        ):
            return {
                "id": None,
                "center_lat": 0.0,
                "center_lon": 0.0,
                "radius_m": 15,
                "is_open": False,
            }

        return {
            **ACTIVE_SESSION,
            "course_id": session["course_id"],
            "session_date": session["session_date"],
            "start_time": session["start_time"],
            "end_time": session["end_time"],
        }

    finally:
        conn.close()

# =========================
# START SESSION
# =========================

@router.post("/session/start")
def start_geofence_session(
    payload: StartGeofenceSessionRequest,
    current_user=Depends(require_instructor),
):

    expire_session_if_needed()
    
    if ACTIVE_SESSION["is_open"]:
        raise HTTPException(
            status_code=409,
            detail="A session is already active",
        )

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        instructor_id = current_user["user_id"]

        # ---------------------------------------------------------
        # VERIFY THIS INSTRUCTOR IS ASSIGNED TO THIS COURSE
        # ---------------------------------------------------------
        cursor.execute(
            """
            SELECT course_id, default_session_duration_minutes
            FROM courses
            WHERE course_id = ?
              AND instructor_id = ?
              AND is_active = 1
            LIMIT 1
            """,
            (
                payload.course_id,
                instructor_id,
            ),
        )

        course = cursor.fetchone()

        if not course:
            raise HTTPException(
                status_code=403,
                detail="You are not assigned to this course.",
            )

        #----------------------------------------------------------
        # CALCULATE SESSION START AND SCHEDULE END
        #----------------------------------------------------------
        now = datetime.now(CENTRAL_TZ)

        duration_minutes = (
            course["default_session_duration_minutes"]
            or 75
        )

        # Minimum normal session length: 15 minutes.
        # Absolute safety celing: 8 hours.
        duration_minutes = max(
            15,
            min(
                int(duration_minutes),
                480,
            ),
        )

        scheduled_end = (
            now
            + timedelta(
                minutes=duration_minutes
            )
        )

        scheduled_end_at = scheduled_end.strftime(
            "%Y-%m-%d %H:%M:%S"

        )

        # ---------------------------------------------------------
        # CREATE ATTENDANCE SESSION
        # ---------------------------------------------------------
        cursor.execute(
            """
            INSERT INTO attendance_sessions (
                course_id,
                room,
                session_date,
                start_time,
                end_time,
                scheduled_end_at,
                geofence_lat,
                geofence_lng,
                geofence_radius
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.course_id,
                payload.room,
                now.strftime("%Y-%m-%d"),
                now.strftime("%H:%M:%S"),
                None,
                scheduled_end_at,
                payload.center_lat,
                payload.center_lon,
                payload.radius_m,
            ),
        )

        session_id = cursor.lastrowid

        # ---------------------------------------------------------
        # FREEZE THE COURSE ROSTER FOR THIS SESSION
        # ---------------------------------------------------------
        cursor.execute(
            """
            INSERT INTO session_roster (
                session_id,
                student_id
            )
            SELECT
                ?,
                ce.student_id
            FROM course_enrollments ce
            JOIN users u
                ON u.user_id = ce.student_id
            WHERE ce.course_id = ?
              AND u.role = 'student'
              AND u.is_active = 1
            """,
            (
                session_id,
                payload.course_id,
            ),
        )

        # ---------------------------------------------------------
        # CREATE TILE38 GEOFENCE
        # ---------------------------------------------------------
        geofence_saved = save_geofence(
            session_id=str(session_id),
            center_lat=payload.center_lat,
            center_lon=payload.center_lon,
        )

        if not geofence_saved:
            raise RuntimeError(
                "Tile38 did not confirm geofence creation"
            )

        # Only save SQLite changes if everything above succeeded.
        conn.commit()

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Could not start attendance session: {str(e)}",
        )

    finally:
        conn.close()

    # -------------------------------------------------------------
    # MARK SESSION ACTIVE IN MEMORY
    # -------------------------------------------------------------
    ACTIVE_SESSION["id"] = str(session_id)
    ACTIVE_SESSION["center_lat"] = payload.center_lat
    ACTIVE_SESSION["center_lon"] = payload.center_lon
    ACTIVE_SESSION["radius_m"] = payload.radius_m
    ACTIVE_SESSION["is_open"] = True

    return {
        "message": "Geofence session started",
        "session": ACTIVE_SESSION,
        "scheduled_end_at": scheduled_end_at,
        "duration_minutes": duration_minutes,
        "engine": "tile38",
    }


# =========================
# UPDATE ACTIVE SESSION
# =========================

@router.patch("/session")
def update_geofence_session(
    payload: UpdateGeofenceSessionRequest,
    current_user=Depends(require_instructor),
):
    if (
        not ACTIVE_SESSION["is_open"]
        or ACTIVE_SESSION["id"] is None
    ):
        raise HTTPException(
            status_code=409,
            detail="No active session to update",
        )

    session_id = int(ACTIVE_SESSION["id"])

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            UPDATE attendance_sessions
            SET geofence_radius = ?
            WHERE session_id = ?
            """,
            (
                payload.radius_m,
                session_id,
            ),
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Attendance session not found",
            )

        conn.commit()

    except HTTPException:
        conn.rollback()
        raise

    except Exception as error:
        conn.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Could not update geofence: {str(error)}",
        )

    finally:
        conn.close()

    ACTIVE_SESSION["radius_m"] = payload.radius_m

    # Reset temporary debounce candidates because the
    # geofence boundary itself has changed.
    tracker_keys_to_remove = [
        key
        for key in PRESENCE_TRACKER.keys()
        if key[0] == session_id
    ]

    for key in tracker_keys_to_remove:
        del PRESENCE_TRACKER[key]

    return {
        "message": "Geofence updated",
        "session": ACTIVE_SESSION,
        "engine": "tile38",
    }


# =========================
# END SESSION
# =========================

@router.post("/session/end")
def end_geofence_session(
    current_user=Depends(require_instructor),
):
    if not ACTIVE_SESSION["is_open"] or ACTIVE_SESSION["id"] is None:
        raise HTTPException(
            status_code=409,
            detail="No active session to end",
        )

    session_id = int(ACTIVE_SESSION["id"])

    # Store attendance session times in Central Time.
    now = datetime.now(CENTRAL_TZ)

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            UPDATE attendance_sessions
            SET end_time = ?
            WHERE session_id = ?
            """,
            (
                now.strftime("%H:%M:%S"),
                session_id,
            ),
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Attendance session not found",
            )

        conn.commit()

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Could not end attendance session: {str(e)}",
        )

    finally:
        conn.close()

    # Clear in-memory presence tracking for all students in this session.

    tracker_keys_to_remove = [
        key for key in PRESENCE_TRACKER.keys()
        if key[0] == session_id
    ]     
    for key in tracker_keys_to_remove:
        del PRESENCE_TRACKER[key]

    # Remove the ended session's geofence from Tile38.
    delete_geofence(session_id=ACTIVE_SESSION["id"])    

    ACTIVE_SESSION["is_open"] = False

    return {
        "message": "Geofence session ended",
        "session": ACTIVE_SESSION,
        "engine": "tile38",
    }


# =========================
# CHECK STUDENT LOCATION
# =========================

@router.post("/check")
def check_student_location(
    payload: GeofenceCheckRequest,
    current_user=Depends(get_current_user),
):
    expire_session_if_needed()
    
    if not ACTIVE_SESSION["is_open"]:
        return {
            "inside": False,
            "allow_biometric": False,
            "reason": "Session closed",
            "engine": "tile38",
        }

    # GPS accuracy is treated separately from
    # the instructor-selected classroom radius.
    #
    # Cap the additional tolerance at 10 meters
    # so poor GPS accuracy cannot turn a classroom
    # geofence into a building-sized geofence.
    accuracy_buffer_m = min(payload.accuracy_m, 10.0)

    allowed_radius_m = (
        ACTIVE_SESSION["radius_m"] + accuracy_buffer_m
    )

    distance_m = distance_between_meters(
        payload.lat,
        payload.lon,
        ACTIVE_SESSION["center_lat"],
        ACTIVE_SESSION["center_lon"],
    )

    # Tile38 is the authoritative geofence engine.
    # The frontend only receives the resulting
    # inside/outside decision.

    # 1. Tile38 calculates raw inside/outside
    inside = check_geofence(
        session_id=ACTIVE_SESSION["id"],
        user_lat=payload.lat,
        user_lon=payload.lon,
        radius_m=allowed_radius_m,
    )

    # Find this student's attendance record
    user_id = current_user["user_id"]
    session_id = int(ACTIVE_SESSION["id"])

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Presence events are only tracked after a student
        # has successfully completed attendance check-in.
        cursor.execute(
            """
            SELECT attendance_id
            FROM attendance_records
            WHERE session_id = ?
                AND student_id = ?
            """,
            (
                session_id,
                user_id,
            ),
        )

        attendance = cursor.fetchone()

    finally:
        conn.close()

    # 3. Student has not checked in yet.
    # Return noraml geofence result so biometrics can still be enabled.
    if not attendance:
        return {
            "inside": inside,
            "allow_biometric": inside,
            "reason": (
                "Inside geofence"
                if inside
                else "Outside geofence"
            ),
            "radius_m": ACTIVE_SESSION["radius_m"],
            "accuracy_buffer_m": accuracy_buffer_m,
            "allowed_radius_m": allowed_radius_m,
            "distance_m": distance_m,
            "presence_tracking": False,
            "engine": "tile38",
        }

    #4. Student HAS checked in.
    # Begin presence tracking
    attendance_id = attendance["attendance_id"]

    tracker_key = (
        session_id,
        user_id,
    )

    if tracker_key not in PRESENCE_TRACKER:
        PRESENCE_TRACKER[tracker_key] = {
            "confirmed_state":
                get_confirmed_presence_state(attendance_id),
            "candidate_state": None,
            "candidate_count": 0
        }

    tracker = PRESENCE_TRACKER[tracker_key]

    raw_state = (
        "INSIDE"
        if inside
        else "OUTSIDE"
    )


    event_type = None
    state_changed = False

    # GPS agrees with the already confirmed state
    # Clear any temp candidate transition.
    if raw_state == tracker["confirmed_state"]:

        tracker["candidate_state"] = None
        tracker["candidate_count"] = 0

    else:

        # Continue counting the same candidate state.
        if(tracker["candidate_state"] == raw_state):
            tracker["candidate_count"] += 1

        else:
            # A different possible state change began
            tracker["candidate_state"] = raw_state
            tracker["candidate_count"] = 1


        # Only commit the change after three
        # consecutive matching Tile38 results.
        if(tracker["candidate_count"] >= CONFIRMATION_CHECKS):
            previous_state = (tracker["confirmed_state"])
            
            tracker["confirmed_state"] = (raw_state)

            tracker["candidate_state"] = None
            tracker["candidate_count"] = 0

            if(previous_state == "INSIDE" and raw_state == "OUTSIDE"):
                event_type = "EXIT"

            elif(previous_state == "OUTSIDE" and raw_state == "INSIDE"):
                event_type = "REENTER"

            state_changed = (event_type is not None)

        if state_changed:
            event_time = datetime.now(
                CENTRAL_TZ
            ).strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            conn = get_db_connection()
            cursor = conn.cursor()

            try:
                cursor.execute(
                """
                INSERT INTO geofence_status_changes (
                    attendance_id,
                    event_type,
                    event_time
                )
                VALUES (?, ?, ?)
                """,
                (
                    attendance_id,
                    event_type,
                    event_time,
                ),
            )

                conn.commit()

            finally:
                conn.close()

    return {

        "inside": inside,
        "allow_biometric": inside,
        "confirmed_state": tracker["confirmed_state"],
        "candidate_state": tracker["candidate_state"],
        "candidate_count": tracker["candidate_count"],
        "state_changed": state_changed,
        "event_type": event_type,
        "radius_m": ACTIVE_SESSION["radius_m"],
        "accuracy_buffer_m": accuracy_buffer_m,
        "allowed_radius_m": allowed_radius_m,
        "distance_m": distance_m,
        "presence_tracking": True,
        "engine": "tile38",
    }
