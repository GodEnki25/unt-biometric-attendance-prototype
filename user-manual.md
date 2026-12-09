
# GeoFace (Attendance Verification Software using Facial Recognition and Geofencing) – User Manual
**Version:** 1.4
**Team Name:** Team 3 JetSet
**Date:** 12/08/2026
---
## 1. Introduction

Geoface is a mobile-based classroom attendance application that combines geofencing and facial recognition to verify student presence and identity. It is designed for students and instructors, allowing students to check in within a predefined classroom boundary while instructors manage attendance records and make corrections when necessary. The system provides a privacy-conscious attendance solution that operates independently of the Canvas database while maintaining a Canvas-aligned attendance model. Administrators manage user accounts, course assignments, and student enrollments.

The system also provides encrypted biometric template storage, duplicate biometric enrollment prevention, and controlled biometric retention and deletion through the administrator dashboard.

---
## 2. System Requirements


### Instructor
**Hardware**
- Windows 11 or macOS desktop computer
- Internet-connected desktop machine

**Software**
- Python 3.12
- Node.js with npm
- Chromium or Firefox desktop browser
- Docker Desktop with WSL2 integration (Windows) or Docker with Docker Compose (macOS)
- Location permissions enabled on the system/browser
- Curl

---
### Admin
**Hardware**
- Windows 11 or macOS desktop computer
- Internet-connected desktop machine

**Software**
- Access to the project folder and a Bash terminal for initial administrator setup
- Same software that the Instructor needs
- Compatible authenticator application for root administrator biometric deletion

---
### Student
**Hardware**
- Android 13+ or iOS 16+
- Mobile device with GPS and camera support
- Active internet connection


**Software**
- Compatible Expo Go app or development build
- Precise location permissions enabled
- Camera permissions enabled
- Active internet connection

---
## 3. Installation Guide


### Instructor
**Step 0:** Make sure you have the software programs listed in the System Requirements installed.

**Step 1:** Go to the link https://github.com/GodEnki25/unt-biometric-attendance-prototype and click on the Button that says "<> Code"

<img src=images/GHCodeButton.png>

**Step 2:** Click on the button that says "Download ZIP" and download and save the file it gives you. It should be named "unt-biometric-attendance-prototype-main.zip"

<img src=images/ZipLink.png>

**Step 3a:** On Windows 11, Right Click on the file and press the button that says "Extract All..." and a folder named "unt-biometric-attendance-prototype-main" should be created

**Step 3b:** On Mac, Double Click on the file and a folder named "unt-biometric-attendance-prototype-main" should be created

**Step 4:** Open Docker Desktop to start it.

**Step 5:** Open the folder named "unt-biometric-attendance-prototype-main" and open a Bash terminal from that folder. Windows users should use their WSL2 terminal.

