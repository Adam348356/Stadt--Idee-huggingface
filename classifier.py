"""Hugging Face QuickDraw sketch classification for the city app."""
from __future__ import annotations
import os
import numpy as np
from PIL import Image, ImageOps

EXPECTED_CLASSES = ("Bäume", "Beete", "Fahrradständer", "Bänke")
HUGGINGFACE_MODEL_ID = "kmewhort/beit-sketch-classifier"
CLASS_MAP = {"tree": "Bäume", "bench": "Bänke", "bicycle": "Fahrradständer", "flower": "Beete", "flower with stem": "Beete"}

def read_labels(path=None):
    return list(EXPECTED_CLASSES)

def load_model(model_id: str = HUGGINGFACE_MODEL_ID):
    os.environ.setdefault("USE_TF", "0")
    from transformers import AutoImageProcessor, AutoModelForImageClassification
    processor = AutoImageProcessor.from_pretrained(model_id)
    model = AutoModelForImageClassification.from_pretrained(model_id)
    model.eval()
    return processor, model

def _canonicalize_sketch(crop_rgb: np.ndarray) -> Image.Image:
    """Convert colored strokes to a centered QuickDraw-like monochrome sketch."""
    rgb = np.asarray(crop_rgb[:, :, :3], dtype=np.uint8)
    gray = Image.fromarray(rgb, mode="RGB").convert("L")
    # Use a fixed threshold so the colored drawing becomes black ink.
    gray = gray.point(lambda p: 0 if p < 220 else 255, mode="L")
    arr = np.asarray(gray)
    ink = arr < 128
    ys, xs = np.where(ink)
    if len(xs):
        # Remove excess crop whitespace, then add a consistent border.
        x0, x1 = max(0, xs.min()-3), min(arr.shape[1], xs.max()+4)
        y0, y1 = max(0, ys.min()-3), min(arr.shape[0], ys.max()+4)
        arr = arr[y0:y1, x0:x1]
    image = Image.fromarray(arr, mode="L")
    image = ImageOps.pad(image, (224, 224), color=255, centering=(0.5, 0.5))
    # Add a white border around the object to reduce edge-clipping sensitivity.
    image = ImageOps.expand(image, border=16, fill=255).resize((224, 224))
    return image.convert("RGB")

def classify_crop(model, crop_rgb: np.ndarray, labels=None):
    if crop_rgb.size == 0 or crop_rgb.shape[0] < 8 or crop_rgb.shape[1] < 8:
        raise ValueError("Der erkannte Ausschnitt ist zu klein.")
    processor, network = model
    image = _canonicalize_sketch(crop_rgb)
    inputs = processor(images=image, return_tensors="pt")
    import torch
    with torch.inference_mode():
        logits = network(**inputs).logits[0]
        probabilities = torch.softmax(logits, dim=-1)
    if probabilities.numel() != len(network.config.id2label):
        raise ValueError("Das Hugging-Face-Modell liefert unerwartete Ausgaben.")
    if not torch.isfinite(probabilities).all():
        raise ValueError("Das Modell hat ungültige Konfidenzwerte geliefert.")
    scores = {name: 0.0 for name in EXPECTED_CLASSES}
    for idx, score in enumerate(probabilities):
        raw = network.config.id2label.get(idx, network.config.id2label.get(str(idx), ""))
        mapped = CLASS_MAP.get(str(raw).strip().lower())
        if mapped:
            scores[mapped] += float(score.item())
    raw_top = sorted(
        [(str(network.config.id2label.get(i, network.config.id2label.get(str(i), "unknown"))), float(probabilities[i].item())) for i in range(probabilities.numel())],
        key=lambda pair: pair[1], reverse=True,
    )[:8]
    label = max(scores, key=scores.get)
    return label, float(scores[label]), scores, raw_top
