
# GeoFace Prototype

This project implements a mobile-based classroom presence verification system that combines facial recognition, liveness detection, and geofencing to assist instructors with attendance management. The system is developed as part of the University of North Texas Capstone I and Capstone II program and operates independently of the Canvas database while maintaining a Canvas-aligned attendance model.

Students verify their physical presence within an instructor-defined classroom boundary before completing biometric verification. Following successful check-in, periodic geofence checks are performed during the active attendance session to determine whether the student remains within the designated boundary.

Instructors retain authority over attendance records, session management, and manual attendance corrections. Administrators manage user accounts, course assignments, and student enrollemnts.

---

## Design Principles

- Mobile-first implementation using device location and camera capabilities
- Classroom geofence validation during attendance check-in  
- Facial recognition and livenes detection for identity verification
- Session-based presence validation
- No direct access to Canvas databases  
- Role-based access for students, instructors, and administrators
- Instructor-controlled attendance authority
- Administrator-controlled course assignments and student enrollments
- Separation of location validation and biometric verification 
- Privacy-conscious handling of location and biometric information
- Encrypted biometric template storage and controlled data retention
- Separation of biometric encryption keys from attendance database records

---

## Core Capabilities

- Instructor-defined and adjustable classroom geofences
- Geospatial validation using Tile38
- Facial recognition and liveness verification
- Periodic presence validation during active attendance sessions
- GPS accuracy buffering and geofence state confirmation
- Detection and recording of classroom entry, exit, and re-entry events
- Calculation of cumulative time spent within the classroom boundary
- FastAPI backend with authenticated and role-based API access
- Persistent attendance and biometric template storage using SQLite
- Instructor dashboard with attendance and session management
- Instructor-controlled attendance overrides
- Student and instructor attendance history
- CSV export of attendance records
- Administrator dashboard with user and course management
- Instructor assignment and student course enrollment management
- Root administrator account protection
- Automatic session expiration and backend sesison recovery
- Location and camera permmission handling
- AES-GCM encryption of stored biometric templates
- Duplicate biometric enrollment prevention
- Configurable biometric retention deadlines
- Root administrator biometric data management
- Authenticator-protected biometric deletion
- Preservation of historical attendance records following biometric deletion

---

## System Components

### `/backend` 

FastAPI backend containing API routes, authentication and authorization services, database functionality, Tile38 integration, attendance session management, presense verification logic, and administrative functionality.

The backend also contains biometric encryption, biometric indexing, retention management, secure deletion, and administrator authenticator provisioning functionality.

### `/biometrics` 

Biometric processing functionality used for student facial enrollment, facial detection, identity verification, liveness detection, and biometric template generation.

### `/react_demo/reactDemo` 

React Native / Expo frontend containing the student mobile application, instructor dashboard, administration dashboard, attendance history, and shared application services.

### `/docs` 

Directory reserved for project documentation, system design artifacts, and supporting Capstone documentation.

### `/testing`

Testing documentation including defined test cases, recorded test results, and supporting evidence.

### `/images`

Screenshots and supporting images used throughout the project documentation and user manual.

### `CONTRIBUTIONS.md`

Tracks major features, modules, documentation, and other work contributed by each team member throughout the project.

### `/user-manual.md`

Provides installation instructions, system requirements, application workflows, and troubleshooting guidance.

### `/start-dev.sh`

Development startup script used to launch the application.

---

## Execution Model

The system operates independently of Canvas and does not require access to institutional APIs or databases. Attendance records, user accounts, course information, enrollments, and biometric templates are maintained within a local SQLite database.

The FastAPI backend manages authentication, authorization, attendance sessions, biometric verification, and communication with the Tile38 geospatial engine.

Administrators explicitly assign instructors to courses and enroll students into courses. Students are only eligible to participate in attendance sessions associated with their enrolled courses.

Location services are used for initial attendance verification and periodic classroom presence validation following successful check-in. Periodic location verification is limited to active attendance sessions and is designed to stop when the session ends or when the distance-based privacy cutoff is reached.

Biometric processing is performed by the backend using camera frames submitted by the student mobile application.

Biometric templates are encrypted before persistent storage. Encryption keys and administrator authenticator secrets are maintained separately from the SQLite database in a restricted local directory.

The backend operates using a single FastAPI worker to maintain consistent biometric index and security state management.

---

## Attendance Verification Workflow

1. An administrator assigns an instructor and enrolls a student into a course.
2. The instructor configures the classroom geofence and starts an attendance session.
3. An enrolled student initiates attendance check-in.
4. The mobile application requests the student's current location.
5. The location is submitted to the FastAPI backend and valisated using Tile38.
6. If location validation succeeds, facial recognition and liveness verification are performed.
7. The backend confrims biometric verification and revalidates the student's location before recording attendance.
8. Following successful check-in, periodic presence validation begins.
9. Confirmed geofence exit and re-entry events are recorded during active session.
10. The system calculates cumulative classroom attendance duration using recorded presence events.
11. When the session ends, periodic location verification stops and attendance records remain available for review and export.

