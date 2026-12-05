<div align="center">

<!-- Animated Gradient Banner -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:2563eb,50:0ea5e9,100:059669&height=210&section=header&text=Deep%20Learning-Based%20Intelligent%20Camera%20System&fontSize=30&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Real-Time%20Detection%20%E2%80%A2%20Department%20Routing%20%E2%80%A2%20Campus%20Security%20Monitoring&descAlignY=58&descSize=16" width="100%" alt="Banner" />

<!-- Animated Typing Subtitle -->
<a href="https://github.com/venkatanarasimha241-a11y/Real-time-object-detection">
  <img src="https://readme-typing-svg.demolab.com?font=Inter&weight=600&size=20&duration=3200&pause=900&color=2563EB&center=true&vCenter=true&width=780&lines=Real-Time+Face+Detection+%26+Identity+Verification+(YuNet+%2B+SFace);Fast+Everyday+Object+Detection+(YOLOv4-tiny+%2B+OpenCV+DNN);Department-Wise+Event+Routing+%26+Security+Alerts+via+Firebase;Built+with+FastAPI+%E2%80%A2+React+%E2%80%A2+TypeScript+%E2%80%A2+OpenCV+%E2%80%A2+Firebase" alt="Animated Typing Summary" />
</a>

<br/>

<!-- Colorful Tech Badges -->
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.13-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![YOLO](https://img.shields.io/badge/YOLO-v4--tiny-FF6F00?style=for-the-badge&logo=yolo&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Firebase](https://img.shields.io/badge/Firebase-Firestore%20%26%20Storage-FFCA28?style=for-the-badge&logo=firebase&logoColor=black)

</div>

---

# Deep Learning-Based Intelligent Camera System for Real-Time Detection and Monitoring

## 1. Project Summary

**Deep Learning-Based Intelligent Camera System for Real-Time Detection and Monitoring** is a full-stack, browser-compatible smart campus security and monitoring platform. It uses a laptop or desktop webcam (and supports future RTSP/IP CCTV cameras) to:

- **Detect & Verify Authorized Faces** using pretrained **YuNet CNN** and **SFace Deep CNN** models via **OpenCV DNN**.
- **Detect Everyday Campus Objects** (`Book`, `Cell Phone`, `Laptop`, `Backpack`, `Bottle`, `Cup`, `Chair`, etc., plus optional open-vocabulary items like `Pen`, `Pencil`, `Cloth`) in real time using **YOLOv4-tiny** + **OpenCV**.
- **Route Verified Events by Department** (`CSE`, `ECE`, `EEE`, `MECH`, `CIVIL`, or custom departments) to dedicated Department Dashboards.
- **Flag Unrecognized Visitors Safely** as *"Unrecognized / Not Verified"* or *"Pending Verification"* and notify Security Officers for human review.
- **Persist Everything in Cloud Firestore & Firebase Storage** with Role-Based Access Control (`SUPER_ADMIN`, `DEPARTMENT_ADMIN`, `SECURITY_OFFICER`).

---

## 2. Problem Statement

Traditional college campus monitoring systems face several real-world challenges:

1. **Manual & Reactive Security**: Security personnel cannot manually identify thousands of students and staff across multiple gates and academic blocks in real time.
2. **No Department-Level Visibility**: Department Heads (HODs) lack automated, department-scoped insights into student/faculty arrivals and block activity.
3. **Expensive Proprietary Hardware**: Many solutions require specialized NVR/CCTV appliances before even testing or demonstrating the system.
4. **Duplicate & Insecure Biometric Handling**: Poorly designed tools allow duplicate registrations, leak sensitive data, or label unknown visitors with harsh/inaccurate terminology.

---

## 3. Solution

Our system solves these problems with a clean, modular **5-layer full-stack architecture**:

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
    I --> K["Admin / Department / Security Dashboards"]
```

### Key Highlights of Our Solution
- **Zero Extra Hardware Required**: Works directly in Chrome/Edge over `localhost` or `HTTPS` using your laptop webcam.
- **Duplicate Registration Guard**: Automatically blocks duplicate **College ID**, **Email**, **Phone Number**, and **Duplicate Biometric Face** enrollments (`409 Conflict`).
- **Bright, Realistic Light UI/UX**: Clean, colorful daylight dashboard with **5 interactive Recharts visualizations** and **Advanced Multi-Criteria Filters** (Department, Camera, Status, Date Range, Search).
- **Privacy by Design**: Facial embeddings are never returned by directory APIs, enrollment requires explicit consent, and all critical actions are written to structured JSON audit logs (`logs/audit.log`).

---

## 4. Project Requirements

### Software & Runtime
| Requirement | Version / Details |
| :--- | :--- |
| **Python** | `3.10 – 3.12` (tested on `3.12`) |
| **Node.js & npm** | `Node 20+` & `npm 10+` |
| **Backend Libraries** | FastAPI, Uvicorn, Pydantic, PyJWT, Argon2-cffi, OpenCV (`4.13+`), NumPy, Firebase Admin SDK |
| **Frontend Libraries** | React 18, TypeScript, Vite, React Router, Recharts, Lucide React |
| **Database** | Google Firebase (Cloud Firestore + Firebase Storage) — *or built-in In-Memory Dev Mode* |

### Hardware
- A standard laptop/desktop with a working webcam (for live camera & photo capture) and internet connection.

---

## 5. How to Download, Clone, and Fork

### Option A: Download as ZIP (Easiest for Beginners)
1. Open the GitHub repository: `https://github.com/venkatanarasimha241-a11y/Real-time-object-detection`
2. Click the green **`<> Code`** button → **`Download ZIP`**.
3. Extract the ZIP folder on your computer and open it in VS Code or Terminal.

### Option B: Clone via Git (Recommended)
```bash
git clone https://github.com/venkatanarasimha241-a11y/Real-time-object-detection.git
cd Real-time-object-detection
```

### Option C: Fork to Your Own GitHub Account (To Customize or Contribute)
1. Click the **`Fork`** button at the top-right corner of the repository page on GitHub.
2. This creates your own copy under `https://github.com/<your-username>/Real-time-object-detection`.
3. Clone **your fork** locally:
   ```bash
   git clone https://github.com/<your-username>/Real-time-object-detection.git
   cd Real-time-object-detection
   ```
4. Make your changes, commit, and push to your fork, then open a **Pull Request** if you want to contribute back.

---

## 6. Quick Start (Run Locally)

### 1. Configure Environment
```bash
cp .env.example .env
```
*(By default, `DATA_BACKEND=auto` runs immediately in local development mode. To connect Firebase, place your service-account JSON at `credentials/firebase-adminsdk.json` and set `DATA_BACKEND=firebase` in `.env`. See [docs/firebase-setup.md](docs/firebase-setup.md).)*

### 2. Start Backend (FastAPI + OpenCV + CNN + YOLO)
```bash
pip install -r requirements.txt
python scripts/download_models.py
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Start Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open **`http://localhost:5173`** (or the port shown in terminal) and sign in with any quick-fill demo button on `/login`:
- **Super Admin**: `admin@campus.edu` / `Admin@123`
- **CSE Department Admin**: `cse.admin@campus.edu` / `Dept@123`
- **Security Officer**: `security@campus.edu` / `Security@123`

### 4. Run Automated Tests
```bash
pytest backend/tests -v
```

---

## 7. Uses & Real-World Applications

- **College & University Campuses**: Automated gate verification, department-wise entry analytics, and unknown visitor alerts.
- **Academic Laboratories & Libraries**: Monitoring equipment/object presence alongside authorized student/faculty access.
- **Corporate & R&D Offices**: Role-based employee verification and reception alert triage.
- **Smart Hostels & Exam Halls**: Verifying authorized residents/students with human-in-the-loop security review.

---

## 8. Conclusion

This project demonstrates how modern **Deep Learning (YuNet CNN, SFace CNN, YOLOv4-tiny)**, **Computer Vision (OpenCV)**, **Scalable Cloud Databases (Firebase Firestore & Storage)**, and **Clean Full-Stack Engineering (FastAPI + React + TypeScript)** can work together on everyday hardware to create a practical, privacy-aware, real-time intelligent camera monitoring system.

---

<div align="center">

**Documentation**: [Architecture](docs/architecture.md) • [API Reference](docs/api.md) • [Firebase Setup](docs/firebase-setup.md) • [Testing](docs/testing.md) • [Deployment](docs/deployment.md)

</div>
