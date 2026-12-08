
# GeoFace - Geofence & Presence Verification

## Overview

The GeoFace geofence component provides location-based attendance verification and session-based classroom presence validation. It determines whether a student is physically located within an instructor-defined classroom boundary before allowing biometric verification.

Following successful attendance check-in, the system performs periodic location validation to determine whether the student remains within the classroom boundary. Confirmed entry, exit, and re-entry events are recorded and used to calculate cumulative classroom attendance duration.

The geofence component was developed during Capstone I and substantially expanded during Capstone II.

---

## Design Objectives

- Verify student physical presence before biometric attendance verification.
- Reduce attendance misuse through periodic presence validation.
- Support instructor-defined classroom boundaries.
- Reduce false presence transitions caused by GPS inaccuracies.
- Record classroom entry, exit, and re-entry events.
- Calculate cumulative time spent within the classroom boundary.
- Limit location verification to attendance-related activities.
- Maintain separation between geospatial and biometric verification.
- Support local and remotely hosted backend configurations.

---

## Technologies Used

- Python
- FastAPI
- Tile38
- Redis Python Client (RESP2)
- Docker
- Docker Compose
- SQLite
- React Native
- Expo Location
- TypeScript

---

## System Architecture

The geofence component operates across the student mobile application, FastAPI backend, Tile38 geospatial engine, and SQLite database.

```mermaid
flowchart TD
    A[Instructor Dashboard] --> B[FastAPI Backend]
    C[Student Mobile Application] --> B
    B --> D[Tile38 Geospatial Engine]
    B --> E[SQLite Database]
    B --> F[Biometric Verification]
    D --> B
    B --> A
    B --> C
```

### Component Responsibilities

| Component | Responsibility |
| --- | --- |
| Student Mobile Application | Retrieves device location and submits periodic presence checks |
| Instructor Dashboard | Configures geofences and manages attendance sessions |
| FastAPI Backend | Controls session lifecycle, validation, state confirmation, and attendance logic |
| Tile38 | Performs geospatial boundary queries |
| SQLite | Stores attendance sessions, attendance records, and confirmed presence events |
| Biometric Component | Performs facial recognition and liveness verification |

---

## Relevant Source Files

### Backend

- `backend/routes/geofence.py`
  - Attendance session lifecycle
  - Geofence configuration
  - Location validation
  - Presence state confirmation
  - Session expiration and restoration

- `backend/services/tile38_service.py`
  - Tile38 connection
  - Geofence storage
  - Spatial boundary queries
  - Geofence removal

- `backend/routes/checkin.py`
  - Attendance check-in validation
  - Biometric verification integration
  - Attendance record creation
  - Entry and exit timestamp processing
  - Classroom duration calculations

- `backend/database/init_db.py`
  - Attendance database initialization
  - Attendance session schema
  - Geofence event storage

- `backend/docker-compose.yml`
  - Local Tile38 container configuration

### Frontend

- `react_demo/reactDemo/hooks/usePresenceTracking.tsx`
  - Foreground location verification
  - Periodic presence checks
  - Active session polling
  - Distance-based privacy cutoff
  - Location watcher management

- `react_demo/reactDemo/app/checkIn.tsx`
  - Student check-in interface
  - Geofence validation feedback
  - Biometric verification integration

- `react_demo/reactDemo/app/dashboard.tsx`
  - Student dashboard
  - Attendance and course information
  - Presence verification integration

- `react_demo/reactDemo/app/dashboardInstructor.tsx`
  - Instructor session management
  - Geofence radius configuration
  - Attendance and presence information

---

## Development History

### Capstone I

The original geofence implementation used application-level geographic distance calculations to determine whether a student was located within a predefined classroom boundary.

The initial implementation focused primarily on validating student location before attendance check-in.

### Capstone II

Capstone II transitioned spatial boundary validation to Tile38 and expanded the system to support periodic classroom presence verification.

Major improvements included:

- Dedicated geospatial query processing using Tile38.
- Instructor-configurable classroom geofences.
- GPS accuracy buffering.
- Periodic presence validation.
- Confirmation of presence state transitions.
- Classroom exit and re-entry detection.
- Attendance timestamp and duration calculations.
- Session-based privacy controls.
- Distance-based GPS verification cutoff.
- Attendance session expiration and recovery.
- Integration with biometric verification.
- Integration with instructor and student dashboards.

