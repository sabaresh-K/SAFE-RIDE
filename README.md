# SafeRide — Protecting Two-Wheeler Riders & Pedestrians (Tamil Nadu Prototype)

> **Honest Prototype Disclosure:** The crash-risk dataset (`data/accidents.csv`) is **synthetically generated** (5,000 rows modeled around Coimbatore, Pollachi, Tiruppur, and Salem road corridors) because real geo-coded iRAD/CCTNS police FIR coordinates are not publicly bundled. Additionally, when `models/helmet.pt` is absent, the helmet check uses a head-region computer-vision heuristic explicitly labeled **`demo estimate`** in both the API and UI.

---

## Problem Statement

According to the **MoRTH Road Accident Report 2024** (India):
- **46.2%** of road fatalities were **two-wheeler occupants**.
- **20.6%** of road fatalities were **pedestrians** (together over two-thirds of all deaths).
- **66.1%** of victims were aged **18–45 years**.

**SafeRide** is an end-to-end prototype focused on **Coimbatore, Pollachi, Tiruppur, and Salem** that:
1. **Predicts** where and when two-wheeler riders and pedestrians face the highest crash severity using a trained `GradientBoostingClassifier`.
2. **Warns** road users in real time along planned routes (OSRM routing + 300 m hotspot proximity alerts in **English and Tamil**).
3. **Detects** traffic violations (triple riding & helmet demo estimate) from uploaded photos or short videos (<= 30s) using **YOLOv8n** + OpenCV.
4. **Empowers** authorities with a `div`-based dashboard ranking the top 10 riskiest junctions, a 24-hour risk profile, and actionable engineering/enforcement recommendations.

---

## Tech Stack

- **Backend**: Python 3.11, FastAPI, Uvicorn, Pydantic v2, `python-multipart`, SQLAlchemy 2.x + SQLite
- **Machine Learning**: `scikit-learn` (`GradientBoostingClassifier`), `pandas`, `numpy`, `joblib`
- **Computer Vision**: Ultralytics `YOLOv8n` (COCO weights) + `opencv-python-headless`
- **Frontend**: HTML5, plain CSS (`frontend/style.css`), vanilla JavaScript (`frontend/app.js`, `frontend/i18n.js`), Leaflet.js (CDN) + OpenStreetMap tiles, OSRM public routing API (`router.project-osrm.org`) with automatic straight-line fallback
- **Strict UI Architecture**: Zero CSS frameworks (no Tailwind/Bootstrap), zero JS frameworks (no React/Vue), zero chart libraries, and zero `<table>` elements (all lists, ranked rows, badges, and the 24-hour risk bar chart are built from plain `<div>` elements).

---

## Setup & Exact Run Commands

Open a terminal inside `saferide/`:

```bash
# 1. Create and activate a Python 3.11 virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Or with uv:
# uv venv --python 3.11 .venv
# .\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate synthetic data (if data/accidents.csv is missing) and train the ML model
python backend/ml/train.py

# 4. Start the FastAPI server (serves API + frontend at http://127.0.0.1:8000)
uvicorn backend.main:app --reload
```

Then open **http://127.0.0.1:8000** in your browser.

---

## API Endpoints

- `GET /health` — Server, SQLite hotspot count, and model status
- `POST /predict-risk` — Returns `risk_score` (0–100), `risk_level`, `factors` (top 3 plain-English reasons), and mode-specific `alert_message`
- `GET /hotspots` — Returns 28 Tamil Nadu hotspots scored dynamically by hour, weather, and user mode (`two_wheeler` / `pedestrian`)
- `POST /route-risk` — Queries OSRM (with straight-line fallback), returns route polyline, hotspots within ~300 m, Trip Safety Score (0–100), and 3 safety tips
- `POST /detect-violations` — Analyzes an uploaded image or short video (<= 30s), returns annotated base64 frames + JSON counts, and persists violations to SQLite
- `GET /dashboard-stats` — Returns Top 10 riskiest junctions, 24 hourly risk scores, SQLite violation totals, and recommended actions

---

## 3-Minute Hackathon Demo Script

1. **0:00 – 0:40 | Problem & Risk Map (`/`)**
   - Point to the MoRTH 2024 KPI cards (`46.2%`, `20.6%`, `66.1%`) and the synthetic-data disclosure banner.
   - Filter by **Coimbatore** / **Pollachi** / **Tiruppur** / **Salem** and switch the Hour selector between `02:00 PM` and `08:00 PM` to show hotspots shifting dynamically from green (`Low`) to orange (`Medium`) and red (`High`).
   - Click a hotspot (e.g., *L&T Bypass - Neelambur*) and toggle **Two-Wheeler ↔ Pedestrian** and **EN ↔ தமிழ்** to demonstrate mode-specific bilingual alerts.

