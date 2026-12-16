# ANZEN — AI-Powered PPE Compliance & Workplace Safety Monitoring System

<div align="center">

**Real-time computer-vision PPE checkpoint system**

*A worker stands in front of a webcam. The system detects whether they're wearing all mandatory PPE (helmet, vest, mask) and determines compliance.*

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green?logo=fastapi)
![React](https://img.shields.io/badge/React-19+-cyan?logo=react)
![YOLO](https://img.shields.io/badge/YOLO-Ultralytics-purple)

</div>

---

## Table of Contents

- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Adding the YOLO PPE Model](#adding-the-yolo-ppe-model)
- [Running the Application](#running-the-application)
- [API Endpoints](#api-endpoints)
- [Database Schema](#database-schema)
- [How It Works](#how-it-works)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)

---

## Architecture

```
┌──────────────┐
│   Webcam     │
└──────┬───────┘
       │ cv2.VideoCapture
       ▼
┌──────────────┐
│  Video Frame │
└──────┬───────┘
       │ YOLO model.predict()
       ▼
┌──────────────┐
│  Detections  │──► Bounding Boxes + Confidence Scores
└──────┬───────┘
       │
       ▼
┌──────────────┐     ┌──────────────────┐
│  Compliance  │────►│ Temporal Validator│
│   Engine     │     │ (rolling window) │
└──────┬───────┘     └────────┬─────────┘
       │                      │
       ▼                      ▼
┌──────────────┐     ┌──────────────────┐
│  Inspection  │────►│   SQLite DB      │
│  Session     │     │  (one record     │
│  Manager     │     │   per worker)    │
└──────┬───────┘     └──────────────────┘
       │
       ▼
┌──────────────┐     ┌──────────────────┐
│  FastAPI     │────►│  React Dashboard │
│  Backend     │     │  (Vite + Tailwind│
│  + MJPEG     │     │   + Recharts)    │
└──────────────┘     └──────────────────┘
```

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| **AI / CV** | Ultralytics YOLO, OpenCV |
| **Backend** | Python 3.10+, FastAPI, uvicorn |
| **Database** | SQLite (via aiosqlite) |
| **Frontend** | React 19, Vite, Tailwind CSS v4, Recharts |
| **Config** | Pydantic Settings, python-dotenv |

---

## Project Structure

```
ANZEN/
├── backend/
│   ├── main.py              # FastAPI app, MJPEG stream, lifespan
│   ├── config.py             # Settings (env + runtime JSON)
│   ├── database.py           # SQLite async operations
│   ├── schemas.py            # Pydantic request/response models
│   ├── pipeline.py           # Video processing orchestrator
│   ├── camera/
│   │   └── camera.py         # OpenCV VideoCapture wrapper
│   ├── detection/
│   │   ├── detector.py       # YOLO PPE detection
│   │   ├── compliance.py     # PPE compliance logic
│   │   ├── temporal.py       # Temporal validation (rolling window)
│   │   └── session.py        # Inspection session state machine
│   ├── routes/
│   │   ├── health.py         # GET /health
│   │   ├── inspections.py    # GET /api/status, inspections, violations
│   │   ├── analytics.py      # GET /api/analytics
│   │   └── settings.py       # GET/PUT /api/config
│   └── tests/
│       ├── test_compliance.py
│       ├── test_temporal.py
│       └── test_analytics.py
├── frontend/                  # React + Vite + Tailwind CSS
│   └── src/
│       ├── App.jsx            # Root with routing
│       ├── api/client.js      # Axios API client
│       ├── components/
│       │   └── Sidebar.jsx    # Navigation sidebar
│       └── pages/
│           ├── LiveMonitor.jsx
│           ├── Analytics.jsx
│           ├── Violations.jsx
│           └── Settings.jsx
├── models/                    # Place best.pt here
├── snapshots/                 # Violation snapshots (auto-created)
├── data/                      # SQLite database (auto-created)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Installation

### Prerequisites

- **Python 3.10+** — [python.org](https://www.python.org/downloads/)
- **Node.js 18+** — [nodejs.org](https://nodejs.org/)
- **Webcam** (built-in or USB)
- **A trained YOLO PPE model** (see [Adding the YOLO PPE Model](#adding-the-yolo-ppe-model))

### 1. Clone the Repository

```bash
git clone <repository-url>
cd ANZEN
```

### 2. Backend Setup

```bash
# Create and activate a virtual environment
python -m venv venv

# Windows:
venv\Scripts\activate

# macOS/Linux:
# source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd frontend
npm install
cd ..
```

### 4. Environment Configuration

```bash
# Copy the example environment file
copy .env.example .env

# Edit .env if needed (defaults are fine for most setups)
```

---

## Adding the YOLO PPE Model

**⚠️ This is required for PPE detection to work.**

The application needs a custom-trained YOLO model that can detect PPE items.

### Required Model Classes

Your model should detect these classes (exact names can vary, see mapping below):

| Required | Possible Model Labels |
|----------|----------------------|
| `person` | `person`, `worker` |
| `helmet` | `helmet`, `hardhat`, `hard-hat`, `safety_helmet`, `head` |
| `vest` | `vest`, `safety_vest`, `safety-vest`, `jacket` |
| `mask` | `mask`, `face_mask`, `face-mask`, `facemask` |

### Placing the Model

```bash
# Place your trained model weights here:
models/best.pt
```

### Class Name Mapping

The application automatically maps common PPE model label variants to standardized names. You can customize this mapping in `backend/config.py` → `class_name_map`.

### Training Your Own Model

You can train a YOLO PPE model using:
1. [Roboflow PPE datasets](https://universe.roboflow.com/search?q=ppe)
2. Train with Ultralytics:
   ```python
   from ultralytics import YOLO
   model = YOLO('yolov8n.pt')  # Start from pretrained
   model.train(data='ppe_dataset.yaml', epochs=50)
   # Copy runs/detect/train/weights/best.pt to models/best.pt
   ```

### Without a Model

If no model is present, the application will start but show:
- "PPE model not loaded" in the dashboard
- No detections will be made
- The camera feed will still display

---

## Running the Application

### Start the Backend

```bash
# From the project root (with venv activated):
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

The backend will:
- Initialize the SQLite database
- Open the webcam
- Load the YOLO model (if present)
- Start the video processing pipeline
- Serve the API at `http://localhost:8000`

### Start the Frontend

```bash
# In a separate terminal:
cd frontend
npm run dev
```

The dashboard will be available at `http://localhost:5173`

### Quick Start (Both)

Terminal 1:
```bash
# Backend
venv\Scripts\activate
uvicorn backend.main:app --reload
```

Terminal 2:
```bash
# Frontend
cd frontend
npm run dev
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | System health (model, camera status) |
| `GET` | `/api/status` | Current live detection status |
| `GET` | `/api/video-feed` | MJPEG video stream |
| `GET` | `/api/inspections` | All inspection records (paginated) |
| `GET` | `/api/violations` | Non-compliant records (filterable) |
| `GET` | `/api/analytics` | Aggregated statistics |
| `GET` | `/api/config` | Current configuration |
| `PUT` | `/api/config` | Update configuration |

### Testing the API

```bash
# Health check
curl http://localhost:8000/health

# Live status
curl http://localhost:8000/api/status

# Analytics
curl http://localhost:8000/api/analytics

# Update settings
curl -X PUT http://localhost:8000/api/config \
  -H "Content-Type: application/json" \
  -d '{"confidence_threshold": 0.6}'
```

### Interactive API Docs

FastAPI provides auto-generated documentation:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## Database Schema

### `inspections` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Auto-increment primary key |
| `timestamp` | TEXT | ISO 8601 timestamp |
| `status` | TEXT | `COMPLIANT` or `NON_COMPLIANT` |
| `helmet_detected` | INTEGER | 0 or 1 |
| `vest_detected` | INTEGER | 0 or 1 |
| `mask_detected` | INTEGER | 0 or 1 |
| `missing_ppe` | TEXT | JSON array of missing items |
| `helmet_confidence` | REAL | 0.0 to 1.0 |
| `vest_confidence` | REAL | 0.0 to 1.0 |
| `mask_confidence` | REAL | 0.0 to 1.0 |
| `snapshot_path` | TEXT | Path to violation snapshot image |

Database file: `data/anzen.db`

---

## How It Works

### Detection Pipeline

1. **Camera Module** (`camera.py`) — Captures frames from the webcam in a background thread
2. **PPE Detector** (`detector.py`) — Runs YOLO inference on each frame, returns detections with class name, confidence, and bounding box
3. **Compliance Engine** (`compliance.py`) — Checks single-person constraint, evaluates which PPE items are detected/missing
4. **Temporal Validator** (`temporal.py`) — Smooths flickering detections using a rolling window
5. **Session Manager** (`session.py`) — State machine (IDLE → ANALYZING → DECIDED) that creates one DB record per worker visit

### Key Design Decisions

- **Temporal validation** prevents false alerts from single-frame detection failures
- **Session-based inspections** prevent flooding the database with per-frame records
- **MJPEG streaming** is simple and universally supported by browsers
- **Configurable class mapping** supports different YOLO model label conventions

---

## Testing

```bash
# Run all tests
cd ANZEN
python -m pytest backend/tests/ -v

# Run specific test files
python -m pytest backend/tests/test_compliance.py -v
python -m pytest backend/tests/test_temporal.py -v
python -m pytest backend/tests/test_analytics.py -v
```

---

## Troubleshooting

### Camera not working

- **Check**: Is another application using the camera? (Zoom, Teams, etc.)
- **Check**: Camera permissions in Windows Settings → Privacy → Camera
- **Try**: Change `CAMERA_SOURCE` in `.env` to `1` if you have multiple cameras

### "PPE model not found"

- Place your trained YOLO model at `models/best.pt`
- The path is configurable via `MODEL_PATH` in `.env`

### Frontend can't connect to backend

- Ensure the backend is running on port 8000
- The Vite dev server proxies `/api` requests to `localhost:8000`
- Check CORS settings if using different ports

### Detections are flickering

- Increase `TEMPORAL_WINDOW` (default: 5 frames)
- Adjust `CONFIDENCE_THRESHOLD` (default: 0.50)

### "ModuleNotFoundError"

- Ensure your virtual environment is activated
- Run `pip install -r requirements.txt` again

---

## Known Limitations

1. **Requires a custom-trained PPE model** — Standard COCO YOLO models don't detect all PPE classes
2. **Single-camera support** — MVP processes one camera source
3. **No user authentication** — The dashboard is open access
4. **No SMS/email alerts** — Violations are shown on the dashboard only
5. **Software-only compliance** — No physical door/gate control
6. **SQLite** — Not suitable for high-concurrency production use

---

## Future Improvements

- [ ] Multi-camera support with RTSP streams
- [ ] Worker identification (face recognition or badge scanning)
- [ ] Physical access control integration (door locks, turnstiles)
- [ ] Email/SMS violation alerts
- [ ] PostgreSQL for production deployment
- [ ] User authentication and role-based access
- [ ] Shift-based analytics and reporting
- [ ] Model hot-reloading without restart
- [ ] Docker containerization
- [ ] ONNX/TensorRT model optimization for edge deployment

---

## License

This project is built for educational and interview demonstration purposes...............

---

<div align="center">
<strong>ANZEN</strong> — 安全 — Safety
</div>