Geographic distance calculations remain part of the backend for distance reporting and privacy cutoff functionality. Tile38 performs the primary spatial boundary validation.

---

## Tile38 Integration

Tile38 is used as the dedicated geospatial engine for classroom boundary validation.

The FastAPI backend communicates with Tile38 using the Redis-compatible RESP2 protocol through the Python Redis client.

### Connection Configuration

| Setting | Value |
| --- | --- |
| Host | localhost |
| Port | 9851 |
| Protocol | RESP2 |
| Container | Tile38 |

Tile38 is hosted within a Docker container and is accessed locally by the FastAPI backend.

### Geofence Storage

When an instructor starts an attendance session, the classroom center coordinates are stored in Tile38 using the attendance session ID.

Conceptual command:

```text
SET class_geofences <session_id> POINT <latitude> <longitude>
```

The session radius and additional attendance information are managed by the FastAPI backend and SQLite database.

### Spatial Validation

When a student submits their location, the backend performs a Tile38 spatial query to determine whether the stored classroom center falls within the permitted distance from the student's coordinates.

Conceptual command:

```text
NEARBY class_geofences IDS POINT <latitude> <longitude> <radius>
```

The backend evaluates whether the active attendance session ID is returned by the query.

If the session ID is returned, the student is considered inside the allowed geofence.

### Geofence Removal

When an attendance session ends, the corresponding geofence is removed from Tile38.

Conceptual command:

```text
DEL class_geofences <session_id>
```

Persistent attendance records remain available within SQLite.

---

## Geofence Configuration

The instructor configures the classroom geofence through the instructor dashboard.

The current implementation uses the following configuration:

| Parameter | Value |
| --- | --- |
| Minimum Geofence Radius | 10 meters |
| Maximum Geofence Radius | 25 meters |
| Maximum GPS Accuracy Buffer | 10 meters |
| Presence Check Interval | 10 seconds |
| Active Session Polling Interval | 5 seconds |
| State Confirmation Requirement | 3 consecutive matching results |
| Privacy Distance Cutoff | 100 meters from geofence center |
| Default Session Duration | 75 minutes |
| Minimum Session Duration | 15 minutes |
| Maximum Session Duration | 480 minutes |

Session duration is determined by the configured course duration and enforced within the backend's supported limits.

The current backend supports one active attendance session at a time.

---

## GPS Accuracy Buffering

Mobile GPS measurements may fluctuate due to environmental conditions, device limitations, building structures, and satellite visibility.

To account for reported GPS uncertainty, the backend applies an accuracy buffer to the configured geofence radius.

The accuracy buffer is capped at 10 meters to prevent poor location accuracy from excessively expanding the classroom boundary.

```python
accuracy_buffer_m = min(payload.accuracy_m, 10.0)

allowed_radius_m = (
    ACTIVE_SESSION["radius_m"] + accuracy_buffer_m
)
```

### Example

| Configured Radius | GPS Accuracy | Applied Buffer | Allowed Radius |
| --- | --- | --- | --- |
| 15 m | 3 m | 3 m | 18 m |
| 15 m | 8 m | 8 m | 23 m |
| 15 m | 20 m | 10 m | 25 m |
| 25 m | 30 m | 10 m | 35 m |

The buffer improves tolerance for GPS uncertainty while maintaining a maximum permitted expansion of the configured boundary.

GPS accuracy buffering does not guarantee precise indoor room-level positioning.

---

## Attendance Verification Workflow

1. An administrator assigns an instructor to a course.
2. Students are explicitly enrolled into the course.
3. The instructor selects the course and configures the classroom geofence.
4. The instructor starts an attendance session.
5. The student opens the mobile application.
6. The application discovers the active attendance session.
7. The student requests location verification.
8. The mobile device retrieves its current GPS coordinates.
9. The coordinates and reported accuracy are submitted to FastAPI.
10. FastAPI validates the location using Tile38.
11. Successful location validation enables biometric verification.
12. The student completes facial recognition and liveness verification.
13. The backend revalidates location and consumes the biometric verification result.
14. Successful attendance check-in creates an attendance record.
15. Periodic presence verification begins.
16. Confirmed classroom exit and re-entry events are recorded.
17. The instructor ends the session or the session expires.
18. Attendance records remain available for historical review and CSV export.