2. **0:40 – 1:40 | Route Check & Ride Simulator (`/route.html`)**
   - Select the preset *Coimbatore: Gandhipuram → L&T Bypass Neelambur* (or click Start & End on the map).
   - Point out the OSRM road route, **Trip Safety Score**, 3 mode-specific tips, and the flagged hotspots within 300 m.
   - Click **Simulate Ride** — watch the live rider marker advance and trigger the red **LIVE HOTSPOT ALERT** banner in English or Tamil as it enters a hotspot radius.

3. **1:40 – 2:25 | AI Violation Detection (`/detect.html`)**
   - Upload `data/sample_traffic.jpg` (or a <= 30s MP4 clip per `data/README_VIDEO.md`) and click **Analyze Footage**.
   - Show the detected motorcycles, riders, **Triple Riding** alert, and **No Helmet (`demo estimate`)** bounding boxes, explaining how `models/helmet.pt` upgrades the heuristic.

4. **2:25 – 3:00 | Authority Action Dashboard (`/dashboard.html`)**
   - Open the Dashboard to show live SQLite-backed **Violations Logged** updated from the upload, the **24-Hour Network Risk Profile** bar chart, and the **Top 10 Riskiest Junctions** paired with concrete interventions (*add street lights*, *install pedestrian crossing*, *speed breaker*, *night patrol*, *reflective signage*).

---

## Screenshots & UI Walkthrough

| Screen | URL | What It Shows |
| :--- | :--- | :--- |
| **Risk Map & Predictor** | `http://127.0.0.1:8000/` | MoRTH 2024 hero KPIs, 28 colored Leaflet hotspot circles, mode/language toggles, and live ML point risk predictor |
| **Route Check & Simulator** | `http://127.0.0.1:8000/route.html` | OSRM route polyline, Trip Safety Score (0–100), 300 m hotspot cards, and animated Simulate Ride alert banner |
| **Violation AI** | `http://127.0.0.1:8000/detect.html` | Image/video upload, YOLOv8n bounding boxes, triple-riding detection, and `demo estimate` helmet check |
| **Authority Dashboard** | `http://127.0.0.1:8000/dashboard.html` | Plain `div` KPI cards, 24-bar hourly risk chart, and Top 10 riskiest junctions with recommended actions |

*(Note: During live browser verification, screenshots are captured into the workspace test artifacts; add exported `.png` screenshots into a `docs/` folder if submitting a static pitch deck.)*

---

## Upgrading Helmet Detection (`models/helmet.pt`)

YOLOv8n COCO (`yolov8n.pt`) includes `person` and `motorcycle` classes, but **no helmet class**. By default, `backend/cv/detect.py` runs:
1. `models/helmet.pt` if present.
2. Otherwise, a head-region heuristic on the top ~26% of each associated rider's bounding box, clearly labeled `demo estimate`.

To train and plug in a production helmet detector:
1. Download a public helmet dataset from **Roboflow Universe** (e.g., *Helmet Detection* / *Two-Wheeler Helmet*) or **Kaggle** (*Bike Helmet Detection*) in YOLOv8 format (`with_helmet`, `without_helmet`).
2. Fine-tune YOLOv8n:
   ```bash
   yolo detect train model=yolov8n.pt data=helmet_dataset/data.yaml epochs=40 imgsz=640
   ```
3. Copy `runs/detect/train/weights/best.pt` to `saferide/models/helmet.pt` and restart Uvicorn.

---

## Limitations and Future Work

1. **Real Accident & Telemetry Data Integration**: Replace synthetic `data/accidents.csv` with anonymized Tamil Nadu Police **iRAD / eDAR** crash records, road-geometry audits, and live IMD weather feeds.
2. **Better Helmet & Number-Plate Recognition**: Deploy fine-tuned `models/helmet.pt` plus ANPR (Automatic Number Plate Recognition) at Smart City CCTV feeds in Coimbatore, Tiruppur, and Salem.
3. **Live GPS & Voice Alerts**: Package the rider/pedestrian mode as a progressive web app or mobile client with continuous GPS tracking and Tamil/English voice alerts via Bluetooth helmet headsets.
4. **Offline Mode**: Cache regional vector tiles, quantized ML models, and local OSRM/Valhalla road graphs for rural Pollachi and highway blackspots with weak cellular connectivity.
5. **Traffic Police & Highways Partnership**: Connect the Authority Dashboard to municipal lighting maintenance tickets and District Road Safety Committee (DRSC) audit workflows.
