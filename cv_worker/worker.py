"""
worker.py — CV Worker entry point.

Usage:
  python -m cv_worker.worker --source 0 --zone ZONE-A
  python -m cv_worker.worker --source path/to/video.mp4 --zone ZONE-B
  python -m cv_worker.worker --source "rtsp://192.168.1.10/stream" --zone ZONE-C

The worker detects people in each frame and pushes
{ zone, count, timestamp } JSON into Redis crowd:queue.
"""
import argparse
import json
import logging
import multiprocessing
import os
import sys
import time
from datetime import datetime, timezone

import redis as _redis

# Allow running as `python -m cv_worker.worker` from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cv_worker.camera   import CameraCapture
from cv_worker.detector import detect_frame_with_annotated

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("cv_worker")

# ── defaults (override via env or CLI) ──────────────────────
REDIS_HOST  = os.getenv("REDIS_HOST",  "127.0.0.1")
REDIS_PORT  = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB    = int(os.getenv("REDIS_DB",   "0"))
QUEUE_KEY   = "crowd:queue"
DISPLAY     = os.getenv("CV_DISPLAY", "false").lower() == "true"


def run_worker(source, zone: str, fps_limit: int = 5, display: bool = False):
    """Run inference loop for one camera/zone."""
    r = _redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB,
                     decode_responses=True)

    try:
        r.ping()
        log.info(f"[{zone}] Redis connected.")
    except Exception as e:
        log.error(f"[{zone}] Cannot connect to Redis: {e}")
        return

    cam = CameraCapture(source=source, fps_limit=fps_limit)
    log.info(f"[{zone}] Worker started. Source={source}, FPS limit={fps_limit}")

    try:
        import cv2
        for frame in cam.frames():
            count, annotated = detect_frame_with_annotated(frame)

            payload = json.dumps({
                "zone":      zone,
                "count":     count,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            r.rpush(QUEUE_KEY, payload)
            log.info(f"[{zone}] People detected: {count}")

            if display:
                cv2.imshow(f"Crowd Monitor — {zone}", annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    log.info(f"[{zone}] Display quit.")
                    break

    except KeyboardInterrupt:
        log.info(f"[{zone}] Interrupted.")
    finally:
        cam.release()
        if display:
            import cv2
            cv2.destroyAllWindows()


# ── Multi-camera launcher ────────────────────────────────────

def launch_multi(camera_configs: list):
    """
    camera_configs: list of dicts with keys: source, zone, fps_limit
    Each camera runs in its own Process.
    """
    processes = []
    for cfg in camera_configs:
        p = multiprocessing.Process(
            target=run_worker,
            kwargs={
                "source":    cfg["source"],
                "zone":      cfg["zone"],
                "fps_limit": cfg.get("fps_limit", 5),
                "display":   cfg.get("display", False),
            },
            daemon=True,
        )
        p.start()
        processes.append(p)
        log.info(f"Started worker PID={p.pid} for zone={cfg['zone']}")

    try:
        for p in processes:
            p.join()
    except KeyboardInterrupt:
        log.info("Shutting down all workers.")
        for p in processes:
            p.terminate()


# ── CLI ──────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Crowd CV Worker")
    parser.add_argument("--source",    default="0",      help="Camera source (index, RTSP URL, or video path)")
    parser.add_argument("--zone",      default="ZONE-A", help="Zone identifier")
    parser.add_argument("--fps",       type=int, default=5, help="Max frames per second to process")
    parser.add_argument("--display",   action="store_true",  help="Show annotated video window")
    parser.add_argument("--multi",     action="store_true",  help="Launch demo multi-camera setup")
    args = parser.parse_args()

    if args.multi:
        # Demo: 2 cameras on the same source
        launch_multi([
            {"source": int(args.source) if args.source.isdigit() else args.source,
             "zone": "ZONE-A", "fps_limit": args.fps},
            {"source": int(args.source) if args.source.isdigit() else args.source,
             "zone": "ZONE-B", "fps_limit": args.fps},
        ])
    else:
        src = int(args.source) if args.source.isdigit() else args.source
        run_worker(source=src, zone=args.zone, fps_limit=args.fps, display=args.display)
