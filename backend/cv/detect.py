"""YOLOv8n traffic violation detection (triple riding & helmet demo estimate)."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path
import tempfile
from typing import Any

import cv2
from fastapi import HTTPException
import numpy as np
from ultralytics import YOLO

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "models"
COCO_MODEL_PATH = MODELS_DIR / "yolov8n.pt"
HELMET_MODEL_PATH = MODELS_DIR / "helmet.pt"

COCO_PERSON_CLASS = 0
COCO_MOTORCYCLE_CLASS = 3

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
MAX_VIDEO_SECONDS = 32.0
MAX_SAMPLED_FRAMES = 12


@lru_cache(maxsize=1)
def _load_coco_model() -> YOLO:
    """Load YOLOv8n COCO weights, caching inside saferide/models/yolov8n.pt."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    return YOLO(str(COCO_MODEL_PATH))


@lru_cache(maxsize=1)
def _load_helmet_model() -> YOLO | None:
    """Load custom trained helmet model if models/helmet.pt exists."""
    if HELMET_MODEL_PATH.exists():
        return YOLO(str(HELMET_MODEL_PATH))
    return None


def _box_area(box: tuple[float, float, float, float]) -> float:
    return max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])


def _intersection_area(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def _associate_persons_to_motorcycles(
    motorcycles: list[tuple[float, float, float, float]],
    persons: list[tuple[float, float, float, float]],
) -> dict[int, list[int]]:
    """Map each motorcycle index to associated person indices using bounding-box overlap."""
    assignments: dict[int, list[int]] = {i: [] for i in range(len(motorcycles))}
    if not motorcycles or not persons:
        return assignments

    for p_idx, p_box in enumerate(persons):
        p_area = max(1.0, _box_area(p_box))
        p_cx = 0.5 * (p_box[0] + p_box[2])
        p_w = max(1.0, p_box[2] - p_box[0])

        best_mc = -1
        best_score = 0.0

        for mc_idx, mc_box in enumerate(motorcycles):
            mc_w = max(1.0, mc_box[2] - mc_box[0])
            mc_h = max(1.0, mc_box[3] - mc_box[1])
            mc_cx = 0.5 * (mc_box[0] + mc_box[2])

            # Expanded rider zone above and slightly around motorcycle bounding box
            rider_zone = (
                mc_box[0] - 0.25 * mc_w,
                mc_box[1] - 0.90 * mc_h,
                mc_box[2] + 0.25 * mc_w,
                mc_box[3] + 0.10 * mc_h,
            )
            direct_inter = _intersection_area(p_box, mc_box)
            zone_inter = _intersection_area(p_box, rider_zone)

            direct_ratio = direct_inter / p_area
            zone_ratio = zone_inter / p_area
            center_dist = abs(p_cx - mc_cx) / max(mc_w, p_w)

            if (direct_ratio > 0.06 or zone_ratio > 0.28) and center_dist <= 0.95:
                score = direct_ratio * 1.5 + zone_ratio - 0.15 * center_dist
                if score > best_score:
                    best_score = score
                    best_mc = mc_idx

        if best_mc >= 0:
            assignments[best_mc].append(p_idx)

    return assignments


def _head_region_no_helmet_heuristic(frame_bgr: np.ndarray, person_box: tuple[float, float, float, float]) -> bool:
    """Demo-estimate check on the top ~26% of a rider bounding box.

    YOLOv8n COCO has no helmet class. This heuristic inspects hair/skin vs smooth
    helmet shell cues in the head crop and is always labeled 'demo estimate'.
    """
    h_img, w_img = frame_bgr.shape[:2]
    x1 = max(0, int(person_box[0]))
    y1 = max(0, int(person_box[1]))
    x2 = min(w_img, int(person_box[2]))
    y2 = min(h_img, int(person_box[3]))

    box_h = y2 - y1
    box_w = x2 - x1
    if box_h < 24 or box_w < 14:
        return False

    head_y2 = min(y2, y1 + max(10, int(0.26 * box_h)))
    head_x1 = x1 + int(0.15 * box_w)
    head_x2 = x2 - int(0.15 * box_w)
    if head_x2 <= head_x1 or head_y2 <= y1:
        return False

    crop = frame_bgr[y1:head_y2, head_x1:head_x2]
    if crop.size == 0:
        return False

    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    # Dark low-saturation hair region + skin-tone HSV mask
    dark_hair = ((hsv[:, :, 2] < 65) & (hsv[:, :, 1] < 95)).mean()
    skin_mask = (
        (hsv[:, :, 0] <= 25)
        & (hsv[:, :, 1] >= 35)
        & (hsv[:, :, 1] <= 180)
        & (hsv[:, :, 2] >= 65)
    ).mean()

    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    # Helmets typically present a smoother rounded dome with lower high-frequency hair texture
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # Flag likely no-helmet when dark hair/skin dominates or head crop has high hair-like texture
    return bool((dark_hair + skin_mask * 1.2) > 0.42 or (dark_hair > 0.25 and lap_var > 220.0))


def _check_helmet_with_custom_model(
    helmet_model: YOLO, frame_bgr: np.ndarray, person_box: tuple[float, float, float, float]
) -> bool:
    """Use custom models/helmet.pt if available to detect missing helmet."""
    h_img, w_img = frame_bgr.shape[:2]
    x1 = max(0, int(person_box[0]))
    y1 = max(0, int(person_box[1]))
    x2 = min(w_img, int(person_box[2]))
    y2 = min(h_img, int(person_box[3]))
    pad_x = int(0.15 * (x2 - x1))
    pad_y = int(0.1 * (y2 - y1))
    crop = frame_bgr[max(0, y1 - pad_y):min(h_img, y1 + int(0.45 * (y2 - y1))), max(0, x1 - pad_x):min(w_img, x2 + pad_x)]
    if crop.size == 0:
        return False

    results = helmet_model.predict(crop, conf=0.35, verbose=False)
    for res in results:
        names = res.names or {}
        for box in res.boxes:
            cls_name = str(names.get(int(box.cls[0]), "")).lower()
            if "no" in cls_name or "without" in cls_name:
                return True
            if "helmet" in cls_name or "with" in cls_name:
                return False
    return False


def _analyze_frame(
    frame_bgr: np.ndarray,
    coco_model: YOLO,
    helmet_model: YOLO | None,
    frame_index: int,
    timestamp_sec: float,
) -> tuple[dict[str, Any], np.ndarray]:
    """Run detection on one BGR frame and return summary dict + annotated BGR frame."""
    annotated = frame_bgr.copy()
    results = coco_model.predict(frame_bgr, classes=[COCO_PERSON_CLASS, COCO_MOTORCYCLE_CLASS], conf=0.30, verbose=False)

    motorcycles: list[tuple[float, float, float, float]] = []
    persons: list[tuple[float, float, float, float]] = []

    for res in results:
        for box in res.boxes:
            cls_id = int(box.cls[0])
            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
            if cls_id == COCO_MOTORCYCLE_CLASS:
                motorcycles.append((x1, y1, x2, y2))
            elif cls_id == COCO_PERSON_CLASS:
                persons.append((x1, y1, x2, y2))

    assignments = _associate_persons_to_motorcycles(motorcycles, persons)

    triple_events = 0
    no_helmet_events = 0
    violation_types: list[str] = []
    helmet_label = "no_helmet" if helmet_model is not None else "no_helmet_demo_estimate"

    # Draw motorcycle boxes & check triple riding
    for mc_idx, mc_box in enumerate(motorcycles):
        riders = assignments.get(mc_idx, [])
        is_triple = len(riders) >= 3
        color = (0, 0, 239) if is_triple else (11, 158, 245)  # Red for violation, Amber otherwise (BGR)
        p1 = (int(mc_box[0]), int(mc_box[1]))
        p2 = (int(mc_box[2]), int(mc_box[3]))
        cv2.rectangle(annotated, p1, p2, color, 2)

        tag = f"Motorcycle ({len(riders)} rider{'s' if len(riders) != 1 else ''})"
        if is_triple:
            triple_events += 1
            if "triple_riding" not in violation_types:
                violation_types.append("triple_riding")
            tag = f"TRIPLE RIDING ({len(riders)} riders)"

        cv2.putText(
            annotated,
            tag,
            (p1[0], max(18, p1[1] - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2,
            cv2.LINE_AA,
        )

    # Check helmet status only for persons associated with a motorcycle
    associated_person_indices = {idx for rlist in assignments.values() for idx in rlist}
    for p_idx, p_box in enumerate(persons):
        p1 = (int(p_box[0]), int(p_box[1]))
        p2 = (int(p_box[2]), int(p_box[3]))
        if p_idx in associated_person_indices:
            if helmet_model is not None:
                missing_helmet = _check_helmet_with_custom_model(helmet_model, frame_bgr, p_box)
                status_text = "NO HELMET" if missing_helmet else "Helmet OK"
            else:
                missing_helmet = _head_region_no_helmet_heuristic(frame_bgr, p_box)
                status_text = "NO HELMET (demo estimate)" if missing_helmet else "Rider (demo estimate)"

            p_color = (0, 0, 239) if missing_helmet else (94, 197, 34)
            if missing_helmet:
                no_helmet_events += 1
                if helmet_label not in violation_types:
                    violation_types.append(helmet_label)
        else:
            p_color = (248, 189, 56)
            status_text = "Pedestrian/Person"

        cv2.rectangle(annotated, p1, p2, p_color, 2)
        cv2.putText(
            annotated,
            status_text,
            (p1[0], max(18, p1[1] - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            p_color,
            2,
            cv2.LINE_AA,
        )

    detail = {
        "frame_index": frame_index,
        "timestamp_sec": round(timestamp_sec, 2),
        "motorcycles": len(motorcycles),
        "persons": len(persons),
        "triple_riding_events": triple_events,
        "no_helmet_events": no_helmet_events,
        "violation_types": violation_types,
    }
    return detail, annotated


def _encode_frame_b64(frame_bgr: np.ndarray, max_width: int = 860) -> str:
    """Resize if needed and encode frame as base64 JPEG."""
    h, w = frame_bgr.shape[:2]
    if w > max_width:
        scale = max_width / float(w)
        frame_bgr = cv2.resize(frame_bgr, (max_width, int(h * scale)))
    ok, buf = cv2.imencode(".jpg", frame_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
    if not ok:
        raise RuntimeError("Failed to encode annotated frame.")
    return base64.b64encode(buf.tobytes()).decode("ascii")


def analyze_uploaded_media(file_bytes: bytes, filename: str, content_type: str = "") -> dict[str, Any]:
    """Analyze an uploaded image or short video (<=30s) for two-wheeler violations."""
    ext = Path(filename).suffix.lower()
    is_video = ext in VIDEO_EXTENSIONS or content_type.startswith("video/")
    is_image = ext in IMAGE_EXTENSIONS or content_type.startswith("image/")

    if not is_video and not is_image:
        raise HTTPException(
            status_code=400,
            detail="Unsupported media type. Please upload an image (.jpg, .png, .webp) or short video (.mp4, .avi, .mov).",
        )

    coco_model = _load_coco_model()
    helmet_model = _load_helmet_model()
    helmet_mode = "custom_model" if helmet_model is not None else "demo_estimate"
    helmet_disclaimer = (
        "Using custom trained helmet model (models/helmet.pt)."
        if helmet_model is not None
        else "Demo Estimate: YOLOv8n COCO has no native helmet class. Helmet status uses a head-region heuristic labeled 'demo estimate'. Place fine-tuned weights at models/helmet.pt for production accuracy."
    )

    detections: list[dict[str, Any]] = []
    annotated_frames: list[dict[str, Any]] = []

    if is_image:
        arr = np.frombuffer(file_bytes, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is None:
            raise HTTPException(status_code=400, detail="Could not decode uploaded image file.")
        detail, annotated = _analyze_frame(frame, coco_model, helmet_model, frame_index=0, timestamp_sec=0.0)
        detections.append(detail)
        annotated_frames.append({
            "frame_index": 0,
            "timestamp_sec": 0.0,
            "image_base64": _encode_frame_b64(annotated),
            "violation_types": detail["violation_types"],
        })
        media_type = "image"
    else:
        suffix = ext if ext in VIDEO_EXTENSIONS else ".mp4"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(file_bytes)
            tmp_path = Path(tmp.name)

        try:
            cap = cv2.VideoCapture(str(tmp_path))
            if not cap.isOpened():
                raise HTTPException(status_code=400, detail="Could not open uploaded video file.")

            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            if fps <= 0:
                fps = 25.0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            duration_sec = (total_frames / fps) if total_frames > 0 else 0.0

            if duration_sec > MAX_VIDEO_SECONDS:
                cap.release()
                raise HTTPException(
                    status_code=400,
                    detail=f"Video is {duration_sec:.1f}s long. Please upload a clip of ~30 seconds or shorter.",
                )

            # Sample ~1 frame per second, capped at MAX_SAMPLED_FRAMES for fast CPU turnaround
            stride = max(1, int(round(fps)))
            if total_frames > 0 and (total_frames // stride) > MAX_SAMPLED_FRAMES:
                stride = max(1, total_frames // MAX_SAMPLED_FRAMES)

            frame_idx = 0
            while len(detections) < MAX_SAMPLED_FRAMES:
                ok, frame = cap.read()
                if not ok:
                    break
                if frame_idx % stride == 0:
                    ts = frame_idx / fps
                    detail, annotated = _analyze_frame(
                        frame, coco_model, helmet_model, frame_index=frame_idx, timestamp_sec=ts
                    )
                    detections.append(detail)
                    if len(annotated_frames) < 8:
                        annotated_frames.append({
                            "frame_index": frame_idx,
                            "timestamp_sec": round(ts, 2),
                            "image_base64": _encode_frame_b64(annotated),
                            "violation_types": detail["violation_types"],
                        })
                frame_idx += 1
            cap.release()
        finally:
            tmp_path.unlink(missing_ok=True)

        if not detections:
            raise HTTPException(status_code=400, detail="No readable frames found in uploaded video.")
        media_type = "video"

    return {
        "media_type": media_type,
        "filename": filename,
        "frames_analyzed": len(detections),
        "motorcycle_count": sum(d["motorcycles"] for d in detections),
        "person_count": sum(d["persons"] for d in detections),
        "triple_riding_count": sum(d["triple_riding_events"] for d in detections),
        "no_helmet_count": sum(d["no_helmet_events"] for d in detections),
        "helmet_mode": helmet_mode,
        "helmet_disclaimer": helmet_disclaimer,
        "detections": detections,
        "annotated_frames": annotated_frames,
    }
