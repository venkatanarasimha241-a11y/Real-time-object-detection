<div align="center">

<!-- Project Emblem Logo -->
<img src="https://res.cloudinary.com/yuvxajzx/image/upload/v1796555500/AI_Surveillance_Detection_Emblem.png" width="110" alt="AI Surveillance Detection Emblem" />

<!-- Animated 3D-Wave Gradient Hero Banner -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:2563eb,45:0ea5e9,100:10b981&height=225&section=header&text=Deep%20Learning-Based%20Intelligent%20Camera%20System&fontSize=28&fontColor=ffffff&animation=fadeIn&fontAlignY=36&desc=Real-Time%20Face%20%2B%20Object%20Detection%20%E2%80%A2%20Department%20Routing%20%E2%80%A2%20Firebase%20Cloud&descAlignY=57&descSize=15" width="100%" alt="Hero Banner" />

<!-- Animated Typing Subtitle -->
<a href="https://github.com/venkatanarasimha241-a11y/Real-time-object-detection">
  <img src="https://readme-typing-svg.demolab.com?font=Inter&weight=700&size=20&duration=3000&pause=900&color=2563EB&center=true&vCenter=true&width=820&lines=Real-Time+Face+Detection+%26+Recognition+(YuNet+CNN+%2B+SFace+CNN);Fast+Everyday+Object+Detection+(YOLOv4-tiny+%2B+OpenCV+DNN);5+Interactive+Dashboard+Charts+%2B+Advanced+Multi-Criteria+Filters;Duplicate+Registration+Guard+%26+Live+Firebase+Firestore+Sync" alt="Animated Typing Summary" />
</a>

<br/>