**Step 6:** Type the following commands in the opened terminal and press enter one at a time in that order.

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ..
cd react_demo/reactDemo
npm install
cd ../..
```

**Step 7:** Open the file `react_demo/reactDemo/constants/api.ts` and replace the configured mobile IP address with the LAN IPv4 address of the computer hosting the FastAPI backend.

The student device must be able to communicate with the backend computer over the local network. Additional network configuration may be required when using WSL2.

Refer to the Physical Device Testing section in the [README](./README.md) for additional instructions.

**Step 8:** Follow the Biometric Security Configuration section in the [README](./README.md) to configure the biometric environment variables, initialize the database if necessary, and provision the biometric encryption key before starting the application.

Biometric enrollment and verification require a configured biometric generation, encryption key, and retention deadline. The environment variables must be available in the terminal used to start the application.

### Admin
**Step 1:** Follow the Instructor installation steps to download the project, install its dependencies, and initialize the application database.

**Step 2:** Open a separate Bash terminal from the project root and activate the Python virtual environment:
```bash
source backend/.venv/bin/activate
```

**Step 3:** Run the following command to create the initial root administrator. Enter an administrator email and password when prompted:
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

**Step 4:** Open the application in a desktop browser and sign in through the administrator login interface using the credentials created.

**Step 5:** To enable secure biometric deletion, follow the Configure the Root Administrator Authenticator section in the [README](./README.md). The backend must be stopped during authenticator provisioning.

The authenticator application generates time-based verification codes required when the root administrator initiates biometric deletion. The authenticator secret must remain private and must not be shared or included in the project repository.

### Student
**Step 1:** Downlaod the Expo Go App from the App Store

---
## 4. Getting Started
### Instructor
**Step 1:** Open the folder named "unt-biometric-attendance-prototype-main" and locate the file named "start-dev.sh".

Before starting the application, ensure the biometric environment variables are configured in the current terminal. Refer to the Biometric Security Configuration section in the [README](./README.md).

**Step 2:** Open a command prompt or terminal from that folder and Type the following commands in the opened command prompt or terminal and press enter one at a time in that order.
```bash
chmod +x start-dev.sh
./start-dev.sh
```

The startup script automatically starts Tile38, initializes a missing SQLite database, generates a local JWT secret if necessary, starts FastAPI, and launches Expo.

The startup script requires Python 3.12 and starts FastAPI using a single worker. Biometric encryption keys and administrator authenticator secrets must be provisioned separately.

For a fresh installation, follow the Initial Database & Account Setup section in the [README](./README.md) to create the initial administrator and configure instructor accounts, courses, and student enrollments.

**Step 3:** The command prompt or terminal will display a QR code. Press the "w" key and it will open up a browser and open the login screen.

<img src="images/ExampleCode.png" width="600" height="auto">

**Step 4:** Login to your account with your proper credentials
### Student
**Step 1a:** If you have an Apple mobile device, scan the QR code displayed in the Expo terminal using the device camera and open the application using a compatible Expo client.

**Step 1b:** If you have an Android mobile device, scan the QR code using the compatible Expo client.

The mobile device must be able to communicate with the computer hosting the backend and frontend services.

**Step 2a:** If you are a student that has already enrolled, then simply login to your account with the proper credentials and skip the next steps.

**Step 2b:** If you are a student that has not enrolled, then press the Enroll Face link and enter your information Then press Sign Up

**Step 3:** Put your full name, ID number, UNT email, and a password to sign in and press the Sign Up button.

**Step 4:** It will ask for your permission to use the camera. Accept the permissions or you will not be able to login.

**Step 5:** The phone should open the camera and ask to put your face in the frame of the camera on screen. Place your face in the center of the screen and wait like that until it goes back to the login screen.

**Step 6:** Login with your new account.

Student registration does not automatically enroll students into courses. An administrator must enroll the student into the appropriate course before the student can participate in its attendance sessions.

The system checks for duplicate biometric identities during facial enrollment. Students whose biometric identity is already registered under another account will not be able to complete duplicate biometric enrollment.

Students must complete biometric enrollment again when a new biometric retention period begins following the deletion of their previous biometric profiles.

### Admin
**Step 1:** Open the application in a desktop browser after the backend and frontend services have started.

**Step 2:** Sign in through the administrator login interface using the appropriate administrator credentials.

**Step 3:** From the administrator dashboard, select Manage Users to create and manage student, instructor, and administrator accounts.

**Step 4:** Select Manage Courses to create courses, assign instructors, and enroll students into their appropriate courses.

**Step 5:** If signed in as the root administrator, select Manage Biometrics to view biometric retention information and manage biometric deletion when available.

---
## 5. Features & Functions
### Feature 1: Student Facial Recognition Verification and Data Registration
**Description:** This feature allows students to register their facial data and verify their identity during attendance check-in. Students enroll their facial information through the mobile application, which is later used to confirm their identity. Facial recognition is performed by the backend using camera frames submitted by the mobile application. Facial templates are stored as AES-GCM encrypted binary embeddings within SQLite. Biometric encryption keys are stored separately from the database.

**How to Use It:** 
1. Open the student application on a mobile device.
2. Select the student Enroll Face option.
3. Enter the required student registration information.
4. Proceed to the facial enrollment screen.
5. Position your face inside the camera frame and follow the instructions to register your facial data.
6. Once registration is completed, log into the student application.
7. When an instructor starts an attendance session, select the Check In button on the student dashboard.
8. Complete geofence verification to confirm that you are within the classroom boundary.
9. Position your face within the camera frame and complete facial recognition and the displayed liveness verification challenges.

<img src="images/Feat1img1.png" width="200" height="auto" alt="Step 5"> <img src="images/Feat1img2.png" width="200" height="auto" alt="Step 8">

### Feature 2: Geofence Verification
**Description:** Geofence verification confirms that a student is physically located within the designated attendance boundary before completing check-in. The instructor establishes a configurable geofence radius around the host device when creating an attendance session. Students must be within this boundary to complete the location verification process.

The instructor may configure the geofence radius between 10 and 25 meters.

**How to Use It:** 
1. From the instructor dashboard, configure the geofence radius for the attendance session and start the session.
2. On the student device, log into the mobile application.
3. Select Check In from the student dashboard.
4. Move within the designated geofence boundary and complete location verification.
5. Once location verification succeeds, proceed with facial recognition and liveness verification.

<img src="images/Feat2img1.png" width="auto" height="150" alt="Step 1"> <img src="images/Feat2img2.png" width="200" height="auto" alt="Step 5">

### Feature 3: Instructor Access to Previous Attendance Records
**Description:** This feature allows instructors to access attendance records from previously completed sessions. Instructors can filter attendance records by course, date, and classroom to review student attendance information. Records are stored locally and can also be exported as CSV files.

**How to Use It:** 
1. Open the instructor application through a desktop browser and login.
2. From the instructor dashboard, locate the dropdown menus at the top of the page and select the appropriate course, date, and classroom.
3. The dashboard displays the attendance records matching the previous session that's been selected.
4. Select the Export to CSV option to get the records that should be shown in the dashboard.

<img src="images/Feat3.png" width="auto" height="150" alt="Step 2-3">

### Feature 4: Attendance Status Classification
**Description:** This feature maintains student attendance classifications as Present, Late, or Absent. Students who successfully complete attendance check-in are initially classified as Present, while students who do not check in are classified as Absent. Instructors may manually adjust attendance classifications when necessary.

**How to Use It:** 
1. Log into the instructor dashboard and start an attendance session.
2. 2. Students who successfully complete attendance verification are recorded as Present. Students who do not check in are classified as Absent. Instructors may manually adjust attendance classifications when necessary.
3. After the session is done, check the session that was just completed and it will display the appropriate statuses.
<img src="images/Feat4.PNG" width="auto" height="150" alt="Step 3">

### Feature 5: Instructor Manual Override
**Description:** This feature allows instructors to manually change a student's attendance status when a correction is necessary. Instructors can select a different attendance classification and provide a reason for the modification. Once saved, the updated status is reflected in the student's attendance record.

**How to Use It:** 
1. Open the instructor application through a desktop browser and login.
2. From the instructor dashboard, locate the dropdown menus at the top of the page and select the appropriate course, date, and classroom.
3. After choosing the appropriate class, click the override button next to the student you wish to override for that class.
4. In the list of students, click the status of the student that you wish to change/override which will take you to the override form.
5. Click the dropdown menu with the statuses to choose what status you want to override the current status with and input a reason if needed and click save changes.
6. The status of that student should have changed when viewing it from the dashboard.

<img src="images/Feat5img1.png" width="auto" height="350" alt="Step 3"> <img src="images/Feat5img2.png" width="auto" height="350" alt="Step 5">

### Feature 6: Geofence Checks
**Description:** This feature periodically verifies whether a student remains inside the designated geofence during an active attendance session. Location verification occurs approximately every 10 seconds following successful check-in. Three consecutive matching geofence results are required to confirm an exit or re-entry event. These timestamps are used to determine how long the student remained within the attendance boundary.

**How to Use It:** 
1. Open the instructor application through a desktop browser and login.
2. From the instructor dashboard, configure the geofence radius for the attendance session and start the session.
3. With a student device login and go through the checkin process to the session.
4. When a student leaves the geofence of the session, the system will record when that event happened and mark the student as leaving the session.
5. If the student comes back into the session, the system will record when the event happens and mark the student as reentering the session.
6. At the end of the session, the system will save the records and mark the total time the student was in the session which does not include the time that the student was outside of the geofence.


Location collection pauses when a student is confirmed outside the geofence and reaches a distance of at least 100 meters from the geofence center. An intentional location refresh may be required when returning. Periodic presence verification ends when the application detects that the attendance session has ended.

### Feature 7: Administrator User and Course Management
**Description:** This feature allows administrators to manage user accounts, courses, instructor assignments, and student enrollments through the administrator dashboard. Instructors and students are associated with courses through administrative assignments and enrollments.

**How to Use It:**
1. Open the administrator application through a desktop browser and login.
2. Select Manage Users from the administrator dashboard.
3. Create the necessary instructor and student accounts or manage existing user accounts.
4. Return to the administrator dashboard and select Manage Courses.
5. Create a course and enter the required course information.
6. Assign the appropriate instructor to the course.
7. Enroll the appropriate students into the course.
8. Save the changes and verify that the instructor and students can access their assigned course.

Administrators can also modify existing courses, manage user roles, activate or deactivate accounts, and remove students from courses. Elevated administrative operations are restricted according to the administrator's permissions.

### Feature 8: Duplicate Biometric Enrollment Prevention
**Description:** This feature helps prevent the same biometric identity from being registered under multiple student accounts. During facial enrollment, the backend compares the submitted biometric information against existing enrolled biometric profiles. If a duplicate biometric identity is detected, the enrollment is rejected.

**How to Use It:**
1. Open the student application on a mobile device.
2. Select the student Enroll Face option.
3. Enter the required student registration information.
4. Complete the facial enrollment process by following the displayed instructions.
5. If the submitted biometric identity is already registered under another student account, the application will reject the duplicate biometric enrollment.
6. If duplicate enrollment is detected unexpectedly, contact the administrator for assistance.

Duplicate biometric enrollment prevention is performed automatically during the enrollment process and does not require additional action from the student.

### Feature 9: Biometric Data Management and Secure Deletion
**Description:** This feature allows the root administrator to manage encrypted student biometric profiles and review the configured biometric retention period. Student biometric templates are protected using AES-GCM encryption, with encryption keys stored separately from the database. Biometric deletion is restricted until the configured retention deadline has been reached and requires confirmation using a valid administrator authenticator code.

**How to Use It:**
1. Open the administrator application through a desktop browser and login using the root administrator account.
2. Locate the Biometric Data Management card on the administrator dashboard.
3. Select Manage Biometrics to open the biometric data management interface.
4. Review the current retention period status, number of enrolled student profiles, and configured retention deadline.
5. If the retention period is still active, the deletion option will remain unavailable.
6. Once the retention deadline has been reached, select the available biometric deletion option.
7. Open the authenticator application configured for the root administrator account.
8. Enter the current authenticator verification code and confirm the deletion.
9. Verify that the enrolled student biometric profiles have been removed.

Biometric deletion removes the student biometric templates and the associated generation encryption key. Historical attendance records remain available to instructors for review and export.

Biometric deletion is not performed automatically when the retention deadline is reached. The root administrator must initiate and authorize the operation.

Following deletion, students cannot complete biometric attendance verification using their deleted biometric profiles. A new biometric generation and encryption key must be provisioned before students can complete biometric enrollment again.

Refer to the Biometric Security Configuration and Biometric Data Management sections in the [README](./README.md) for instructions on configuring a new biometric retention period.

Biometric deletion is a destructive operation and cannot be undone through the application. Only perform deletion when authorized and when the applicable retention deadline has been reached.

---
## 6. Troubleshooting examples
| Problems | Causes | Solutions|
|---------|----------------|----------|
| ./start-dev.sh does not work | Issue with expo not being properly installed | run `npm install` in the `react_demo/reactDemo` folder |
Student cannot connect to the application with the links | Not connected to the same network | Make sure that the student's mobile device is connected to the same network as the device that is running the session |
| Camera does not activate during facial enrollment or verification | Camera is missing permissions or disabled | Enable permissions or make sure the camera is working properly and is up to date
| Facial enrollment fails or gets stuck  | System cannot recognize the face clearly | Move to a brightly lit room where the camera can see your face clearly  |
| Instructor cannot start or create a new attendance session  | There is an active session already | End the session that is already active and start a new session  |
| Student is unable to check in while physically inside the geofence boundary.  | The devices settings may not be allowing for an accurate location | Allow location permissions for precise location and retry the check-in process. |
| Unable to sign in after a fresh installation | Initial accounts have not been created | Follow the Initial Database & Account Setup section in the root README |
| Startup script fails | Docker is not running | Start Docker before executing the startup script |
| Mobile application cannot reach the backend | Incorrect API IP address or network configuration | Verify the backend host's LAN IP address in constants/api.ts |
| Student cannot find their course | Student has not been enrolled | Contact the administrator to verify course enrollment |
| Startup script reports an incompatible Python version | Backend virtual environment is not using Python 3.12 | Follow the Backend Setup section in the root README |
| Biometric service is unavailable or returns HTTP 503 | Missing or invalid biometric configuration, unavailable encryption key, or legacy biometric records requiring migration | Follow the Biometric Security Configuration section in the root README |
| Biometric Data Management card is not available | User is not signed in as the root administrator or the biometric service is unavailable | Verify the administrator account permissions and biometric service configuration |
| Duplicate biometric enrollment is rejected | The biometric identity may already be registered under another student account | Use the existing account or contact the administrator for assistance |
| Biometric deletion is unavailable | The configured retention deadline has not been reached | Wait until the configured retention deadline has been reached |
| Authenticator verification code is rejected | The code is invalid, expired, previously used, or the authenticator is incorrectly configured | Verify the configured authenticator account and use a new valid verification code |
| Student cannot complete biometric verification after biometric deletion | The previous biometric profile has been deleted | Contact the administrator to confirm that a new biometric retention period has been configured and complete biometric enrollment again |
---
## 7. Contact Information
**Support Email:** 

AndresMoreira@my.unt.edu 

ShayanKarki@my.unt.edu 

SorelAgbogla@my.unt.edu 

AndrewKim13@my.unt.edu

**Project Repository:** 

https://github.com/GodEnki25/unt-biometric-attendance-prototype