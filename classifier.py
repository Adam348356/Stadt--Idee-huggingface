"""Zero-shot city-sketch classifier using OpenAI CLIP.

The classifier is designed for digital line drawings on a plain white canvas.
It compares the drawing with a fixed set of city-planning concepts instead of
forcing it into unrelated classes from a generic sketch dataset.
"""
from __future__ import annotations

import os
import numpy as np
from PIL import Image, ImageOps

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
HUGGINGFACE_MODEL_ID = "openai/clip-vit-base-patch32"

# English prompts are intentional: the pretrained image-text model was trained
# predominantly on English image/text pairs. Each prompt describes a digital
# sketch, not a photograph.
CATEGORY_PROMPTS = {
    "Bäume": [
        "a simple digital line drawing of a tree on a plain white background",
        "a black outline sketch of a tree, drawn with a computer on a white canvas",
    ],
    "Blumenbeete": [
        "a simple digital line drawing of a flower bed with flowers on a plain white background",
        "a black outline sketch of flowers planted in a garden bed, on a white canvas",
    ],
    "Grünflächen": [
        "a simple digital line drawing of a park lawn, bushes and plants on a plain white background",
        "a black outline sketch of a green public space with shrubs, on a white canvas",
    ],
    "Bänke": [
        "a simple digital line drawing of a public park bench on a plain white background",
        "a black outline sketch of a street bench, drawn on a white computer canvas",
    ],
    "Ampeln": [
        "a simple digital line drawing of a traffic light with red yellow green lights on a plain white background",
        "a black outline sketch of a pedestrian or street traffic signal on a white canvas",
    ],
    "Straßenbeleuchtung": [
        "a simple digital line drawing of a street lamp on a plain white background",
        "a black outline sketch of a public street light, drawn on a white computer canvas",
    ],
    "Fahrräder": [
        "a simple digital line drawing of a bicycle on a plain white background",
        "a black outline sketch of a bicycle, drawn on a white computer canvas",
    ],
    "Gebäude & Brücken": [
        "a simple digital line drawing of a building or house on a plain white background",
        "a black outline sketch of a bridge or urban building on a white canvas",
    ],
    "Verkehr": [
        "a simple digital line drawing of a car, bus or train on a plain white background",
        "a black outline sketch of a vehicle in a city, drawn on a white computer canvas",
    ],
    "Stadtinfrastruktur": [
        "a simple digital line drawing of a public trash bin, mailbox or hydrant on a plain white background",
        "a black outline sketch of street furniture or public infrastructure on a white canvas",
    ],
}

# A separate negative concept helps reject drawings that do not depict a city object.
NEGATIVE_PROMPTS = [
    "a digital line drawing of an unrelated everyday object, not used in a city",
    "a computer keyboard or electronic device drawn on a plain white background",
    "an abstract doodle with no recognizable urban object",
]
MIN_CITY_SCORE = 0.12
MIN_SCORE_MARGIN = 0.025


def read_labels(path=None):
    return list(EXPECTED_CLASSES)


def load_model(model_id: str = HUGGINGFACE_MODEL_ID):
    os.environ.setdefault("USE_TF", "0")
    import torch
    from transformers import CLIPModel, CLIPProcessor

    # CLIP uses its own BPE tokenizer and does not require SentencePiece.
    # Load the exact architecture matching the OpenAI checkpoint.
    torch.set_num_threads(2)
    processor = CLIPProcessor.from_pretrained(model_id)
    model = CLIPModel.from_pretrained(model_id, low_cpu_mem_usage=True)
    model.eval()
    return processor, model