> Location information is used for attendance verification and session-based presence verification rather than unrestricted background location monitoring.

---

# Project Progress

## Capstone I

### Sprint 0 – Initiation

- Created and initialized the project GitHub repository
- Created and configured the Trello board for project management
- Defined initial team roles and responsibilities
- Selected the Software Development Life Cycle (SDLC) model
- Drafted the Project Charter
- Identified project stakeholders
- Established the initial project structure and development direction

### Sprint 1 – Requirements & Planning

- Developed system requirements and Software Requirements Specification (SRS) 
- Created User Stories for major system roles:
  - Instructor  
  - Student  
  - Admin

- Defined the mobile attendance check-in workflow
- Established project requirements, constraints, and development responsibilities
- Planned the major system components required for the prototype

### Sprint 2 – System Design

- Designed annotated wireframes for key screens:
  - Login / Enrollment screen  
  - Student face scan interface  
  - Student dashboard  
  - Instructor dashboard  

- Developed non-interactive UI prototypes  
- Created system design diagrams:
  - System Architecture Diagram  
  - Data Flow Diagram (DFD)  
  - Entity Relationship Diagram (ERD)  
  - Class Diagram  
  - State Transition Diagram  

- Defined biometric processing workflow:
  - Initial enrollment captures and stores a facial template  
  - Subsequent scans are compared against stored templates  
  - Matching is performed locally using edge processing  

- Designed system features:
  - Geofence-based attendance validation  
  - Session-based attendance verification
  - Instructor-controlled overrides and edits  
  - CSV export for attendance reporting  

### Sprint 3 - MVP Development

- Developed the project's Minimum Viable Product (MVP)
- Implemented the initial functional application prototype
- Combined the major system concepts into a working demonstration
- Developed initial backend functionality
- Integrated early geofence and biometric functionality
- Prepared the MVP for demonstration and evaluation

### Sprint 4 - System Integration & Final Prototype Development

- Continued backend API integration
- Continued facial recognition integration
- Validated geofence functionality
- Developed initial instructor dashboard
- Performed end-to-end system testing
- Integrated the major application components
- Prepared the prototype for Capstone I final demonstration

---

## Capstone II -- System Development & Integration

Capstone II expanded the Capstone I prototype into a functional, end-to-end attendance verification system. Development focused on geospatial validation, real-time presence verification, biometric verification, backend integration, administrative functionality, and improvements to the student and instructor interfaces.

### Sprint 4-5 - New Feature Addition & Implementation
### Real-Time Attendance Tracking 

The system extends attendance verification beyond the initial student check-in by performing periodic presence checks during active attendance sessions.

Implemented functionality includes:

- Monitoring whether a checked-in student remains within the defined classroom boundary
- Recording initial classroom entry timestamps
- Detecting and recording classroom exit and re-entry events
- Confirming presence state changes using three consecutive matching geofence results
- Providing instructors with updated attendance and presence information
- Calculating cumulative time spent within the classroom boundary
- Supporting instructors review of attendance status during a class session
- Excluding time spent outside the geofence from classroom attendance duration
- Stopping periodic location verification when the attendance session ends
- Pausing location verification when a student reaches the distance-based privacy cutoff

This functionality reduces cases where a student completes the initial attendance check-in and then leaves before the class session is complete.

### Tile38 Geofence Integration

The original Capstone I prototype used application-level distance calculations for geofence validation. Capstone II transitioned spatial boundary validation to Tile38.

Implemented functionality includes:

- Storing instructor-defined classroom geofence centers using unique session IDs
- Validating student coordinates against configured classroom boundaries
- Supporting adjustable geofence radii between 10 and 25 meters
- Applying a GPS accuracy buffer capped at 10 meters
- Performing periodic backend location validation approximately every 10 seconds following successful check-in
- Requiring three consecutive matching results before confirming an EXIT or REENTER event
- Pausing GPS verification when a student is confirmed outside and at least 100 meters from the geofence center
- Supporting intentional location refresh following a distance-based verification pause
- Removing active geofence data when the attendance session ends
- Restoring unfinished attendance sessions following a backend restart

Tile38 provides a dedicated geospatial engine for location validation while allowing the application backend to control when and why location checks occur.

### Backend & Database Integration

Backend functionality was expanded to support the complete attendance verification workflow, role-based access, and persistent attendance records.

Implemented functionality includes:

