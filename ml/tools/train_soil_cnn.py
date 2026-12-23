"""Train the soil-type CNN (Week 4).

WHAT YOU NEED BEFORE RUNNING THIS
---------------------------------
A labelled soil image dataset, one folder per soil type:

    dataset/raw/alluvial/*.jpg
    dataset/raw/arid/*.jpg
    dataset/raw/black/*.jpg
    dataset/raw/laterite/*.jpg
    dataset/raw/mountain/*.jpg
    dataset/raw/red/*.jpg
    dataset/raw/yellow/*.jpg

The dataset was obtained on 10 December 2026 (1,189 images, seven classes; source,
licence and citation in dataset/DATASET.md) and this script trained the deployed
EfficientNet-B0 model: 86.11% test accuracy, macro F1 0.80 (docs/MODEL_EVALUATION.md).
The images and weights are not committed. A model trained on generated placeholder
images tells you nothing about soil, so the script refuses to write weights from
such a run unless you pass --allow-smoke-test.

Aim for at least a few hundred images per class. Fewer than 30 per class and the
script stops, because the result would not be worth the electricity.

Two-stage transfer learning: the new classification head is trained first with
the backbone frozen, then the whole network is fine-tuned at a lower learning
rate. Metrics are reported on a held-out test split that the model never sees
during training.

Run:
    pip install -r requirements-ml.txt
    python ml/tools/train_soil_cnn.py --epochs-head 5 --epochs-full 10
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

MIN_PER_CLASS = 30


def main() -> int:
    parser = argparse.ArgumentParser(description="Train the soil-type classifier.")
    parser.add_argument("--raw", default=str(ROOT / "dataset" / "raw"))
    parser.add_argument("--architecture", choices=["resnet50", "efficientnet_b0"], default="resnet50")
    parser.add_argument("--epochs-head", type=int, default=5)
    parser.add_argument("--epochs-full", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr-head", type=float, default=1e-3)
    parser.add_argument("--lr-full", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42,
                        help="Seed for the stratified split, so runs are comparable.")
    parser.add_argument("--no-pretrained", action="store_true",
                        help="Start from random weights instead of ImageNet. Only useful for "
                             "testing the code path offline; results will be far worse.")
    parser.add_argument("--allow-smoke-test", action="store_true",
                        help="Write weights even when there are too few images. "
                             "Only for proving the code runs; the model is meaningless.")
    args = parser.parse_args()

    try:
        import numpy as np
        import torch
        import torch.nn as nn
        from torch.utils.data import DataLoader
        from torchvision import datasets, transforms
    except ImportError:
        print("PyTorch is not installed. Run:  pip install -r requirements-ml.txt")
        return 2

    from backend.app.services.soil_cnn import (INPUT_SIZE, METADATA_PATH, SOIL_TYPES,
                                               WEIGHTS_PATH, _build_model)

    raw_dir = Path(args.raw)
    if not raw_dir.is_dir():
        print(f"No dataset at {raw_dir}. See dataset/DATASET.md for the collection protocol.")
        return 1

    present = sorted(d.name for d in raw_dir.iterdir()
                     if d.is_dir() and any(d.iterdir()) and not d.name.startswith("."))
    if not present:
        print(f"{raw_dir} has no labelled sub-folders. Expected one per soil type: "
              f"{', '.join(SOIL_TYPES)}")
        return 1

    unexpected = [c for c in present if c not in SOIL_TYPES]
    if unexpected:
        print(f"Warning: folders not in the brief's seven soil types: {', '.join(unexpected)}")

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    train_tf = transforms.Compose([
        transforms.Resize((INPUT_SIZE + 32, INPUT_SIZE + 32)),
        transforms.RandomResizedCrop(INPUT_SIZE, scale=(0.7, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(),
        # Mild only: colour is the signal for soil type, so it must not be distorted.
        transforms.ColorJitter(brightness=0.12, contrast=0.12, saturation=0.05, hue=0.02),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    full = datasets.ImageFolder(str(raw_dir), transform=train_tf)
    counts = Counter(label for _, label in full.samples)
    classes = full.classes
    print(f"Found {len(full)} images across {len(classes)} classes:")
    for index, name in enumerate(classes):
        print(f"  {name:12s} {counts[index]:5d}")

    thin = [classes[i] for i, n in counts.items() if n < MIN_PER_CLASS]
    smoke = bool(thin)
    if smoke and not args.allow_smoke_test:
        print(f"\nToo few images in: {', '.join(thin)} (need at least {MIN_PER_CLASS} each).")
        print("Collect more, or pass --allow-smoke-test to exercise the code path without")
        print("producing a usable model.")
        return 1

    # Stratified split: 70/15/15 WITHIN each class, not across the pool.
    # Real soil datasets are imbalanced — here the largest class has 5.5x the
    # images of the smallest. A plain random permutation would leave the rare
    # classes with a handful of test images, or none, and the per-class scores
    # would swing from run to run for no reason connected to the model.
    targets = np.array(full.targets)
    rng = np.random.default_rng(args.seed)
    train_idx, val_idx, test_idx = [], [], []
    for class_index in range(len(classes)):
        members = np.where(targets == class_index)[0]
        rng.shuffle(members)
        n_c = len(members)
        n_tr, n_va = int(round(n_c * 0.7)), int(round(n_c * 0.15))
        train_idx.extend(members[:n_tr])
        val_idx.extend(members[n_tr:n_tr + n_va])
        test_idx.extend(members[n_tr + n_va:])
    splits = {
        "train": np.array(train_idx),
        "val": np.array(val_idx),
        "test": np.array(test_idx),
    }
    if min(len(v) for v in splits.values()) == 0:
        print("Not enough images to make train/validation/test splits.")
        return 1
    print(f"Split: {len(splits['train'])} train, {len(splits['val'])} validation, "
          f"{len(splits['test'])} test")

    eval_base = datasets.ImageFolder(str(raw_dir), transform=eval_tf)
    loaders = {
        "train": DataLoader(torch.utils.data.Subset(full, splits["train"].tolist()),
                            batch_size=args.batch_size, shuffle=True),
        "val": DataLoader(torch.utils.data.Subset(eval_base, splits["val"].tolist()),
                          batch_size=args.batch_size),
        "test": DataLoader(torch.utils.data.Subset(eval_base, splits["test"].tolist()),
                           batch_size=args.batch_size),
    }

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")
    pretrained = not args.no_pretrained
    print(f"Backbone: {args.architecture}, "
          f"{'ImageNet pretrained' if pretrained else 'random initialisation'}")
    model = _build_model(args.architecture, len(classes), pretrained=pretrained).to(device)
    # Weight the loss inversely to class frequency, so the rare classes are not
    # simply ignored in favour of always guessing the common ones.
    train_counts = np.bincount(targets[splits["train"]], minlength=len(classes))
    weights = torch.tensor(
        (train_counts.sum() / np.maximum(train_counts, 1) / len(classes)).astype("float32"),
        device=device)
    print("Class weights: " + ", ".join(
        f"{c} {w:.2f}" for c, w in zip(classes, weights.tolist())))
    criterion = nn.CrossEntropyLoss(weight=weights)

    def evaluate(loader) -> tuple[float, list[int], list[int]]:
        model.eval()
        correct = total = 0
        y_true: list[int] = []
        y_pred: list[int] = []
        with torch.no_grad():
            for x, y in loader:
                x, y = x.to(device), y.to(device)
                pred = model(x).argmax(dim=1)
                correct += (pred == y).sum().item()
                total += y.numel()
                y_true += y.cpu().tolist()
                y_pred += pred.cpu().tolist()
        return (correct / total if total else 0.0), y_true, y_pred

    def run(epochs: int, lr: float, stage: str) -> float:
        best = 0.0
        best_state = None
        optimiser = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr)
        for epoch in range(1, epochs + 1):
            model.train()
            running = 0.0
            for x, y in loaders["train"]:
                x, y = x.to(device), y.to(device)
                optimiser.zero_grad()
                loss = criterion(model(x), y)
                loss.backward()
                optimiser.step()
                running += loss.item() * y.numel()
            accuracy, _, _ = evaluate(loaders["val"])
            print(f"  [{stage}] epoch {epoch}/{epochs}  "
                  f"loss {running / max(len(splits['train']), 1):.4f}  val acc {accuracy:.4f}")
            if accuracy >= best:
                best = accuracy
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        if best_state:
            model.load_state_dict(best_state)
        return best

    # Stage 1: new head only.
    for param in model.parameters():
        param.requires_grad = False
    head = model.fc if hasattr(model, "fc") else model.classifier
    for param in head.parameters():
        param.requires_grad = True
    print("\nStage 1: training the classification head")
    run(args.epochs_head, args.lr_head, "head")

    # Stage 2: whole network, lower learning rate.
    for param in model.parameters():
        param.requires_grad = True
    print("\nStage 2: fine-tuning the whole network")
    best_val = run(args.epochs_full, args.lr_full, "full")

    test_accuracy, y_true, y_pred = evaluate(loaders["test"])
    print(f"\nHeld-out test accuracy: {test_accuracy:.4f}")

    macro_f1 = None
    report = None
    try:
        from sklearn.metrics import classification_report, f1_score

        # labels= is required: a small or imbalanced test split may not contain
        # every class, and without it the report rejects the class name list.
        all_labels = list(range(len(classes)))
        macro_f1 = float(f1_score(y_true, y_pred, labels=all_labels, average="macro",
                                  zero_division=0))
        report = classification_report(y_true, y_pred, labels=all_labels, target_names=classes,
                                       zero_division=0, output_dict=True)
        print(f"Macro F1: {macro_f1:.4f}\n")
        print(classification_report(y_true, y_pred, labels=all_labels, target_names=classes,
                                    zero_division=0))

        missing = sorted(set(all_labels) - set(y_true))
        if missing:
            print("Note: the test split contains no examples of "
                  f"{', '.join(classes[i] for i in missing)}. Collect more images for those "
                  "classes before trusting the per-class scores.")
    except ImportError:
        pass

    WEIGHTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), WEIGHTS_PATH)
    METADATA_PATH.write_text(json.dumps({
        "architecture": args.architecture,
        "pretrained_backbone": pretrained,
        "classes": classes,
        "input_size": INPUT_SIZE,
        "trained_on_real_data": not smoke,
        "warning": ("SMOKE TEST ONLY - trained on too few images to mean anything. "
                    "Do not quote these metrics." if smoke else
                    "Trained on the dataset in dataset/raw. Record its source and licence "
                    "in dataset/DATASET.md before quoting these metrics."),
        "images": {"total": len(full),
                   "per_class": {classes[i]: counts[i] for i in range(len(classes))}},
        "splits": {k: len(v) for k, v in splits.items()},
        "epochs": {"head": args.epochs_head, "full": args.epochs_full},
        "metrics": {
            "best_validation_accuracy": round(best_val, 4),
            "test_accuracy": round(test_accuracy, 4),
            "macro_f1": round(macro_f1, 4) if macro_f1 is not None else None,
            "per_class_f1": ({c: round(report[c]["f1-score"], 4) for c in classes}
                             if report else None),
        },
        "seed": args.seed,
    }, indent=2), encoding="utf-8")

    print(f"\nSaved weights to  {WEIGHTS_PATH}")
    print(f"Saved metadata to {METADATA_PATH}")
    if smoke:
        print("\nSMOKE TEST: far too few images. These weights prove the code runs and "
              "nothing else.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
