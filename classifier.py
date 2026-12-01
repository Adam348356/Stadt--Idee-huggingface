"""Hugging Face sketch classification adapted to the city's four categories."""
from __future__ import annotations
import os
import numpy as np
from PIL import Image

EXPECTED_CLASSES = ("Bäume", "Beete", "Fahrradständer", "Bänke")
HUGGINGFACE_MODEL_ID = "kmewhort/beit-sketch-classifier"

# Sketch classes are semantic proxies; the model does not directly train on bike racks or flower beds.
CLASS_MAP = {
    "tree": "Bäume",
    "palm tree": "Bäume",
    "bench": "Bänke",
    "flower": "Beete",
    "flower with stem": "Beete",
    "potted plant": "Beete",
    "bicycle": "Fahrradständer",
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

def classify_crop(model, crop_rgb: np.ndarray, labels=None):
    if crop_rgb.size==0 or crop_rgb.shape[0]<8 or crop_rgb.shape[1]<8:
        raise ValueError("Der erkannte Ausschnitt ist zu klein.")
    processor, network=model
    image=Image.fromarray(np.asarray(crop_rgb[:,:,:3],dtype=np.uint8),mode="RGB")
    inputs=processor(images=image,return_tensors="pt")
    import torch
    with torch.inference_mode():
        logits=network(**inputs).logits[0]
        probabilities=torch.softmax(logits,dim=-1)
    if probabilities.numel()!=len(network.config.id2label):
        raise ValueError("Das Hugging-Face-Modell liefert unerwartete Ausgaben.")
    if not torch.isfinite(probabilities).all():
        raise ValueError("Das Modell hat ungültige Konfidenzwerte geliefert.")
    # Aggregate mapped scores into the app's four classes.
    scores={name:0.0 for name in EXPECTED_CLASSES}
    for idx,score in enumerate(probabilities):
        raw=network.config.id2label.get(idx,network.config.id2label.get(str(idx),""))
        mapped=CLASS_MAP.get(str(raw).strip().lower())
        if mapped:
            scores[mapped]+=float(score.item())
    mapped_total=sum(scores.values())
    if mapped_total<=0:
        raise ValueError("Das Hugging-Face-Modell hat keine der vier Zielklassen erkannt.")
    # Re-normalize only the mapped urban categories to make their relative
    # scores comparable in the UI.
    scores={name:value/mapped_total for name,value in scores.items()}
    label=max(scores,key=scores.get)
    return label,float(scores[label]),scores