```mermaid
flowchart TD
    A[Instructor Starts Session] --> B[Student Requests Check-In]
    B --> C[Retrieve GPS Location]
    C --> D[Tile38 Location Validation]
    D --> E{Inside Geofence?}
    E -- No --> F[Check-In Restricted]
    F --> C
    E -- Yes --> G[Biometric Verification]
    G --> H{Verification Successful?}
    H -- No --> G
    H -- Yes --> I[Backend Check-In Validation]
    I --> J[Attendance Recorded]
    J --> K[Periodic Presence Tracking]
    K --> L[Record Confirmed Presence Events]
    L --> M{Session Active?}
    M -- Yes --> K
    M -- No --> N[Stop Location Tracking]
```

---

## Periodic Presence Tracking

Periodic presence verification begins after successful student attendance check-in.

The mobile application uses Expo Location to retrieve foreground device location information.

The device maintains a location watcher while the attendance verification workflow is active. Location validation requests are submitted to the backend approximately every 10 seconds.

The application also polls the backend approximately every 5 seconds to determine whether an attendance session remains active and whether the student has successfully checked in.

Session status polling does not itself include student GPS coordinates.

The periodic verification implementation is designed to:

- Avoid periodic GPS collection before successful check-in.
- Avoid transmitting every location watcher update.
- Stop location verification when an attendance session ends.
- Stop verification when the student is no longer authenticated.
- Pause verification when the distance-based privacy cutoff is reached.
- Allow intentional location refresh when necessary.

---

## Presence State Confirmation

GPS fluctuations may temporarily report a student outside the classroom even when the student has not physically left.

To reduce false attendance events, the backend maintains both raw and confirmed presence states.

### Raw Presence State

The raw presence state represents the immediate Tile38 validation result.

Possible values:

- INSIDE
- OUTSIDE

### Confirmed Presence State

The confirmed presence state represents the student's accepted classroom presence state.

A state transition requires three consecutive matching geofence results that differ from the currently confirmed state.

### Example: Classroom Exit

| Check | Tile38 Result | Candidate Count | Confirmed State |
| --- | --- | --- | --- |
| Initial | INSIDE | 0 | INSIDE |
| Check 1 | OUTSIDE | 1 | INSIDE |
| Check 2 | OUTSIDE | 2 | INSIDE |
| Check 3 | OUTSIDE | Confirmed | OUTSIDE |

After the third consecutive outside result, the backend records an EXIT event.

### Example: Temporary GPS Inaccuracy

| Check | Tile38 Result | Candidate Count | Confirmed State |
| --- | --- | --- | --- |
| Initial | INSIDE | 0 | INSIDE |
| Check 1 | OUTSIDE | 1 | INSIDE |
| Check 2 | OUTSIDE | 2 | INSIDE |
| Check 3 | INSIDE | 0 | INSIDE |

In this example, no EXIT event is recorded because the outside state was not confirmed.

### Example: Classroom Re-entry

| Check | Tile38 Result | Candidate Count | Confirmed State |
| --- | --- | --- | --- |
| Initial | OUTSIDE | 0 | OUTSIDE |
| Check 1 | INSIDE | 1 | OUTSIDE |
| Check 2 | INSIDE | 2 | OUTSIDE |
| Check 3 | INSIDE | Confirmed | INSIDE |

After the third consecutive inside result, the backend records a REENTER event.

```mermaid
stateDiagram-v2
    [*] --> INSIDE: Successful Check-In
    INSIDE --> OUTSIDE: 3 Consecutive Outside Results
    OUTSIDE --> INSIDE: 3 Consecutive Inside Results
    INSIDE --> [*]: Session Ends
    OUTSIDE --> [*]: Session Ends
```

The three-check confirmation mechanism applies to ongoing presence verification. Initial geofence eligibility does not require three consecutive inside results.

---

## Presence Events

Confirmed attendance-related events are stored within the SQLite database.

### ENTER

Represents the student's initial classroom entry associated with successful attendance check-in.

### EXIT

Represents a confirmed transition from inside to outside the classroom geofence.

### REENTER

Represents a confirmed transition from outside to inside the classroom geofence.

The backend stores event timestamps and associates each event with its corresponding attendance record.

Presence events are separate from instructor-controlled attendance classifications.