<!-- Colorful 3D-Style Tech Badges -->
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.13%20DNN-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![YOLO](https://img.shields.io/badge/YOLO-v4--tiny-FF6F00?style=for-the-badge&logo=yolo&logoColor=white)
![React](https://img.shields.io/badge/React-18%20UI-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Firebase](https://img.shields.io/badge/Firebase-Firestore%20%26%20Storage-FFCA28?style=for-the-badge&logo=firebase&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)

<br/><br/>

<!-- 3D Animated Architecture Graphic -->
<img src="docs/assets/hero-3d-pipeline.svg" alt="3D Animated AI Pipeline" width="98%" />

</div>

---

# Deep Learning-Based Intelligent Camera System for Real-Time Detection and Monitoring

## 1. Project Summary

**Deep Learning-Based Intelligent Camera System for Real-Time Detection and Monitoring** is a modern, full-stack, browser-compatible smart campus security and monitoring platform. It works directly with any laptop/desktop webcam (and supports future RTSP/IP CCTV cameras) to:

- **Verify Authorized Students & Faculty** using pretrained **YuNet CNN** face detection and **SFace Deep CNN** 128-D embeddings via **OpenCV DNN**.
- **Detect Everyday Objects in Real Time** (`Book`, `Cell Phone`, `Laptop`, `Backpack`, `Bottle`, `Cup`, `Chair`, plus optional open-vocabulary items like `Pen`, `Pencil`, `Cloth`) using **YOLOv4-tiny** + **OpenCV**.
- **Route Events Dynamically by Department** (`CSE`, `ECE`, `EEE`, `MECH`, `CIVIL`, or custom departments) to department-scoped dashboards.
- **Protect Privacy & Prevent Duplicates** by blocking duplicate College ID, Email, Phone Number, and Biometric Face enrollments (`409 Conflict`).
- **Trigger Human-Reviewed Security Alerts** labeled *"Unrecognized / Not Verified"* or *"Pending Verification"* in **Cloud Firestore & Firebase Storage**.

<div align="center">
  <img src="docs/assets/ui-dashboard-preview.svg" alt="Bright Daylight UI & 3D Dashboard Preview" width="98%" />
</div>

---

## 2. Problem Statement

Colleges and institutions face four major challenges with conventional campus surveillance:

1. **Manual Monitoring Bottlenecks**: Security staff cannot visually recognize thousands of students and faculty at every entrance in real time.
2. **Zero Department-Wise Insights**: Department Heads (HODs) have no live visibility into student/faculty arrivals or department-level alerts.
3. **Hardware Lock-In**: Traditional solutions require expensive dedicated camera servers before a working demo can even run.
4. **Data & Duplicate Risks**: Uncontrolled registration flows allow duplicate entries or expose sensitive facial data without audit trails.

---

## 3. Solution

Our solution combines **Deep Learning (CNN + YOLO)**, **OpenCV**, **FastAPI**, **React + TypeScript**, and **Firebase** into a clean, modular **5-layer architecture**:

```mermaid
flowchart LR
    A["Browser Webcam / IP Camera"] --> B["FastAPI Frame Pipeline"]
    B --> C["YuNet CNN Face Detector"]
    B --> D["YOLOv4-tiny + OpenCV Object Detector"]
    C --> E["SFace CNN 128-D Embedding"]
    E --> F{"Conservative Threshold Match"}
    F -->|"Verified"| G["Department Lookup & Event"]
    F -->|"Unrecognized / Borderline"| H["Security Alert (Pending Review)"]
    G --> I["Firebase Firestore & Storage"]
    H --> I
    D --> J["Live Bounding Box & Object Names UI"]
    I --> K["5-Chart Light UI Dashboard + Filters"]
```

### Key Features Implemented
- **Bright, Colorful Daylight UI/UX**: Zero dark backgrounds — crisp white cards, colorful KPI accents, **5 interactive Recharts visualizations**, and **Advanced Multi-Criteria Filters** (Department, Camera, Status, Date Range, Search).
- **Duplicate-Proof Person Registration**: Captures College ID, Full Name, **Email**, **Phone Number**, Role, Department, and webcam/uploaded face photos while blocking duplicate IDs, emails, phones, and faces.
- **Role-Based Access Control (RBAC)**: Strict permissions for `SUPER_ADMIN`, `DEPARTMENT_ADMIN` (isolated to own department), and `SECURITY_OFFICER`.
- **Real-Time Webcam + Analyze Now**: Queued manual frame analysis and live bounding-box overlays for both people and objects.

---

## 4. Project Requirements

| Layer | Technologies & Versions |
| :--- | :--- |
| **Backend & Auth** | Python `3.10–3.12`, FastAPI, Uvicorn, Pydantic, PyJWT, Argon2-cffi |
| **AI & Computer Vision** | OpenCV `4.13+` (`cv2.dnn`, `FaceDetectorYN`, `FaceRecognizerSF`), YuNet CNN, SFace CNN, YOLOv4-tiny, NumPy |
| **Frontend UI** | React `18`, TypeScript `5.7`, Vite `6`, React Router, Recharts, Lucide React |
| **Database & Storage** | Google Firebase (Cloud Firestore + Firebase Storage) + In-Memory Dev Mode |
| **Hardware** | Standard laptop/desktop with a webcam and internet connection |

---

## 5. How to Download, Clone, and Fork

### Option A: Download ZIP (Fastest for Beginners)
1. Open `https://github.com/venkatanarasimha241-a11y/Real-time-object-detection`
2. Click the green **`<> Code`** button → **`Download ZIP`**.
3. Extract the ZIP folder and open it in VS Code or PowerShell.

### Option B: Clone via Git
```bash
git clone https://github.com/venkatanarasimha241-a11y/Real-time-object-detection.git
cd Real-time-object-detection
```

### Option C: Fork to Your Own GitHub Account
1. Click **`Fork`** at the top-right corner of the GitHub page.
2. Clone **your fork** locally:
   ```bash
   git clone https://github.com/<your-username>/Real-time-object-detection.git
   cd Real-time-object-detection
   ```
3. Customize, commit, and open a Pull Request whenever you want to contribute back.

---

## 6. Quick Start (Run Locally)

<details open>
<summary><b>Step-by-Step Setup Commands (Click to Expand/Collapse)</b></summary>

1. **Create `.env` from `.env.example`**:
   ```bash
   cp .env.example .env
   ```
   *(Default `DATA_BACKEND=auto` runs immediately in local dev mode. To connect Firebase, place your key at `credentials/firebase-adminsdk.json` and set `DATA_BACKEND=firebase` — see [docs/firebase-setup.md](docs/firebase-setup.md).)*

2. **Install Python dependencies & download AI models**:
   ```bash
   pip install -r requirements.txt
   python scripts/download_models.py
   ```

3. **Start the Backend Server**:
   ```bash
   python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
   ```

4. **Start the Frontend Web App**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open `http://localhost:5173` and use the quick-fill demo login buttons (`Super Admin`, `CSE Admin`, `Security Officer`).

5. **Run Automated Tests**:
   ```bash
   pytest backend/tests -v
   ```

</details>

---

## 7. Uses & Applications

- **Smart College Campuses**: Automated gate verification, department-wise attendance/arrival analytics, and unrecognized visitor alerts.
- **Laboratories & Libraries**: Real-time monitoring of campus assets (`Laptop`, `Book`, `Backpack`, `Cell Phone`) alongside authorized student access.
- **Enterprise & Research Offices**: Role-scoped employee verification with full audit trails (`logs/audit.log`).
- **Examination Halls & Hostels**: Identity verification with conservative human-in-the-loop review.

---

## 8. Conclusion

This project proves that combining **Deep Learning (YuNet CNN, SFace CNN, YOLOv4-tiny)**, **OpenCV**, **FastAPI**, **React + TypeScript**, and **Firebase** delivers a fast, accurate, privacy-conscious, and visually polished real-time monitoring system that runs on standard laptop hardware and scales smoothly to cloud deployments.

---

<div align="center">

**Docs**: [Architecture](docs/architecture.md) • [API Reference](docs/api.md) • [Firebase Setup](docs/firebase-setup.md) • [Testing](docs/testing.md) • [Deployment](docs/deployment.md)

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:10b981,50:0ea5e9,100:2563eb&height=90&section=footer" width="100%" alt="Footer Wave" />

</div>