- FastAPI integration with Tile38 and biometric services
- JWT-based authentication and authorization
- Argon2 password hashing
- Role-based access for students, instructors, and administrators
- Persistent SQLite database storage
- Session-specific attendance records and student rosters
- Recording attendance-related timestamps and presence state changes
- Calculation of cumulative classroom attendance duration
- Automatic attendance session expiration
- Recovery of unfinished attendance sessions following backend restarts
- Administrative audit record storage
- Separation of geospatial validation, biometric verification, and attendance records
- Single-worker biometric service management
- Biometric encryption key provisioning and generation management
- Offline migration of legacy biometric records

### Biometric Verification Integration

Biometric verification serves as the identity-validation component of the attendance workflow. Facial processing is performed by the backend using camera frames submitted by the student mobile application.

Implemented functionality includes:

- Student facial enrollment
- Facial detection and embedding generation using InsightFace
- Collection of seven accepted enrollment captures
- Selection and storage of three representative facial templates
- Encrypted binary storage of normalized facial embeddings within SQLite
- Facial matching against previously enrolled biometric templates
- Interactive liveness verification using MediaPipe
- Multiple successful facial matches during identity verification
- Image quality validation and low-light processing
- Short-lived, single-use biometric verification for attendance check-in
- Performance optimization of biometric processing and verification
- In-memory biometric indexing to support efficient facial template matching
- Duplicate biometric enrollment detection across student accounts

The enrollment pipeline also generates and stores periocular biometric templates for future evaluation. Periocular recognition is not currently used to authorize attendance check-in.

### Biometric Security & Data Retention

Biometric security functionality was expanded to protect stored student biometric templates and provide controlled management of sensitive biometric information.

Implemented functionality includes:

- AES-GCM encryption of stored biometric templates
- Separate storage of biometric encryption keys outside the SQLite database
- Generation-specific biometric encryption keys
- Duplicate biometric enrollment prevention
- Configurable biometric retention deadlines
- Restriction of biometric enrollment after the configured retention deadline
- Root administrator access to biometric data management
- Time-based One-Time Password (TOTP) verification for biometric deletion
- Authenticator attempt limiting and code replay prevention
- Administrative audit records for biometric deletion
- Deletion of student biometric templates and the associated generation encryption key
- Preservation of historical attendance records following biometric deletion
- Prevention of biometric check-in using deleted biometric profiles

The biometric retention deadline determines when the authorized root administrator may initiate biometric deletion. Deletion requires a valid authenticator code and is not performed automatically when the deadline is reached.

A new biometric retention period requires a new biometric generation and encryption key. Students must enroll again before biometric verification can resume using their new profiles.

### Student Functionality

The student mobile application provides access to course information, biometric enrollment, attendance verification, and historical attendance records.

Implemented functionality includes:

- Student registration and authentication
- Facial enrollment using the mobile device camera
- Viewing enrolled courses
- Discovering active attendance sessions associated with enrolled courses
- Geofence validation before biometric verification
- Facial recognition and liveness verification during check-in
- Periodic presence verification following successful check-in
- Viewing current attendance and presence information
- Viewing historical attendance records
- Camera and precise location permission handling
- Duplicate biometric enrollment prevention

Students are not automatically enrolled into courses following registration. Course enrollment is managed explicitly through administrative functionality.

### Instructor Functionality

The instructor dashboard was redesigned and expanded to support attendance session management, real-time attendance information, historical records, and attendance corrections.

Implemented functionality includes:

- Viewing assigned courses
- Starting and ending attendance sessions
- Configuring and adjusting classroom geofence radii
- Viewing enrolled students and attendance records
- Reviewing current student presence information
- Viewing initial entry, latest entry, and latest exit timestamps
- Viewing cumulative time spent within the classroom boundary
- Reviewing historical attendance sessions
- Manually overriding student attendance records
- Recording attendance correction notes
- Exporting attendance records to CSV

Instructors retain authority over attendance decisions and may manually correct records when necessary.

### Administrator Functionality

An administrator dashboard was implemented to provide centralized management of users, courses, and enrollment relationships.

Implemented functionality includes:

- Creating and modifying user accounts
- Managing student, instructor, and administrator roles
- Activating and deactivating user accounts
- Creating, modifying, and managing courses
- Assigning instructors to courses
- Enrolling and removing students from courses
- Configuring default course attendance session durations
- Protecting the root administrator account
- Restricting elevated administrative operations
- Recording administrative actions
- Monitoring backend connectivity
- Viewing the current biometric retention period
- Viewing the number of enrolled student biometric profiles
- Viewing the configured biometric retention deadline
- Initiating authorized biometric deletion following the retention deadline
- Authenticator-protected confirmation of biometric deletion

Biometric data management and deletion are restricted to the root administrator.

Administrative password reset, manual session recovery, administrative attendance corrections, system log viewing, and application settings remain potential future improvements.

### User Interface & Experience