def _white_canvas_sketch(crop_rgb: np.ndarray) -> Image.Image:
    """Normalize a digital drawing while retaining bright colored strokes."""
    rgb = np.asarray(crop_rgb[:, :, :3], dtype=np.uint8)
    if rgb.size == 0:
        raise ValueError("Leere Zeichnung.")

    # Detect dark strokes and saturated colored strokes separately. This avoids
    # losing bright yellow/green/red drawing-tool marks on white canvas.
    max_channel = rgb.max(axis=2).astype(np.int16)
    min_channel = rgb.min(axis=2).astype(np.int16)
    saturation = max_channel - min_channel
    luminance = (
        0.299 * rgb[:, :, 0].astype(np.float32)
        + 0.587 * rgb[:, :, 1].astype(np.float32)
        + 0.114 * rgb[:, :, 2].astype(np.float32)
    )
    ink = (luminance < 250) | (saturation > 25)
    ys, xs = np.where(ink)
    if len(xs) == 0:
        raise ValueError("Auf dem weißen Zeichenhintergrund wurden keine Striche gefunden.")

    x0, x1 = max(0, int(xs.min()) - 8), min(rgb.shape[1], int(xs.max()) + 9)
    y0, y1 = max(0, int(ys.min()) - 8), min(rgb.shape[0], int(ys.max()) + 9)
    cropped = rgb[y0:y1, x0:x1]

    # Preserve the original stroke colors (especially traffic-light colors),
    # while making every untouched canvas pixel pure white.
    normalized = np.where(ink[y0:y1, x0:x1, None], cropped, 255).astype(np.uint8)

    sketch = Image.fromarray(normalized, mode="RGB")
    # Keep the whole drawing visible; do not stretch a tall/narrow sketch.
    sketch = ImageOps.pad(
        sketch,
        (224, 224),
        method=Image.Resampling.LANCZOS,
        color=255,
        centering=(0.5, 0.5),
    )
    return sketch.convert("RGB")


def classify_crop(model, crop_rgb: np.ndarray, labels=None):
    """Return one city category, or an explicit unknown result."""
    if crop_rgb.size == 0 or crop_rgb.shape[0] < 8 or crop_rgb.shape[1] < 8:
        raise ValueError("Der erkannte Ausschnitt ist zu klein.")

    import torch

    processor, network = model
    image = _white_canvas_sketch(crop_rgb)
    category_names = list(EXPECTED_CLASSES)
    prompt_sets = [CATEGORY_PROMPTS[name] for name in category_names]
    prompts = [prompt for prompt_set in prompt_sets for prompt in prompt_set] + NEGATIVE_PROMPTS

    inputs = processor(
        text=prompts,
        images=[image],
        padding="max_length",
        return_tensors="pt",
    )

    with torch.inference_mode():
        outputs = network(**inputs, return_loss=False, return_dict=True)
        # CLIP returns scaled image/text similarity logits.
        logits_per_image = getattr(outputs, "logits_per_image", None)
        if logits_per_image is None:
            raise RuntimeError(
                "Das CLIP-Modell liefert keine Bild-Text-Ähnlichkeiten."
            )
        similarities = logits_per_image[0].float()

    # Average the prompt variants per category, then normalize across all
    # city categories and the explicit "other / unrelated" concept.
    category_logits = []
    cursor = 0
    for prompt_set in prompt_sets:
        scores = similarities[cursor : cursor + len(prompt_set)]
        cursor += len(prompt_set)
        category_logits.append(scores.mean())

    negative_logits = similarities[cursor:].mean()
    all_logits = torch.stack(category_logits + [negative_logits])
    probabilities = torch.softmax(all_logits, dim=0).cpu().numpy()

    category_scores = {
        name: float(probabilities[index])
        for index, name in enumerate(category_names)
    }
    negative_score = float(probabilities[-1])
    ranked = sorted(category_scores.items(), key=lambda item: item[1], reverse=True)
    best_label, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = best_score - max(second_score, negative_score)

    raw_top = ranked[:5]
    if best_score < MIN_CITY_SCORE or margin < MIN_SCORE_MARGIN:
        return UNKNOWN_LABEL, best_score, category_scores, raw_top

    return best_label, best_score, category_scores, raw_top
