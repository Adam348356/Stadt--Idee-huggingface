"""City-focused classification for hand-drawn urban-design sketches."""
from __future__ import annotations

import os
import numpy as np
from PIL import Image, ImageOps

# Only these city-relevant categories may be returned by the app.
EXPECTED_CLASSES = (
    "Bäume",
    "Blumenbeete",
    "Grünflächen",
    "Bänke",
    "Ampeln",
    "Straßenbeleuchtung",
    "Fahrräder",
    "Gebäude & Brücken",
    "Verkehr",
    "Stadtinfrastruktur",
)
UNKNOWN_LABEL = "Nicht eindeutig erkannt"

# A sketch model trained on the TU-Berlin sketch dataset. Its broad label space
# is filtered through CITY_CLASS_MAP below, so unrelated classes (e.g. keyboard)
# can never become user-facing predictions.
HUGGINGFACE_MODEL_ID = "kmewhort/resnet34-sketch-classifier"

CITY_CLASS_MAP = {
    "tree": "Bäume",
    "palm tree": "Bäume",
    "flower with stem": "Blumenbeete",
    "potted plant": "Blumenbeete",
    "bush": "Grünflächen",
    "cactus": "Grünflächen",
    "leaf": "Grünflächen",
    "bench": "Bänke",
    "traffic light": "Ampeln",
    "streetlight": "Straßenbeleuchtung",
    "bicycle": "Fahrräder",
    "bridge": "Gebäude & Brücken",
    "house": "Gebäude & Brücken",
    "church": "Gebäude & Brücken",
    "skyscraper": "Gebäude & Brücken",
    "bus": "Verkehr",
    "car (sedan)": "Verkehr",
    "motorbike": "Verkehr",
    "pickup truck": "Verkehr",
    "race car": "Verkehr",
    "suv": "Verkehr",
    "truck": "Verkehr",
    "train": "Verkehr",
    "van": "Verkehr",
    "fire hydrant": "Stadtinfrastruktur",
    "mailbox": "Stadtinfrastruktur",
    "parking meter": "Stadtinfrastruktur",
}

# Reject weak matches instead of forcing every doodle into an unrelated city class.
MIN_CITY_CATEGORY_SCORE = 0.10
MIN_TOTAL_CITY_SCORE = 0.16


def read_labels(path=None):
    """Return the app's supported urban categories."""
    return list(EXPECTED_CLASSES)


def load_model(model_id: str = HUGGINGFACE_MODEL_ID):
    os.environ.setdefault("USE_TF", "0")
    from transformers import AutoImageProcessor, AutoModelForImageClassification

    processor = AutoImageProcessor.from_pretrained(model_id)
    model = AutoModelForImageClassification.from_pretrained(model_id)
    model.eval()
    return processor, model


def _canonicalize_sketch(crop_rgb: np.ndarray) -> Image.Image:
    """Convert colored strokes to a centered monochrome sketch."""
    rgb = np.asarray(crop_rgb[:, :, :3], dtype=np.uint8)
    gray = Image.fromarray(rgb, mode="RGB").convert("L")
    gray = gray.point(lambda pixel: 0 if pixel < 220 else 255, mode="L")
    arr = np.asarray(gray)
    ink = arr < 128
    ys, xs = np.where(ink)
    if len(xs):
        x0, x1 = max(0, xs.min() - 3), min(arr.shape[1], xs.max() + 4)
        y0, y1 = max(0, ys.min() - 3), min(arr.shape[0], ys.max() + 4)
        arr = arr[y0:y1, x0:x1]
    image = Image.fromarray(arr, mode="L")
    image = ImageOps.pad(image, (224, 224), color=255, centering=(0.5, 0.5))
    image = ImageOps.expand(image, border=16, fill=255).resize((224, 224))
    return image.convert("RGB")


def classify_crop(model, crop_rgb: np.ndarray, labels=None):
    """Classify a sketch only into supported city categories."""
    if crop_rgb.size == 0 or crop_rgb.shape[0] < 8 or crop_rgb.shape[1] < 8:
        raise ValueError("Der erkannte Ausschnitt ist zu klein.")

    processor, network = model
    image = _canonicalize_sketch(crop_rgb)
    inputs = processor(images=image, return_tensors="pt")

    import torch

    with torch.inference_mode():
        logits = network(**inputs).logits[0]
        probabilities = torch.softmax(logits, dim=-1)

    id2label = network.config.id2label
    if probabilities.numel() != len(id2label):
        raise ValueError("Das Hugging-Face-Modell liefert unerwartete Ausgaben.")
    if not torch.isfinite(probabilities).all():
        raise ValueError("Das Modell hat ungültige Konfidenzwerte geliefert.")

    grouped: dict[str, float] = {}
    for index, probability in enumerate(probabilities):
        raw_name = str(id2label.get(index, id2label.get(str(index), "unknown"))).strip().lower()
        city_category = CITY_CLASS_MAP.get(raw_name)
        if city_category:
            grouped[city_category] = grouped.get(city_category, 0.0) + float(probability.item())

    ranked_city_categories = sorted(grouped.items(), key=lambda pair: pair[1], reverse=True)
    total_city_score = sum(grouped.values())

    if not ranked_city_categories:
        return UNKNOWN_LABEL, 0.0, {}, []

    label, confidence = ranked_city_categories[0]
    if confidence < MIN_CITY_CATEGORY_SCORE or total_city_score < MIN_TOTAL_CITY_SCORE:
        return UNKNOWN_LABEL, confidence, dict(ranked_city_categories), ranked_city_categories[:5]

    # The detail view also shows only city-relevant categories, never unrelated labels.
    return label, confidence, dict(ranked_city_categories), ranked_city_categories[:5]