The application interfaces were redesigned and refined throughout Capstone II to improve usability, consistency, and accessibility across the three user roles.

Development included:

- Redesigned student dashboard
- Redesigned instructor dashboard
- Administrator dashboard implementation
- Dedicated authentication interfaces for different user roles
- Improved attendance check-in interface
- Improved biometric enrollment and verification feedback
- Attendance history interfaces
- Attendance override interface
- Consistent application styling and visual components
- Improved error handling and user feedback
- Platform-specific authentication storage using Expo SecureStore and browser sessionStorage
- Integrated biometric data management interface within the administrator dashboard
- Biometric retention status and secure deletion confirmation interface

### Sprint 6-7 - Testing & Validation 

Capstone II included testing of individual components and integrated attendance workflows.

Testing areas includes:

- Geofence boundary validation
- Tile38 geospatial queries
- GPS accuracy buffering
- Backend API functionality
- Authentication and role-based access
- Biometric enrollment and verification
- Liveness verification
- Mobile location and camera permissions
- Frontend/backend communication
- Attendance state transitions
- Student boundary exit and re-entry scenarios
- Attendance timestamps and duration calculations
- Instructor attendance management
- Administrative user and course management
- End-to-end attendance workflows

Documented testing procedures and recorded results are maintained in the [`/testing`](./testing) directory.

Individual development contributions are documented in [`CONTRIBUTIONS.md`](./CONTRIBUTIONS.md).

### Sprint 8 - Capstone II Showcase 

GeoFace was presented at the University of North Texas Capstone Showcase on December 1, 2026.

Team 3 JetSet earned **First Place** at the showcase, demonstrating the integrated attendance verification system and its student, instructor, and administrative functionality.

<img src="images/Trophy.png" width="auto" height="250" alt="Just Trophy"> <img src="images/GroupPhoto.png" width="670" height="auto" alt="No Face Picture">

---

## Technologies Used

### Frontend

- React Native
- Expo
- Expo Router
- TypeScript
- React Native Web
- Expo Camera
- Expo Location
- Expo SecureStore

### Backend

- Python
- FastAPI
- Uvicorn
- Pydantic

### Geospatial Services

- Tile38
- Redis Python Client (RESP2 Protocol)
- Docker
- Docker Compose

### Database

- SQLite

### Biometrics

- InsightFace
- OpenCV
- MediaPipe
- ONNX
- NumPy

### Authentication & Security

- JSON Web Tokens (JWT)
- Argon2
- Role-Based Access Control (RBAC)
- Environment-Based Secret Configuration
- Browser sessionStorage
- Cryptography
- AES-GCM authenticated encryption
- PyOTP
- Time-based One-Time Passwords (TOTP)

### Development & Project Management

- Git
- GitHub
- Visual Studio Code
- Trello

---

# Development Setup

## Prerequisites

- Python 3.12
- Node.js and npm
- Docker with Docker Compose
- Git
- Bash terminal (Linux, macOS, or WSL2 on Windows)
- curl
- Compatible Expo Go application or development build
- Physical mobile device with camera and GPS capabilities
- Authenticator application for root administrator biometric deletion

When using Windows with WSL2, Docker Desktop must be running with WSL integration enabled.

## Backend Setup

From the project root:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ..
```

Python 3.12 is required by the development startup script for compatibility with the biometric processing dependencies.

## Frontend Setup

From the project root:

```bash
cd react_demo/reactDemo
npm install
cd ../..
```

## API Configuration

The frontend communicates with the backend through:

`react_demo/reactDemo/constants/api.ts`

Before testing on a physical mobile device, replace the configured mobile IP address with the LAN IPv4 address of the computer hosting the FastAPI backend.

Refer to the Physical Device Testing section for additional configuration instructions.

## Biometric Security Configuration

The biometric service requires a local encryption key, a biometric generation identifier, and a configured retention deadline.

These values must be configured before biometric enrollment and verification can be performed.

### Configure the Biometric Environment

From the project root, activate the backend virtual environment:

```bash
source backend/.venv/bin/activate
```

Create a restricted directory outside the project repository for biometric encryption keys and administrator authenticator secrets:

```bash
mkdir -p "$HOME/geoface-secrets"
chmod 700 "$HOME/geoface-secrets"
```

Configure the biometric environment variables:

```bash
export GEOFACE_BIOMETRIC_SECRETS="$HOME/geoface-secrets"
export GEOFACE_BIOMETRIC_GENERATION="local-01"
export GEOFACE_BIOMETRIC_DEADLINE="2027-05-31T23:59:59-05:00"
```

The retention deadline shown above is an example for local evaluation. Select an appropriate future deadline for the intended retention period.

| Environment Variable | Description |
| --- | --- |
| `GEOFACE_BIOMETRIC_SECRETS` | Absolute path to the restricted directory containing biometric encryption keys and authenticator secrets |
| `GEOFACE_BIOMETRIC_GENERATION` | Unique identifier for the current biometric retention period |
| `GEOFACE_BIOMETRIC_DEADLINE` | Retention deadline in ISO 8601 format with an explicit UTC offset |

These environment variables must be available to the backend process each time the application starts.

If a new terminal is opened, configure the environment variables again before starting the application.

### Initialize the Database

If the local database has not already been initialized, run:

```bash
python backend/database/init_db.py
```

### Provision the Biometric Encryption Key

With the FastAPI backend stopped, run:

```bash
python -m backend.biometric_tool \
    --database backend/database/attendance.db \
    provision-key