A student leaving the classroom boundary does not necessarily cause the student's attendance classification to automatically become absent.

---

## Attendance Duration Calculation

The backend calculates cumulative classroom attendance duration using recorded presence events.

Time spent outside the geofence is excluded from the calculated classroom duration.

### Example

| Event | Time |
| --- | --- |
| ENTER | 10:00 AM |
| EXIT | 10:20 AM |
| REENTER | 10:25 AM |
| Session End | 11:00 AM |

Attendance duration:

- First classroom interval: 20 minutes
- Time outside classroom: 5 minutes
- Second classroom interval: 35 minutes
- Total recorded classroom duration: 55 minutes

The instructor dashboard provides:

- First Entry Time
- Latest Entry Time
- Latest Exit Time
- Total Time in Class
- Attendance Status

Attendance duration reflects recorded presence events rather than an uninterrupted history of exact device movement.

---

## Session Lifecycle

### Session Start

The instructor configures the classroom location and geofence radius before starting the attendance session.

The backend:

- Creates the attendance session.
- Associates the session with the selected course.
- Records session timing information.
- Establishes the session roster.
- Stores the classroom center in Tile38.
- Makes the active attendance session available to eligible students.

### Active Session

During an active session:

- Eligible students may complete attendance verification.
- Checked-in students may undergo periodic presence validation.
- Confirmed presence events are recorded.
- Classroom duration information is calculated.
- Instructors may review attendance and adjust the geofence radius.

### Session End

When a session ends:

- The backend records the session end time.
- The active geofence is removed from Tile38.
- Associated presence verification state is cleared.
- The mobile application stops periodic GPS verification after detecting session termination.
- Attendance duration calculations are limited to the completed session.
- Historical attendance records remain available.

### Automatic Session Expiration

The backend supports scheduled attendance session expiration using the configured session duration.

Expiration is evaluated through backend activity rather than through a dedicated background scheduling service.

### Session Recovery

If the backend restarts during an unfinished attendance session, the backend attempts to restore the active session from SQLite and recreate its Tile38 geofence.

Persistent attendance records and previously recorded presence events remain available following a backend restart.

---

## Privacy Controls

GeoFace was designed to limit location collection to attendance-related activities.

### Before Check-In

The application requests student location to determine geofence eligibility.

Periodic presence verification does not begin until successful attendance check-in.

### During an Active Session

Location validation requests are submitted periodically rather than continuously transmitting every location update.

Confirmed attendance-related events and timestamps are recorded for attendance calculations.

### Distance-Based Privacy Cutoff

When a student is confirmed outside the geofence and their reported distance from the classroom center reaches or exceeds 100 meters, the mobile application pauses its location watcher.

Both conditions must be satisfied:

- Confirmed presence state is OUTSIDE.
- Distance from the geofence center is at least 100 meters.

The distance cutoff is measured from the classroom center, not from the outer geofence boundary.

A student may intentionally request a location refresh after verification has been paused.

### Outside Active Sessions

The application is designed to stop periodic GPS verification when the attendance session ends or the student is no longer eligible for active presence verification.

GeoFace is not intended to function as a general-purpose student location verification system.

Development logs may contain GPS coordinates and location validation information. These logs should be treated as sensitive and reviewed before production deployment.

---

## Database Integration

The geofence component integrates with the following SQLite tables:

| Table | Purpose |
| --- | --- |
| users | Stores student, instructor, and administrator accounts |
| courses | Stores course information and instructor assignments |
| course_enrollments | Associates students with courses |
| attendance_sessions | Stores session configuration and classroom coordinates |
| session_roster | Stores session-specific student roster information |
| attendance_records | Stores student attendance and verification results |
| geofence_status_changes | Stores confirmed attendance-related presence events |

The geofence status changes table associates presence events with attendance records.

Supported event types:

```text
ENTER
EXIT
REENTER
```

Persistent attendance information is maintained independently of Tile38.

Tile38 is responsible for active spatial queries rather than long-term attendance record storage.

---

## API Endpoints

### Geofence Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | /geofence/session | Retrieves active attendance session information |
| POST | /geofence/session/start | Starts a geofence attendance session |
| PATCH | /geofence/session | Updates the active geofence configuration |
| POST | /geofence/session/end | Ends the active attendance session |
| POST | /geofence/check | Validates student location and presence state |

