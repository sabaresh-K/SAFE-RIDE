# SafeRide — Hackathon Presentation & Live Demo Script

*(Use this script while walking judges through **http://127.0.0.1:8000**.)*

---

## 1. 45-Second Elevator Pitch (Opening Hook)

> "Good morning judges. In 2024, India's MoRTH Road Accident Report showed that **46.2%** of road deaths were two-wheeler riders and **20.6%** were pedestrians—meaning over **two-thirds** of fatalities are unprotected road users, and **66.1%** of victims are young adults aged 18 to 45.
>
> **SafeRide** is a full-stack ML and computer-vision prototype built for Western Tamil Nadu—**Coimbatore, Pollachi, Tiruppur, and Salem**—that solves this across three loops:
> 1. **Predicts** high-risk corridors by time, lighting, weather, and junction proximity.
> 2. **Warns** riders and pedestrians in real time along their route in **English and Tamil**.
> 3. **Detects** traffic violations from camera footage and turns them into prioritized engineering actions on a live operations dashboard."

---

## 2. Full 3-Minute Live Walkthrough

### Scene 1 — Risk Map & Live Predictor (`http://127.0.0.1:8000/`) [0:00 – 0:55]

**On Screen:** Point to the hero KPI strip (`46.2%`, `20.6%`, `66.1%`) and the 3D corridor telemetry deck, then pan to the Leaflet map.

> **Say:**
> "Right on the home screen, you see why this matters. Below that, we're looking at **28 real road corridors** across Coimbatore, Pollachi, Tiruppur, and Salem.
>
> Each circle is scored live by our trained **GradientBoostingClassifier**—trained on 5,000 synthetic corridor records that we explicitly label as synthetic prototype data. Let's change the time from **08:00 PM** to **02:00 PM** *(change Hour dropdown to 02:00 PM)*—watch the risk colors dynamically shift from red to green and amber as daylight improves visibility.
>
> Let's switch back to **08:00 PM** and click a red hotspot like **L&T Bypass – Neelambur** *(click circle on map)*. Our model gives it a score out of 100 and explains the **top 3 contributing factors** in plain English—unlit roadway at night, high-speed highway traffic, and junction proximity.
>
> Now watch what happens when I toggle **Two-Wheeler** to **Pedestrian** *(click Pedestrian in header)* and switch the language to **தமிழ்** *(click தமிழ் in header)*. The risk score updates for pedestrian exposure, and every alert translates into Tamil so local riders and walkers actually understand the warning in real time."

*(Switch back to **EN** before moving to Scene 2.)*

---

### Scene 2 — Route Check & Live Ride Simulation (`http://127.0.0.1:8000/route.html`) [0:55 – 1:45]

**On Screen:** Click **Route Check** in the top navigation bar.

> **Say:**
> "Before someone leaves home, they can check their exact route. You can click any two points on the map or pick a corridor preset like **Coimbatore: Gandhipuram to L&T Bypass Neelambur**.
>
> Behind the scenes, FastAPI queries **OSRM** for the real road geometry—with an automatic straight-line fallback if offline—and scans every hotspot within **300 meters** of the route. It gives you a **Trip Safety Score** out of 100, **3 mode-specific safety tips**, and cards for every danger zone along the road.
>
> Now let's test real-time alerting by clicking **Simulate Ride** *(click Simulate Ride button)*. As the blue rider marker moves along the corridor, the moment it enters a 300-meter hotspot zone, the telemetry HUD pops forward in red with a live hotspot alert—giving riders or pedestrians a warning before they enter the junction."

---

### Scene 3 — AI Traffic Violation Detection (`http://127.0.0.1:8000/detect.html`) [1:45 – 2:30]

**On Screen:** Click **Violation AI**, select `data/sample_traffic.jpg`, and click **Analyze Footage**.

> **Say:**
> "Prevention also needs enforcement. Here on **Violation AI**, traffic operators can upload a road photo or a short video clip up to 30 seconds.
>
> We run **YOLOv8n** to detect motorcycles and people, and associate riders to each motorcycle using bounding-box overlap. Whenever **3 or more people** share one bike, it flags **Triple Riding**.
>
> We're also completely transparent about AI limits: COCO YOLOv8n doesn't have a native helmet class. So if custom fine-tuned weights exist at `models/helmet.pt`, SafeRide uses them; otherwise it runs a head-region heuristic clearly labeled **'demo estimate'**. Every analyzed image or video automatically logs its violation counts into our **SQLite** database."

---

### Scene 4 — Authority Operations Dashboard (`http://127.0.0.1:8000/dashboard.html`) [2:30 – 3:00]

**On Screen:** Click **Dashboard** in the top navigation bar.

> **Say:**
> "Finally, those logged violations flow directly into the **Authority Action Dashboard**. Notice the **Violations Logged** card reflects our live SQLite counts.
>
> Below that, our **24-Hour Network Risk Profile**—built with pure 3D CSS `div` bars and zero external chart libraries—shows peak risk during late-night and unlit evening hours. And our **Top 10 Riskiest Junctions** pair each high-risk spot with a concrete intervention—such as **adding street lights**, **installing pedestrian crossings**, **speed breakers**, **night patrols**, or **reflective signage**—so local teams know exactly where to act first.
>
> Thank you—we're happy to take questions."

---

## 3. Judge Q&A Cheat Sheet

- **Q: Why is the dataset synthetic, and how do you plug in real data?**
  > "Geo-coded FIR crash coordinates aren't bundled in public reports, so `generate_data.py` builds 5,000 realistic Tamil Nadu records around actual corridors with stochastic noise (`74.2%` test accuracy—not artificially 100%). Replacing `data/accidents.csv` with anonymized real crash records requires zero code changes—just re-run `python backend/ml/train.py`."
- **Q: How accurate is the helmet detector?**
  > "YOLOv8n COCO reliably detects `motorcycle` and `person` for triple riding. Because COCO lacks a helmet class, we intentionally label our fallback head-region check `demo estimate`, and built automatic plug-and-play support for fine-tuned Roboflow/Kaggle weights at `models/helmet.pt`."
- **Q: What happens if OSRM or internet connectivity drops on rural highways?**
  > "If `router.project-osrm.org` times out or fails, `/route-risk` automatically falls back to an interpolated straight-line corridor and still flags every nearby hotspot within ~300 m."
- **Q: Why pure HTML, CSS, and Vanilla JS instead of React or Tailwind?**
  > "Zero build step, lightweight bundle size for mobile users on low-bandwidth connections, and fast single-command serving directly from FastAPI (`uvicorn backend.main:app --reload`)."