```

This creates a generation-specific encryption key within the configured secrets directory.

Only provision a key once for each new biometric generation. Existing encryption keys must be retained while their associated biometric profiles are in use.

Do not overwrite, regenerate, or delete an existing encryption key manually.

### Existing Biometric Database Migration

Existing databases containing legacy unencrypted biometric templates require explicit offline migration before those templates can be used with the encrypted biometric service.

This step is not required for a fresh database without legacy biometric profiles.

Back up the existing database securely and stop FastAPI before performing the migration.

After configuring the biometric environment and provisioning the encryption key, run:

```bash
python -m backend.biometric_tool \
    --database backend/database/attendance.db \
    migrate --confirm
```

Database backups containing biometric information must be protected and managed according to the applicable retention policy.

### Biometric Service Availability

The backend runs with a single FastAPI worker and maintains a database lock to prevent concurrent biometric workers from accessing the same biometric security state.

Biometric API requests may return HTTP 503 Service Unavailable when:

- Required biometric environment variables are missing or invalid.
- The configured encryption key is unavailable.
- Existing biometric records require offline migration.
- The biometric service cannot safely access its configured security state.

If the biometric management interface is unavailable, verify the environment variables, retention deadline, encryption key, and backend configuration before attempting to modify or reset the database.

## One-Command Development Startup

The project includes a helper script named `start-dev.sh` in the project root.

Before running the script, ensure that the backend and frontend dependencies have been installed and Docker is running.

Complete the biometric security configuration before starting the application if biometric functionality is required.

From the project root:

```bash
chmod +x start-dev.sh
./start-dev.sh
```

The startup script performs the following operations:

1. Verifies that Docker is running.
2. Starts the Tile38 Docker container.
3. Activates the Python virtual environment.
4. Generates a local JWT secret if the root `.env` file does not exist.
5. Initializes the SQLite database if it does not exist.
6. Starts the FastAPI backend.
7. Waits for the backend to become available.
8. Starts the Expo frontend using LAN mode.

The startup script validates the Python 3.12 environment and launches FastAPI using a single worker.

Biometric encryption keys and administrator authenticator secrets are provisioned separately and are not automatically generated by the startup script.

### Local Services

| Service | Address |
| --- | --- |
| FastAPI | http://localhost:8000 |
| Swagger API Documentation | http://localhost:8000/docs |
| Expo Web | http://localhost:8081 |
| Tile38 | localhost:9851 |

The Expo port may differ if the default port is already in use.

### Launching the Application

- Press `w` in the Expo terminal to open the web application.
- Use a compatible Expo mobile client or development build to open the student application.
- Press `s` in the Expo terminal to switch between development build and Expo Go modes when available.
- Grant the necessary camera and location permissions.

### Stopping the Application

Press `Ctrl+C` in the startup terminal to stop Expo and FastAPI.

Tile38 remains running in Docker after the startup script exits.

To stop Tile38 manually, run the following command from the project root:

```bash
docker compose -f backend/docker-compose.yml stop
```

Existing database records are preserved between application restarts.

---

## Initial Database & Account Setup

A fresh installation does not contain existing user accounts, course assignments, attendance records, or biometric profiles.

The development startup script automatically initializes the SQLite database when it does not exist. However, an initial administrator account must be created before administrative functionality can be accessed.

### Create the Initial Administrator

After the database has been initialized, open a separate Bash terminal from the project root and activate the Python virtual environment:

```bash
source backend/.venv/bin/activate
```

Run the following command to create a local root administrator:

```bash
python - <<'PY'
from getpass import getpass
from backend.database.db import get_db_connection
from backend.services.auth_service import hash_password

email = input("Administrator email: ").strip().lower()
password = getpass("Administrator password: ")

if not email or not password:
    raise SystemExit("Email and password are required.")

conn = get_db_connection()