### Related Attendance Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | /checkin | Processes student attendance verification |
| GET | /checkin/status | Retrieves student check-in status |
| GET | /checkins | Retrieves attendance information |
| GET | /attendance/session-history | Retrieves instructor session history |
| GET | /attendance/session-history/{session_id} | Retrieves session-specific attendance details |

Protected endpoints use JWT authentication and applicable role-based access controls.

Interactive API documentation is available through FastAPI Swagger:

```text
http://localhost:8000/docs
```

---

## Local Deployment

Tile38 runs locally using the Docker Compose configuration included in the backend directory.

From the repository root:

```bash
docker compose -f backend/docker-compose.yml up -d
```

Verify the container is running:

```bash
docker ps
```

The complete GeoFace development environment can be started using:

```bash
chmod +x start-dev.sh
./start-dev.sh
```

The startup script launches Tile38, FastAPI, and Expo.

### Local Network Configuration

Physical student mobile devices must be able to communicate with the computer hosting the FastAPI backend.

The frontend API address is configured in:

```text
react_demo/reactDemo/constants/api.ts
```

The mobile API address must be updated to match the backend computer's reachable LAN IPv4 address.

Refer to the root README for complete installation and network configuration instructions.

---

## Testing & Validation

Geofence testing throughout Capstone I and Capstone II included:

- Tile38 container connectivity.
- Backend communication with Tile38.
- Inside-geofence validation.
- Outside-geofence validation.
- GPS accuracy buffering.
- Configurable classroom radius.
- Initial student location verification.
- Biometric verification restrictions based on location.
- Periodic presence validation.
- Confirmation of presence state changes.
- Classroom exit detection.
- Classroom re-entry detection.
- Attendance timestamp calculations.
- Classroom duration calculations.
- Attendance session termination.
- Local and remote backend connectivity.
- End-to-end attendance integration.

Historical test procedures and recorded results are maintained in the project testing directory:

- [Testing Documentation](../../testing/README.md)
- [Test Cases](../../testing/test-cases.md)
- [Test Results](../../testing/test-results.md)

Historical test documentation may reference earlier geofence configurations used during development.

---

## Known Limitations

### Indoor GPS Accuracy

GPS accuracy may be reduced inside buildings, particularly in multi-floor environments.

The current geofence implementation does not guarantee differentiation between adjacent classrooms or classrooms located on different floors.

### Boundary Fluctuations

GPS coordinates may fluctuate near classroom boundaries.

Accuracy buffering and consecutive-state confirmation reduce false transitions but do not eliminate all location inaccuracies.

### Foreground Tracking

The mobile application uses foreground location services.

Presence validation may be affected by operating system restrictions, application suspension, disabled permissions, and network connectivity.

### Confirmation Delay

Requiring three consecutive matching location results introduces a delay before a presence transition is confirmed.

This is an intentional trade-off between immediate state changes and tolerance for GPS fluctuations.

### Distance-Based Tracking Pause

Students who trigger the 100-meter privacy cutoff may need to intentionally refresh their location when returning to the classroom.

### Concurrent Attendance Sessions

The current backend maintains one active attendance session at a time.

Expanded concurrent session support would require additional backend state management and session-specific verification improvements.

---

## Future Improvements

Potential improvements include:

- Bluetooth Low Energy beacon integration.
- Wireless access point-assisted indoor positioning.
- Improved multi-floor classroom differentiation.
- Expanded concurrent attendance session support.
- Additional automated geofence regression testing.
- Improved network interruption handling.
- Further evaluation of GPS accuracy under different environmental conditions.
- Expanded privacy and location data retention controls.
- Institutional infrastructure and Canvas API integration following authorization.

---

## Conclusion

The GeoFace geofence component combines dedicated geospatial validation, GPS accuracy buffering, presence state confirmation, and attendance duration calculations to extend attendance verification beyond a traditional one-time check-in.

Integration with facial recognition and liveness verification provides complementary physical presence and identity verification mechanisms.

The system maintains instructor authority over attendance decisions while limiting location verification to its intended academic attendance context.

---

## Developer

**Andres Moreira**

University of North Texas  
Computer Science Capstone I & II  
Team 3 JetSet - GeoFace  
Fall 2026

---

## Disclaimer

This component was developed as part of an academic Capstone project. Production deployment would require additional security, privacy, scalability, reliability, and institutional compliance review.