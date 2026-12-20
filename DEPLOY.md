# Deploying SafeRide

SafeRide runs as a single container/process serving both the **FastAPI + ML/YOLOv8n backend** and the **HTML/CSS/JS frontend** on the same port.

> **Memory Note:** Because SafeRide loads PyTorch, Ultralytics YOLOv8n, OpenCV, and scikit-learn together, choose a host with **at least 1–2 GB RAM** (512 MB free-tier containers can run out of memory when `/detect-violations` runs YOLOv8n).

---

## Option 1: Hugging Face Spaces (Recommended — Free 16 GB RAM)

1. Go to **https://huggingface.co/new-space**.
2. Enter Space name (e.g., `saferide`), select **Docker** as the Space SDK (**Blank** template), and create the Space.
3. In the Space's **Settings → Variables**, add `PORT` = `7860` (or add `app_port: 8000` to the Space `README.md` metadata).
4. Push this repository (`https://github.com/sabaresh-K/SAFE-RIDE.git`) or upload `Dockerfile`, `requirements.txt`, `backend/`, `frontend/`, `data/`, and `models/` to the Space repo.
5. Once built, your live SafeRide app opens automatically at `https://<your-username>-saferide.hf.space`.

---

## Option 2: Railway (One-Click from GitHub)

1. Go to **https://railway.app/new** → **Deploy from GitHub repo**.
2. Select **`sabaresh-K/SAFE-RIDE`**.
3. Railway automatically detects `Dockerfile` (and injects `PORT`).
4. Click **Settings → Networking → Generate Domain** to get your public HTTPS URL.

---

## Option 3: Render (Docker Blueprint)

1. Go to **https://dashboard.render.com/select-repo?type=blueprint** (or **New → Web Service**).
2. Connect **`sabaresh-K/SAFE-RIDE`**.
3. Render detects `render.yaml` and `Dockerfile` (health check `/health`).
4. Select an instance type with **>= 2 GB RAM** (e.g., *Starter* or *Standard*) if you plan to run live YOLOv8n video/image inference.

---

## Option 4: Local Docker Build & Run

```bash
docker build -t saferide .
docker run -p 8000:8000 saferide
```

Open **http://127.0.0.1:8000**.
