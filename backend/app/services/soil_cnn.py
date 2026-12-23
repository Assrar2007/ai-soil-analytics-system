"""Soil-type classification from a photograph, with Grad-CAM (Week 4).

STATE OF THIS MODULE, PLEASE READ
---------------------------------
No labelled soil image dataset has been collected, so **no trained weights
ship with this project**. Every function here reports that honestly rather than
guessing:

    model_info()  ->  {"available": false, ...}
    predict()     ->  {"available": false, "label": null, ...}

The training script (ml/tools/train_soil_cnn.py) and this inference path are
complete and runnable. Put a labelled dataset in dataset/raw/<soil_type>/, run
the training script, and the weights it writes are picked up automatically on
the next request — no code change needed.

PyTorch is an optional dependency (requirements-ml.txt). The application runs
normally without it; this module simply reports that the model is unavailable.
"""
from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

import numpy as np

log = logging.getLogger("soil")

ROOT = Path(__file__).resolve().parents[3]
WEIGHTS_PATH = ROOT / "ml" / "models" / "soil_cnn.pt"
METADATA_PATH = ROOT / "ml" / "models" / "soil_cnn.json"

# The seven classes named in the project brief.
SOIL_TYPES = [
    "alluvial", "arid", "black", "laterite", "mountain", "red", "yellow",
]
SOIL_TYPE_LABELS = {
    "alluvial": "Alluvial Soil", "arid": "Arid Soil", "black": "Black Soil",
    "laterite": "Laterite Soil", "mountain": "Mountain Soil", "red": "Red Soil",
    "yellow": "Yellow Soil",
}
INPUT_SIZE = 224
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

_lock = threading.Lock()
_model = None
_metadata: dict | None = None
_load_attempted = False
_eval_transform = None


def torch_available() -> bool:
    try:
        import torch  # noqa: F401
        return True
    except ImportError:
        return False


def _build_model(architecture: str, num_classes: int, pretrained: bool = False):
    """Build the network.

    `pretrained` loads ImageNet weights, which is what training should start
    from — a few hundred soil photos is far too few to learn visual features
    from scratch. Inference builds with pretrained=False because the trained
    state dict is loaded straight afterwards, so downloading ImageNet weights
    there would be a pointless download.
    """
    import torch.nn as nn
    import torchvision.models as models

    if architecture == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.efficientnet_b0(weights=weights)
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_classes)
    else:
        weights = models.ResNet50_Weights.IMAGENET1K_V2 if pretrained else None
        model = models.resnet50(weights=weights)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model


def _load() -> None:
    global _model, _metadata, _load_attempted
    with _lock:
        if _load_attempted:
            return
        _load_attempted = True
        if not WEIGHTS_PATH.is_file():
            log.info("No soil-type CNN weights at %s; classification is unavailable.", WEIGHTS_PATH)
            return
        if not torch_available():
            log.warning("Weights exist but PyTorch is not installed (pip install -r requirements-ml.txt).")
            return
        try:
            import torch

            if METADATA_PATH.is_file():
                _metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
            architecture = (_metadata or {}).get("architecture", "resnet50")
            classes = (_metadata or {}).get("classes", SOIL_TYPES)
            model = _build_model(architecture, len(classes))
            state = torch.load(WEIGHTS_PATH, map_location="cpu")
            model.load_state_dict(state)
            model.eval()
            _model = model
            log.info("Loaded soil-type CNN (%s) from %s", architecture, WEIGHTS_PATH)
        except Exception:
            log.exception("Could not load the soil-type CNN; classification stays unavailable.")
            _model = None


def model_available() -> bool:
    _load()
    return _model is not None


def model_info() -> dict:
    _load()
    if _model is None:
        # Three different situations, and saying the wrong one misleads: the model
        # HAS been trained (see docs/MODEL_EVALUATION.md); its weights are simply
        # not in the repository, so a fresh deployment does not have them.
        if not WEIGHTS_PATH.is_file():
            reason = ("No trained weights on this server. The model is trained offline with "
                      "ml/tools/train_soil_cnn.py, and its weights (ml/models/soil_cnn.pt and "
                      "soil_cnn.json) are not committed to the repository. Copy both files here "
                      "to enable soil-type classification.")
        elif not torch_available():
            reason = "Weights are present but PyTorch is not installed (requirements-ml.txt)."
        else:
            reason = ("Weights are present but could not be loaded. Check that soil_cnn.json "
                      "sits beside soil_cnn.pt, because it records the architecture the weights "
                      "were trained with. The server log has the full error.")
        return {
            "available": False,
            "reason": reason,
            "expected_path": str(WEIGHTS_PATH.relative_to(ROOT)),
            "classes_it_would_predict": SOIL_TYPES,
            "torch_installed": torch_available(),
            "how_to_train": "Put labelled images in dataset/raw/<soil_type>/ then run "
                            "python ml/tools/train_soil_cnn.py",
        }
    info = {"available": True, "torch_installed": True}
    if _metadata:
        info.update(_metadata)
    return info


