"""Image preparation and annotation-region detection for the city idea app."""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

CANVAS_MAX_WIDTH = 1000


def prepare_for_canvas(image: Image.Image) -> tuple[Image.Image, int, int]:
    """Convert uploads to RGB and scale large photos to a manageable canvas."""
    image = image.convert("RGB")
    scale = min(1.0, CANVAS_MAX_WIDTH / image.width)
    width = max(1, round(image.width * scale))
    height = max(1, round(image.height * scale))
    return image.resize((width, height), Image.Resampling.LANCZOS), width, height


def find_drawings(original: np.ndarray, composite: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Return bounding boxes around visible changes made on the canvas."""
    if original.shape[:2] != composite.shape[:2]:
        raise ValueError("Original und bearbeitetes Bild haben unterschiedliche Abmessungen.")
    if original.ndim != 3 or composite.ndim != 3 or original.shape[2] < 3 or composite.shape[2] < 3:
        raise ValueError("Für die Bereichserkennung werden RGB-Bilder benötigt.")
    diff = cv2.absdiff(composite[:, :, :3], original[:, :, :3])
    changed = np.max(diff, axis=2) >= 28
    mask = changed.astype(np.uint8) * 255
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    boxes = []
    for i in range(1, count):
        x, y, w, h, area = map(int, stats[i])
        if area >= 30 and w >= 3 and h >= 3:
            boxes.append((x, y, w, h))
    return sorted(boxes, key=lambda box: (box[1], box[0]))


def composite_canvas(original: np.ndarray, canvas_rgba: np.ndarray) -> np.ndarray:
    """Place the canvas drawing layer over the original RGB photo."""
    if original.ndim != 3 or original.shape[2] < 3:
        raise ValueError("Das Originalfoto muss ein RGB-Bild sein.")
    if canvas_rgba.ndim != 3 or canvas_rgba.shape[2] < 4:
        raise ValueError("Die Canvas-Zeichnung muss RGBA-Daten enthalten.")
    if canvas_rgba.shape[:2] != original.shape[:2]:
        canvas_rgba = cv2.resize(
            canvas_rgba,
            (original.shape[1], original.shape[0]),
            interpolation=cv2.INTER_NEAREST,
        )
    alpha = canvas_rgba[:, :, 3:4].astype(np.float32) / 255.0
    foreground = canvas_rgba[:, :, :3].astype(np.float32)
    background = original[:, :, :3].astype(np.float32)
    return np.clip(foreground * alpha + background * (1.0 - alpha), 0, 255).astype(np.uint8)



def apply_eraser_paths(canvas_rgba: np.ndarray, drawing: dict | None) -> np.ndarray:
    """Clear pixels covered by Fabric destination-out paths from the drawing layer.

    Some drawable-canvas versions return image_data before applying Fabric's
    destination-out operation. Reapply those eraser paths to the returned RGBA
    layer so preview, region detection and classification all use the same result.
    """
    if canvas_rgba.ndim != 3 or canvas_rgba.shape[2] < 4 or not isinstance(drawing, dict):
        return canvas_rgba
    result = canvas_rgba.copy()
    height, width = result.shape[:2]
    for obj in drawing.get("objects", []):
        if not isinstance(obj, dict):
            continue
        # The canvas component can omit globalCompositeOperation when it
        # serializes a freshly drawn eraser gesture. Our eraser tool uses a
        # distinctive near-transparent stroke (alpha 0.02), so recognize that
        # signature too and apply it as a pixel mask before detection.
        composite_mode = str(obj.get("globalCompositeOperation", "")).lower()
        stroke = str(obj.get("stroke", "")).lower().replace(" ", "")
        low_alpha_eraser = False
        if stroke.startswith("rgba(") and stroke.endswith(")"):
            try:
                low_alpha_eraser = float(stroke[:-1].rsplit(",", 1)[1]) <= 0.05
            except (TypeError, ValueError):
                low_alpha_eraser = False
        try:
            low_alpha_eraser = low_alpha_eraser or float(obj.get("opacity", 1)) <= 0.05
        except (TypeError, ValueError):
            pass
        if composite_mode != "destination-out" and not low_alpha_eraser:
            continue
        commands = obj.get("path") or []
        if not commands:
            continue
        scale_x = float(obj.get("scaleX", 1) or 1)
        scale_y = float(obj.get("scaleY", 1) or 1)
        obj_width = float(obj.get("width", 0) or 0)
        obj_height = float(obj.get("height", 0) or 0)
        offset = obj.get("pathOffset") or {}
        offset_x = float(offset.get("x", obj_width / 2))
        offset_y = float(offset.get("y", obj_height / 2))
        # Fabric's serialized left/top coordinates depend on the object's
        # originX/originY. Convert them to the true object center before
        # mapping path-local coordinates back onto the canvas.
        origin_x = str(obj.get("originX", "left")).lower()
        origin_y = str(obj.get("originY", "top")).lower()
        origin_x_fraction = {"left": 0.0, "center": 0.5, "right": 1.0}.get(origin_x, 0.0)
        origin_y_fraction = {"top": 0.0, "center": 0.5, "bottom": 1.0}.get(origin_y, 0.0)
        center_x = float(obj.get("left", 0)) + (0.5 - origin_x_fraction) * obj_width
        center_y = float(obj.get("top", 0)) + (0.5 - origin_y_fraction) * obj_height
        angle = np.deg2rad(float(obj.get("angle", 0) or 0))
        cos_a, sin_a = float(np.cos(angle)), float(np.sin(angle))

        def point(px: float, py: float) -> tuple[int, int]:
            tx = (px - offset_x) * scale_x
            ty = (py - offset_y) * scale_y
            return (int(round(center_x + tx * cos_a - ty * sin_a)),
                    int(round(center_y + tx * sin_a + ty * cos_a)))

        points: list[tuple[int, int]] = []
        current: tuple[float, float] | None = None
        subpath_start: tuple[float, float] | None = None
        for command in commands:
            if not isinstance(command, (list, tuple)) or not command:
                continue
            op = str(command[0]).upper()
            values = [float(v) for v in command[1:]]
            if op == "M" and len(values) >= 2:
                current = (values[0], values[1]); subpath_start = current
                points.append(point(*current))
            elif op == "L" and len(values) >= 2:
                current = (values[0], values[1]); points.append(point(*current))
            elif op == "Q" and len(values) >= 4 and current is not None:
                x0, y0 = current; cx, cy, x1, y1 = values[:4]
                for step in range(1, 17):
                    t = step / 16; mt = 1 - t
                    points.append(point(mt*mt*x0 + 2*mt*t*cx + t*t*x1,
                                        mt*mt*y0 + 2*mt*t*cy + t*t*y1))
                current = (x1, y1)
            elif op == "C" and len(values) >= 6 and current is not None:
                x0, y0 = current; c1x, c1y, c2x, c2y, x1, y1 = values[:6]
                for step in range(1, 21):
                    t = step / 20; mt = 1 - t
                    points.append(point(mt**3*x0 + 3*mt**2*t*c1x + 3*mt*t**2*c2x + t**3*x1,
                                        mt**3*y0 + 3*mt**2*t*c1y + 3*mt*t**2*c2y + t**3*y1))
                current = (x1, y1)
            elif op == "Z" and subpath_start is not None:
                points.append(point(*subpath_start)); current = subpath_start
        if len(points) < 1:
            continue
        mask = np.zeros((height, width), dtype=np.uint8)
        thickness = max(1, int(round(float(obj.get("strokeWidth", 8) or 8) * max(abs(scale_x), abs(scale_y)))))
        radius = max(1, thickness // 2)
        if len(points) == 1:
            cv2.circle(mask, points[0], radius, 255, -1, cv2.LINE_AA)
        else:
            point_array = np.asarray(points, dtype=np.int32)
            cv2.polylines(mask, [point_array], False, 255, thickness, cv2.LINE_AA)
            # Round caps and joins match the free-draw eraser brush and avoid
            # leaving tiny un-erased gaps between sampled curve segments.
            for px, py in points:
                cv2.circle(mask, (px, py), radius, 255, -1, cv2.LINE_AA)
        result[mask > 0, 3] = 0
        result[mask > 0, :3] = 0
    return result

def white_background_crop(
    canvas_rgba: np.ndarray,
    box: tuple[int, int, int, int],
    padding_fraction: float = 0.18,
) -> np.ndarray:
    """Isolate one drawn region on a square white background for model inference.

    The original photo is deliberately not included. Transparent pixels from the
    drawable canvas become white; only the user's strokes remain in the crop.
    The square canvas preserves the drawing's proportions when resized by the
    Teachable Machine classifier.
    """
    if canvas_rgba.ndim != 3 or canvas_rgba.shape[2] < 4:
        raise ValueError("Die Zeichenebene muss RGBA-Daten enthalten.")
    x, y, width, height = box
    if width <= 0 or height <= 0:
        raise ValueError("Der erkannte Zeichenbereich ist leer.")
    if padding_fraction < 0:
        raise ValueError("Der Rand darf nicht negativ sein.")

    margin = max(4, round(max(width, height) * padding_fraction))
    side = max(width, height) + 2 * margin
    center_x, center_y = x + width / 2, y + height / 2
    source_x0 = round(center_x - side / 2)
    source_y0 = round(center_y - side / 2)
    source_x1, source_y1 = source_x0 + side, source_y0 + side

    layer = np.zeros((side, side, 4), dtype=np.uint8)
    image_height, image_width = canvas_rgba.shape[:2]
    copy_x0, copy_y0 = max(0, source_x0), max(0, source_y0)
    copy_x1, copy_y1 = min(image_width, source_x1), min(image_height, source_y1)
    if copy_x1 <= copy_x0 or copy_y1 <= copy_y0:
        raise ValueError("Der Zeichenbereich liegt außerhalb der Zeichenfläche.")

    target_x0, target_y0 = copy_x0 - source_x0, copy_y0 - source_y0
    layer[
        target_y0 : target_y0 + (copy_y1 - copy_y0),
        target_x0 : target_x0 + (copy_x1 - copy_x0),
    ] = canvas_rgba[copy_y0:copy_y1, copy_x0:copy_x1, :4]

    alpha = layer[:, :, 3:4].astype(np.float32) / 255.0
    foreground = layer[:, :, :3].astype(np.float32)
    white = np.full_like(foreground, 255, dtype=np.float32)
    return np.clip(foreground * alpha + white * (1.0 - alpha), 0, 255).astype(np.uint8)


def annotate_regions(image: np.ndarray, regions: list[dict]) -> np.ndarray:
    """Copy an RGB image and mark classified regions with labels and confidence."""
    annotated = image.copy()
    for item in regions:
        x, y, w, h = item["box"]
        color = (0, 180, 70)
        cv2.rectangle(annotated, (x, y), (x + w, y + h), color, 2)
        text = f'{item["label"]} {item["confidence"]:.0%}'
        cv2.putText(annotated, text, (x, max(18, y - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    return annotated
