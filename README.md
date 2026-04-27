# CrowdWatch — Smart Crowd Management System

A full-stack, real-time crowd management platform built with **YOLOv8**, **Flask**, **Redis**, **MySQL**, and a **WebSocket-powered dashboard**.

---

## 📁 Project Structure

```
crowd management/
├── backend/               Flask API + services
│   ├── app.py
│   ├── config.py
│   ├── extensions.py
│   ├── models.py
│   ├── routes/            REST endpoints
│   └── services/          Business logic
├── cv_worker/             YOLOv8 + OpenCV pipeline
│   ├── detector.py
│   ├── camera.py
│   └── worker.py
├── dashboard/             Control room UI
│   ├── index.html
│   ├── css/style.css
│   └── js/
├── database/schema.sql    MySQL schema
├── docker-compose.yml     MySQL + Redis
├── run.py                 Backend entry point
└── .env.example
```

---

## 🚀 Quick Start

### 1. Start MySQL + Redis (Docker)

```bash
docker-compose up -d
```

Or install MySQL 8 and Redis 7 manually and use `.env.example` config.

### 2. Install backend dependencies

```bash
cd "d:\crowd management"
pip install -r backend/requirements.txt
```

### 3. Copy and configure environment

```bash
copy .env.example backend\.env
# Edit backend\.env with your DB / Redis credentials
```

### 4. Start the Flask backend

```bash
python run.py
```

API is available at `http://localhost:5000`

### 5. Open the dashboard

Open `dashboard/index.html` in your browser (no server needed — it's pure HTML/JS).

For full WebSocket support serve it via:
```bash
# Python built-in server from the dashboard folder:
python -m http.server 8080 --directory dashboard
# Then open http://localhost:8080
```

### 6. Start the CV Worker (camera / video)

```bash
pip install -r cv_worker/requirements.txt

# Webcam (index 0):
python -m cv_worker.worker --source 0 --zone ZONE-A --display

# Video file:
python -m cv_worker.worker --source "test_video.mp4" --zone ZONE-B

# RTSP IP camera:
python -m cv_worker.worker --source "rtsp://192.168.1.10/stream" --zone ZONE-C

# Multi-camera (2 workers simultaneously):
python -m cv_worker.worker --source 0 --multi
```

> **First run**: YOLOv8 will auto-download `yolov8n.pt` (~6 MB). If no camera/GPU is available, it runs in **mock mode** (random counts) automatically.

---

## 🎮 Demo Without Camera

1. Start the backend (`python run.py`)
2. Open the dashboard → click **"Start Simulation"** in the sidebar
3. This pushes random crowd counts every 2 s to all zones

Or push counts manually via curl:
```bash
curl -X POST http://localhost:5000/api/crowd/push \
  -H "Content-Type: application/json" \
  -d '{"zone":"ZONE-A","count":45}'
```

---

## 🎟️ QR Code Testing

Seed QR codes (loaded automatically from `schema.sql`):

| Name        | QR Code        | Valid |
|-------------|----------------|-------|
| Alice Sharma| QR-ALICE-001   | ✅ Yes |
| Bob Verma   | QR-BOB-002     | ✅ Yes |
| Dave Singh  | QR-DAVE-004    | ❌ No  |
| (unknown)   | QR-FAKE-999    | ❌ N/A |

Scan via API:
```bash
curl -X POST http://localhost:5000/api/qr/scan \
  -H "Content-Type: application/json" \
  -d '{"qr_code":"QR-ALICE-001","gate_id":"GATE-A"}'
```

---

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST   | `/api/qr/scan` | Validate QR and log entry |
| GET    | `/api/qr/entries` | Paginated entry log |
| GET    | `/api/crowd/live` | Live counts per zone |
| GET    | `/api/crowd/history` | Time-series data |
| POST   | `/api/crowd/push` | Push count (testing) |
| GET    | `/api/alerts/` | List unresolved alerts |
| POST   | `/api/alerts/resolve/<id>` | Resolve an alert |
| POST   | `/api/alerts/create` | Create manual alert |
| GET    | `/api/dashboard/stats` | Summary stats |
| GET    | `/api/dashboard/health` | Health check |

---

## 🔔 Alert System

Alerts are fired automatically when:
- Zone count > 90% of threshold → `overcrowd` alert
- Same QR scanned within 60 s → `fraud` alert
- Emergency triggered manually → `emergency` alert

All alerts:
1. Saved to MySQL `alerts` table
2. Pushed to dashboard in real-time via WebSocket
3. Logged to console (SMS/email stubs ready — fill `.env` with credentials)

---

## 🏗️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Video | YOLOv8n (ultralytics) + OpenCV |
| Queue | Redis 7 |
| API   | Flask 3 + Flask-SocketIO |
| DB    | MySQL 8 + SQLAlchemy |
| UI    | HTML/CSS/JS + Chart.js + Socket.IO |
| Infra | Docker Compose |

---

## 🔐 Security Notes

- Change `SECRET_KEY` in `.env` for production
- Encrypted QR codes: replace plain `qr_code` field with HMAC-signed tokens
- Add Nginx + HTTPS for public deployments
- Add JWT authentication for dashboard in production

---

## 📈 Scaling Plan

```
Current (College): Single server, 1 camera, SQLite-capable
Next (Event):      Docker Compose, 4 cameras, Redis + MySQL
Production:        Kubernetes, Kafka (replace Redis queue), LSTM prediction
```