try:
    existing = conn.execute(
        "SELECT user_id FROM users WHERE is_root_admin = 1"
    ).fetchone()

    if existing:
        raise SystemExit("A root administrator already exists.")

    conn.execute(
        """
        INSERT INTO users (
            full_name,
            email,
            password_hash,
            role,
            is_active,
            is_root_admin
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            "Root Administrator",
            email,
            hash_password(password),
            "admin",
            1,
            1
        )
    )

    conn.commit()
    print("Root administrator created successfully.")

finally:
    conn.close()
PY
```

The administrator can now sign in through the administrator login interface using the credentials entered during account creation.

### Configure the Root Administrator Authenticator

The biometric deletion functionality requires an authenticator to be provisioned for the root administrator account.

Stop the FastAPI backend before provisioning the authenticator. Ensure the biometric environment variables are configured in the current terminal.

From the project root, activate the backend virtual environment:

```bash
source backend/.venv/bin/activate
```

Identify the root administrator's user ID:

```bash
python - <<'PY'
from backend.database.db import get_db_connection

conn = get_db_connection()

try:
    row = conn.execute(
        "SELECT user_id FROM users WHERE is_root_admin = 1"
    ).fetchone()

    if row:
        print("Root administrator user ID:", row[0])
    else:
        print("No root administrator found.")
finally:
    conn.close()
PY
```

Provision the authenticator using the root administrator's actual user ID:

```bash
read -r -p "Root administrator user ID: " ROOT_ADMIN_ID

python -m backend.biometric_tool \
    --database backend/database/attendance.db \
    provision-mfa "$ROOT_ADMIN_ID"
```

The provisioning process creates an administrator-specific TOTP secret within the configured biometric secrets directory.

Configure a compatible authenticator application using the provisioned secret. The authenticator application generates time-based verification codes used to authorize biometric deletion.

Authenticator secrets must remain private and must not be included in the repository, screenshots, shared documentation, or demonstration recordings.

Restart the application after provisioning is complete.

### Configure the Application

After signing in as the administrator:

1. Create an instructor account.
2. Create a student account or allow the student to register through the mobile application.
3. Create a course.
4. Assign the instructor to the course.
5. Enroll the student into the course.
6. Have the student complete facial enrollment.
7. Sign in as the instructor and begin an attendance session.

### Biometric Data Management

The root administrator can access the Biometric Data Management interface from the administrator dashboard.

The interface provides:

- Current biometric retention status
- Number of enrolled student biometric profiles
- Configured biometric retention deadline
- Biometric deletion availability
- Authenticator-protected deletion confirmation

Biometric deletion remains unavailable until the configured retention deadline has been reached.

After the deadline, the root administrator may initiate deletion and confirm the operation using a valid authenticator code.

Successful deletion removes student biometric templates and the associated generation encryption key. Existing attendance records remain available for review and export.

Biometric verification cannot resume using the deleted profiles.

To begin a new retention period, stop the backend, configure a new biometric generation identifier and future retention deadline, and provision a new encryption key. Students must complete biometric enrollment again.

Previously deleted biometric generations must not be reused.

### Optional Demonstration Data

The repository also includes a demonstration database seed script.

From the project root, with the Python virtual environment activated:

```bash
python -m backend.database.seed
```

The seed script creates demonstration instructor accounts, student accounts, a course, and associated student enrollments.

The seed script does not create a root administrator or enrolled biometric profiles.

Only run the seed script once on a fresh demonstration database to avoid duplicate database entries.

### Database Persistence

The SQLite database is stored at:

`backend/database/attendance.db`

The database persists between application restarts and is excluded from version control.

JWT secrets, local databases, and personal biometric information should not be distributed with the submitted source code.

The biometric service also maintains local security state and worker lock files:

- `backend/database/attendance.db.biometric-state`
- `backend/database/attendance.db.biometric-lock`

These runtime files are excluded from version control.

Biometric security state must be preserved between application restarts. It must not be manually deleted to bypass biometric retention or deletion controls.

Biometric encryption keys and administrator authenticator secrets are stored outside the project repository and must not be committed to version control.

---

## Key Innovation

GeoFace combines three complementary attendance verification mechanisms:

- **Geofencing:** Validates the student's physical presence within an instructor-defined classroom boundary.
- **Facial Recognition and Liveness Verification:** Confirms the student's identity and provides protection against basic biometric spoofing attempts.
- **Session-Based Presence Tracking:** Validates continued classroom presence following successful attendance check-in.

Unlike attendance systems that rely exclusively on an initial check-in, GeoFace records confirmed classroom exit and re-entry events and calculates cumulative time spent within the geofence.

This approach provides instructors with additional attendance information while maintaining instructor authority over final attendance decisions.

GeoFace also separates sensitive biometric information from historical attendance records, allowing authorized biometric deletion without removing the institution's attendance history.

---

## Physical Device Testing

When testing the student application on a physical mobile device, the device must be able to communicate with the computer hosting the FastAPI backend.

The backend API address is configured in:

`react_demo/reactDemo/constants/api.ts`

The default local configuration uses separate addresses for web and mobile platforms:

```ts
import { Platform } from "react-native";

export const API_BASE =
    Platform.OS === "web"
        ? "http://localhost:8000"
        : "http://192.168.50.206:8000";
```

### Configuration Requirements

- Replace `192.168.50.206` with the LAN IPv4 address of the computer hosting the FastAPI backend.
- The mobile device and backend computer must be able to communicate over the local network.
- Do not use `localhost` or `127.0.0.1` as the backend address for a physical mobile device.
- FastAPI must be listening on `0.0.0.0:8000`.
- The host firewall must permit the required network connections.
- Camera and precise location permissions must be granted.
- Additional network configuration may be required when hosting the backend through WSL2.

### Finding the Host IP Address

Windows:

```bash
ipconfig
```

Linux:

```bash
hostname -I
```

macOS (typical Wi-Fi interface):

```bash
ipconfig getifaddr en0
```

Use the host's LAN IPv4 address that is reachable from the mobile device.

When using WSL2, the Windows host IP address may be required instead of the internal WSL2 IP address.

---

## Deployment Architecture

GeoFace supports both local development and remotely hosted backend configurations. The frontend and backend operate independently, allowing the backend infrastructure to be relocated without requiring changes to the core attendance workflow.

### Local Deployment

Local deployment is intended for development, testing, and academic evaluation.

- FastAPI runs on the local development computer.
- Tile38 runs within a local Docker container.
- SQLite provides persistent local database storage.
- Expo serves the application frontend.
- Physical mobile devices communicate with the backend over the local network.
- Biometric encryption keys and authenticator secrets are maintained in a restricted directory outside the project repository.

### Remote Server Deployment

During Capstone II development and demonstration, GeoFace was also deployed using dedicated backend servers.

The development infrastructure included:

- Intel-based mini PC serving as the primary backend host
- Raspberry Pi 5 serving as an alternative backend host
- FastAPI application services
- Tile38 geospatial services
- Persistent SQLite database storage
- Tailscale-based networking and HTTPS connectivity
- Expo frontend distribution

The frontend communicates with the selected backend through a centralized API configuration file.

Remote deployment allows student, instructor, and administrator interfaces to communicate with a centralized backend without requiring each user to host application services locally.

The original development server addresses are not required for local installation or academic evaluation.

### Institutional Deployment

The separation of frontend, backend, database, and geospatial services allows the system to be adapted to institution-managed infrastructure.

A production deployment would require additional security, scalability, privacy, database management, and institutional integration review.

Institutional deployment would also require formal biometric retention policies, secure encryption key management, administrator authenticator management, and approved procedures for biometric enrollment and deletion.

---

# Testing

Testing documentation is maintained in the [`/testing`](./testing) directory.

Testing throughout Capstone I and Capstone II included individual component validation, system integration, and end-to-end attendance workflows.

Testing areas include:

- Tile38 connectivity and geospatial validation
- Geofence boundary conditions and GPS accuracy buffering
- Presence state confirmation
- Classroom exit and re-entry detection
- Attendance timestamp and duration calculations
- Facial enrollment and biometric verification
- Liveness verification
- Authentication and role-based access
- Mobile camera and location permissions
- Frontend and backend communication
- Instructor attendance management and overrides
- Administrative user and course management
- Attendance history and CSV export
- Local and remote backend connectivity
- Complete attendance verification workflows
- Duplicate biometric enrollment prevention
- Biometric retention deadline enforcement
- Authenticator-protected biometric deletion
- Attendance record preservation following biometric deletion
- Biometric verification availability following biometric deletion

Documented test procedures and results are available in:

- [`testing/test-cases.md`](./testing/test-cases.md)
- [`testing/test-results.md`](./testing/test-results.md)

Additional automated biometric tests are maintained in:

- [`testing/test_geo_biometrics.py`](./testing/test_geo_biometrics.py)

Historical test documentation may reference earlier system configurations used during development.

---

# Privacy & Ethics

GeoFace was developed with privacy-conscious attendance verification as a core design principle.

- Location services are used for attendance-related geofence validation.
- Periodic location verification begins following successful attendance check-in.
- Periodic location verification is limited to active attendance sessions.
- The application is designed to stop location verification when the attendance session ends.
- GPS verification pauses when a student is confirmed outside the geofence and reaches the 100-meter distance cutoff from the geofence center.
- Location updates are submitted periodically rather than continuously transmitted to the backend.
- Attendance-related entry, exit, and re-entry events are recorded for attendance calculations.
- Facial recognition is performed during enrollment and attendance verification.
- Camera frames are processed by the backend to generate and compare biometric templates.
- Biometric templates are stored as AES-GCM encrypted binary embeddings within SQLite.
- Passwords are securely hashed using Argon2.
- Authentication and authorization are managed through JWT and role-based access controls.
- Instructors retain authority over attendance records and manual corrections.
- Administrators manage user accounts, course assignments, and student enrollments.
- Biometric encryption keys are stored separately from the SQLite database.
- Duplicate biometric enrollment detection helps prevent the same biometric identity from being registered under multiple student accounts.
- Biometric retention deadlines are configurable through the backend environment.
- Biometric deletion requires root administrator authorization and a valid authenticator code.
- Biometric deletion is restricted until the configured retention deadline has been reached.
- Historical attendance records are preserved following biometric deletion.
- Administrator biometric deletion actions are recorded for auditing.

Biometric templates remain sensitive personal information even when encrypted. Development logs may contain location or biometric processing information and must be handled appropriately.

Production deployment would require additional security controls, encrypted communications, institutional biometric data retention and deletion policies, informed consent procedures, institutional approval, and privacy compliance review.

---

# Documentation

Additional project documentation and design artifacts are maintained in
`/docs`.

Individual team contributions are documented in
[`CONTRIBUTIONS.md`](./CONTRIBUTIONS.md).

---

## Demonstration & Evaluation

The following procedure can be used to evaluate the integrated GeoFace attendance verification workflow:

1. Install the required backend and frontend dependencies.
2. Configure the local backend API address.
3. Start Docker.
4. Complete the biometric environment configuration and encryption key provisioning.
5. Run `./start-dev.sh` from the project root.
6. Open the web application by pressing `w` in the Expo terminal.
7. Create the initial administrator account if using a fresh database.
8. Configure instructor accounts, courses, and student enrollments.
9. Open the student application on a compatible mobile device.
10. Grant camera and precise location permissions.
11. Complete student facial enrollment.
12. Start an attendance session from the instructor dashboard.
13. Complete geofence and biometric attendance verification.
14. Verify the student's attendance record on the instructor dashboard.
15. Test classroom exit and re-entry detection.
16. End the attendance session.
17. Review attendance history, manual overrides, and CSV export functionality.

All evaluation procedures can be performed using locally hosted application services without requiring access to the original development servers.

### Biometric Security Evaluation

The following additional procedures can be used to evaluate biometric security and retention functionality using a dedicated demonstration database:

1. Complete biometric enrollment for a test student.
2. Attempt to enroll the same biometric identity under another student account.
3. Verify that duplicate biometric enrollment is rejected.
4. Sign in as the root administrator.
5. Open the Biometric Data Management interface.
6. Review the number of enrolled biometric profiles and configured retention deadline.
7. Verify that deletion is unavailable before the retention deadline.
8. End any active attendance sessions.
9. Stop the backend and configure an expired retention deadline for the dedicated demonstration environment.
10. Restart the application using the existing biometric generation.
11. Open the Biometric Data Management interface.
12. Initiate biometric deletion and confirm using the provisioned administrator authenticator.
13. Verify that the enrolled biometric profiles have been removed.
14. Verify that biometric attendance check-in using the deleted profiles is unavailable.
15. Verify that historical attendance records remain accessible.

Biometric deletion is destructive and should only be evaluated using a dedicated demonstration environment with authorized test biometric profiles.

A new biometric generation and encryption key must be provisioned before beginning another biometric retention period.

---

# Team

-   **Sorel Agbogla** -- Team Lead / Backend & Database
-   **Andrew Kim** -- UI/UX / Interface Design
-   **Andres Moreira** -- Geofence / Backend Integration
-   **Shayan Karki** -- Biometric Recognition / Backend Integration

> See [`CONTRIBUTIONS.md`](./CONTRIBUTIONS.md) for detailed individual contributions. 

---


## Known Limitations & Future Improvements

GeoFace is a functional academic attendance verification system. Additional development and validation would be necessary before institutional deployment.

Current limitations and potential improvements include:

- Indoor GPS accuracy limitations, particularly in multi-floor buildings and adjacent classrooms.
- Potential integration of Bluetooth Low Energy beacons or wireless access points to improve indoor location accuracy.
- Dependence on mobile device location permissions and network connectivity.
- Foreground location verification limitations imposed by mobile operating systems.
- Support for one active attendance session at a time within the current backend implementation.
- Expanded support for concurrent attendance sessions.
- Additional validation of periocular biometric recognition.
- Expanded administrative functionality, including password resets and system log viewing.
- Automated biometric data retention and deletion policies.
- Automated biometric generation and retention period management.
- Institutional encryption key management and administrator authenticator recovery procedures.
- Expanded automated testing and performance benchmarking.
- Production-level security, scalability, and database infrastructure.
- Potential Canvas API integration following institutional authorization.

---

# Disclaimer

This system is an academic prototype developed as part of the University
of North Texas Capstone program. It is not intended for production
deployment without additional security, privacy, compliance,
scalability, and institutional review.