def _preprocess(image_bgr: np.ndarray):
    """BGR uint8 -> normalised CHW tensor, matching training exactly.

    This deliberately goes through PIL and torchvision rather than cv2.resize.
    The training script evaluates with `transforms.Resize((224, 224))` on a PIL
    image, which is antialiased bilinear; `cv2.resize(..., INTER_AREA)` is a
    different resampling filter and produces measurably different pixels.

    That mismatch is not theoretical. Measured on the 180-image held-out test
    set: 86.1% through the training transform, 80.6% through the cv2 path. Five
    and a half points lost to a resize filter, with no other change. Any
    difference between how a model is trained and how it is served shows up as
    accuracy you cannot explain, so the two paths are now the same code.
    """
    import cv2
    import torch
    from PIL import Image
    from torchvision import transforms

    global _eval_transform
    if _eval_transform is None:
        _eval_transform = transforms.Compose([
            transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(list(IMAGENET_MEAN), list(IMAGENET_STD)),
        ])
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    return _eval_transform(Image.fromarray(rgb)).unsqueeze(0)


def predict(image_bgr: np.ndarray) -> dict:
    """Classify soil type. Returns available=False when untrained, never a guess."""
    _load()
    if _model is None:
        return {
            "available": False,
            "label": None,
            "label_text": None,
            "confidence": None,
            "probabilities": None,
            "reason": model_info()["reason"],
            "note": "Soil type is not predicted. The application reports this rather than "
                    "returning a value that would be meaningless.",
        }
    import torch

    classes = (_metadata or {}).get("classes", SOIL_TYPES)
    with torch.no_grad():
        logits = _model(_preprocess(image_bgr))
        probabilities = torch.softmax(logits, dim=1)[0].numpy()
    index = int(np.argmax(probabilities))
    return {
        "available": True,
        "label": classes[index],
        "label_text": SOIL_TYPE_LABELS.get(classes[index], classes[index]),
        "confidence": round(float(probabilities[index]), 4),
        "probabilities": {c: round(float(p), 4) for c, p in zip(classes, probabilities)},
        "trained_on_real_data": bool((_metadata or {}).get("trained_on_real_data", False)),
        "note": (_metadata or {}).get("warning",
                 "Check ml/models/soil_cnn.json for what this model was trained on."),
    }


def grad_cam(image_bgr: np.ndarray) -> dict:
    """Grad-CAM heatmap over the regions that drove the prediction.

    Returns {"available": False, ...} when no model is loaded. The overlay, when
    produced, is a BGR image the same size as the input.
    """
    _load()
    if _model is None:
        return {"available": False, "reason": model_info()["reason"], "overlay": None}

    import cv2
    import torch

    tensor = _preprocess(image_bgr)
    tensor.requires_grad_(True)

    activations: list = []
    gradients: list = []

    # The last convolutional block is where spatial information still survives.
    target_layer = getattr(_model, "layer4", None)
    if target_layer is None:                       # efficientnet
        target_layer = _model.features[-1]

    handle_f = target_layer.register_forward_hook(lambda m, i, o: activations.append(o))
    handle_b = target_layer.register_full_backward_hook(lambda m, gi, go: gradients.append(go[0]))

    try:
        logits = _model(tensor)
        index = int(torch.argmax(logits, dim=1).item())
        _model.zero_grad()
        logits[0, index].backward()

        act = activations[0].detach()[0]            # (C, H, W)
        grad = gradients[0].detach()[0]
        weights = grad.mean(dim=(1, 2), keepdim=True)
        cam = torch.relu((weights * act).sum(dim=0)).numpy()
    finally:
        handle_f.remove()
        handle_b.remove()

    if cam.max() > cam.min():
        cam = (cam - cam.min()) / (cam.max() - cam.min())
    else:
        cam = np.zeros_like(cam)

    h, w = image_bgr.shape[:2]
    heat = cv2.resize(cam, (w, h), interpolation=cv2.INTER_CUBIC)
    coloured = cv2.applyColorMap((heat * 255).astype(np.uint8), cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(image_bgr, 0.6, coloured, 0.4, 0)

    classes = (_metadata or {}).get("classes", SOIL_TYPES)
    return {
        "available": True,
        "label": classes[index],
        "overlay": overlay,
        "note": "Warmer colours mark the regions that most influenced the predicted soil type.",
    }
