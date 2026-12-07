# GeoFace (Attendance Verification Software using Facial Recognition and Geofencing) – User Manual
**Version:** 1.2
**Team Name:** Team 3 JetSet
**Date:** 12/01/2026
---
## 1. Introduction

Geoface is a mobile-based classroom attendance application that combines geofencing and facial recognition to verify student presence and identity. It is designed for students and instructors, allowing students to check in within a predefined classroom boundary while instructors manage attendance records and make corrections when necessary. The system provides a privacy-conscious attendance solution that operates independently of the Canvas database while maintaining a Canvas-aligned attendance model.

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
- Docker Desktop and WSL2
- Location permissions enabled on the system/browser

_
### Student
**Hardware**
- Android 13+ or iOS 16+
- Mobile device with GPS and camera support
- Active internet connection


**Software**
- Expo Go app
- Location permissions enabled
- Camera permissions enabled
- Active internet connection

_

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

**Step 5:** Open the folder named "unt-biometric-attendance-prototype-main" and open a command prompt or terminal from that folder.

**Step 6:** Type the following commands in the opened command prompt or terminal and press enter one at a time in that order.
```bash
cd react_demo/reactDemo
npm install
```

### Student
**Step 1:** Downlaod the Expo Go App from the App Store

---
## 4. Getting Started
### Instructor
**Step 1:** Open the folder named "unt-biometric-attendance-prototype-main" and locate the file named "start-dev.sh".

**Step 2:** Open a command prompt or terminal from that folder and Type the following commands in the opened command prompt or terminal and press enter one at a time in that order.
```bash
chmod +x start-dev.sh
./start-dev.sh
```

**Step 3:** The command prompt or terminal will display a QR code. Press the "w" key and it will open up a browser and open the login screen.

<img src="images/ExampleCode.png" width="600" height="auto">

**Step 4:** Login to your account with your proper credentials
### Student
**Step 1a:** If you have an Apple mobile Device, in a browser (like Safari), enter the full link that the instructor gives you that starts with the “http://” open the link.

**Step 1b:** If you have a non-Apple mobile device, in the Expo Go app, enter the full link that the instructor gives you that starts with the “exp://” under where it says “Enter URL” and press the “Connect” button into the Expo Go app.

**Step 2a:** If you are a student that has already enrolled, then simply login to your account with the proper credentials and skip the next steps.

**Step 2b:** If you are a student that has not enrolled, then press the Enroll Face link and enter your information Then press Sign Up

**Step 3:** Put your full name, ID number, UNT email, and a password to sign in and press the Sign Up button.

**Step 4:** It will ask for your permission to use the camera. Accept the permissions or you will not be able to login.

**Step 5:** The phone should open the camera and ask to put your face in the frame of the camera on screen. Place your face in the center of the screen and wait like that until it goes back to the login screen.

**Step 6:** Login with your new account.
---
## 5. Features & Functions
### Feature 1: Student Facial Recognition Verification and Data Registration
**Description:** This feature allows students to register their facial data and verify their identity during attendance check-in. Students enroll their facial information through the mobile application, which is later used to confirm their identity. Facial recognition is performed locally on the device without storing raw facial images.

**How to Use It:** 
1. Open the student application on a mobile device.
2. Select the student Enroll Face option.
3. Enter the required student registration information.
4. Proceed to the facial enrollment screen.
5. Position your face inside the camera frame and follow the instructions to register your facial data.
6. Once registration is completed, log into the student application.
7. When an instructor starts an attendance session, select the Check In button on the student dashboard.
8. Position your face within the camera frame to verify your identity.
9. Facial Verification is successful, followed by proceeding with the geofence check-in process.

<img src="images/Feat1img1.png" width="200" height="auto" alt="Step 5"> <img src="images/Feat1img2.png" width="200" height="auto" alt="Step 8">

### Feature 2: Geofence Verification
**Description:** Geofence verification confirms that a student is physically located within the designated attendance boundary before completing check-in. The instructor establishes a configurable geofence radius around the host device when creating an attendance session. Students must be within this boundary to complete the location verification process.

**How to Use It:** 
1. From the instructor dashboard, configure the geofence radius for the attendance session and start the session.
2. On the student device, log into the mobile application.
3. Select Check In from the student dashboard and complete the required facial recognition verification.
4. Move within the designated geofence boundary.
5. The application allows for checks when the student device is within the session's configured geofence.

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
**Description:** This feature automatically classifies student attendance as Present, Late, or Absent based on when students check in relative to the start of the attendance session. Students checking in within 15 minutes of the session starting are classified as Present, while students checking in after 15 minutes are classified as Late. Students who do not check in are classified as Absent.

**How to Use It:** 
1. Log into the instructor dashboard and start an attendance session.
2. Students checking in within 15 minutes of the session starting are classified as Present, while students checking in after 15 minutes are classified as Late. Students who do not check in are classified as Absent.
3. After the session is done, check the session that was just completed and it will display the appropriate statuses.
<img src="images/Feat4.png" width="auto" height="150" alt="Step 3">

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
**Description:** This feature periodically checks whether a student remains inside the designated geofence during an active attendance session. The system records timestamps when a student enters, exits, or re-enters the geofence. These timestamps are used to determine how long the student remained within the attendance boundary. The documented testing procedure uses a 10-minute wait to guarantee a periodic location check.

**How to Use It:** 
1. Open the instructor application through a desktop browser and login.
2. From the instructor dashboard, configure the geofence radius for the attendance session and start the session.
3. With a student device login and go through the checkin process to the session.
4. When a student leaves the geofence of the session, the system will record when that event happened and mark the student as leaving the session.
5. If the student comes back into the session, the system will record when the event happens and mark the student as reentering the session.
6. At the end of the session, the system will save the records and mark the total time the student was in the session which does not include the time that the student was outside of the geofence.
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
---
## 7. Contact Information
**Support Email:** 

AndresMoreira@my.unt.edu 

ShayanKarki@my.unt.edu 

SorelAgbogla@my.unt.edu 

AndrewKim13@my.unt.edu

**Project Repository:** 

https://github.com/GodEnki25/unt-biometric-attendance-prototype

