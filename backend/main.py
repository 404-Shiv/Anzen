"""
ANZEN — FastAPI Application
============================
Main entry point for the backend server.

Handles:
- Application lifespan (startup/shutdown of camera, pipeline, database)
- MJPEG video streaming endpoint
- CORS configuration for React frontend
- Route registration
"""

import cv2
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from backend import database
from backend.pipeline import Pipeline
import backend.pipeline as pipeline_module
from backend.routes import health, inspections, analytics, settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ============================================================
# Application Lifespan (startup / shutdown)
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages the application lifecycle:
    - On startup: initialize database, start camera and processing pipeline
    - On shutdown: stop pipeline and release camera resources
    """
    logger.info("=" * 60)
    logger.info("ANZEN — PPE Compliance Monitoring System")
    logger.info("=" * 60)

    # --- Startup ---
    # 1. Initialize database (create tables if needed)
    await database.init_db()
    logger.info("Database initialized")

    # 2. Start the video processing pipeline
    pipe = Pipeline()
    pipeline_module.pipeline = pipe
    pipe.start()
    logger.info("Processing pipeline started")

    logger.info("=" * 60)
    logger.info("ANZEN is running. Open the React dashboard to monitor.")
    logger.info("=" * 60)

    yield  # Application runs here

    # --- Shutdown ---
    logger.info("Shutting down ANZEN...")
    pipe.stop()
    pipeline_module.pipeline = None
    logger.info("ANZEN shutdown complete")


# ============================================================
# FastAPI Application
# ============================================================

app = FastAPI(
    title="ANZEN",
    description="AI-Powered PPE Compliance & Workplace Safety Monitoring System",
    version="1.0.0",
    lifespan=lifespan,
)

# --- CORS Middleware ---
# Allow the React development server (typically on port 5173) to access the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",     # Vite dev server
        "http://localhost:3000",     # Alternative React port
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Register route modules ---
app.include_router(health.router)
app.include_router(inspections.router)
app.include_router(analytics.router)
app.include_router(settings.router)


# ============================================================
# MJPEG Video Streaming Endpoint
# ============================================================

def generate_mjpeg_frames():
    """
    Generator that yields JPEG-encoded frames in MJPEG multipart format.

    This is consumed by the browser's <img> tag:
        <img src="http://localhost:8000/api/video-feed" />

    The multipart/x-mixed-replace content type causes the browser to
    continuously replace the image with the next frame, creating a
    live video effect.
    """
    import time

    while True:
        pipe = pipeline_module.pipeline
        if pipe is None:
            time.sleep(0.1)
            continue

        frame = pipe.get_annotated_frame()

        if frame is None:
            time.sleep(0.05)
            continue

        # Encode the frame as JPEG
        ret, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])

        if not ret:
            continue

        # Yield in MJPEG multipart format
        frame_bytes = buffer.tobytes()
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )

        # Control frame rate (~20 FPS for streaming)
        time.sleep(0.05)


@app.get("/api/video-feed")
async def video_feed():
    """
    MJPEG video stream endpoint.
    Returns annotated frames with bounding boxes and status overlays.
    """
    return StreamingResponse(
        generate_mjpeg_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


# ============================================================
# Run with: uvicorn backend.main:app --reload
# ============================================================

if __name__ == "__main__":
    import uvicorn
    from backend.config import settings

    uvicorn.run(
        "backend.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )
