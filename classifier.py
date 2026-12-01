"""Hugging Face QuickDraw sketch classification for the city app."""
from __future__ import annotations
import os
import re
import numpy as np
from PIL import Image

EXPECTED_CLASSES = ("Bäume", "Beete", "Fahrradständer", "Bänke")
HUGGINGFACE_MODEL_ID = "kmewhort/beit-sketch-classifier"

# This model is trained on QuickDraw sketch categories, not urban furniture.
# Only map labels that are direct sketch-category matches.
CLASS_MAP = {
    "tree": "Bäume",
    "bench": "Bänke",
    "bicycle": "Fahrradständer",
    "flower": "Beete",
    "flower with stem": "Beete",
}

def read_labels(path=None):
    return list(EXPECTED_CLASSES)

def load_model(model_id: str = HUGGINGFACE_MODEL_ID):
    os.environ.setdefault("USE_TF", "0")
    from transformers import AutoImageProcessor, AutoModelForImageClassification
    processor=AutoImageProcessor.from_pretrained(model_id)
    model=AutoModelForImageClassification.from_pretrained(model_id)
    model.eval()
    return processor, model

def _canonicalize_sketch(crop_rgb: np.ndarray) -> Image.Image:
    """QuickDraw-style black strokes on a clean white background."""
    rgb=np.asarray(crop_rgb[:,:,:3],dtype=np.uint8)
    gray=Image.fromarray(rgb,mode="RGB").convert("L")
    # Canvas strokes are colored (often red); the model's training sketches
    # were monochrome. Thresholding removes stroke color and anti-aliasing.
    binary=gray.point(lambda pixel: 0 if pixel < 220 else 255, mode="L")
    return binary.convert("RGB")

def classify_crop(model, crop_rgb: np.ndarray, labels=None):
    if crop_rgb.size==0 or crop_rgb.shape[0]<8 or crop_rgb.shape[1]<8:
        raise ValueError("Der erkannte Ausschnitt ist zu klein.")
    processor, network=model
    image=_canonicalize_sketch(crop_rgb)
    inputs=processor(images=image,return_tensors="pt")
    import torch
    with torch.inference_mode():
        logits=network(**inputs).logits[0]
        probabilities=torch.softmax(logits,dim=-1)
    if probabilities.numel()!=len(network.config.id2label):
        raise ValueError("Das Hugging-Face-Modell liefert unerwartete Ausgaben.")
    if not torch.isfinite(probabilities).all():
        raise ValueError("Das Modell hat ungültige Konfidenzwerte geliefert.")

    # Keep the original probabilities; do not inflate them by renormalizing
    # only the four mapped categories. The four values are raw model scores.
    scores={name:0.0 for name in EXPECTED_CLASSES}
    for idx,score in enumerate(probabilities):
        raw=network.config.id2label.get(idx,network.config.id2label.get(str(idx),""))
        key=str(raw).strip().lower()
        mapped=CLASS_MAP.get(key)
        if mapped:
            scores[mapped]+=float(score.item())
    raw_top=[(str(network.config.id2label.get(i, network.config.id2label.get(str(i), "unknown"))), float(probabilities[i].item())) for i in range(probabilities.numel())]
    raw_top.sort(key=lambda pair: pair[1], reverse=True)
    label=max(scores,key=scores.get)
    return label,float(scores[label]),scores,raw_top[:8]
