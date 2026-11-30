"""Campaign III: held-out evaluation of the CIFAR-100 repo's committed distilled student.

Finding that motivates this: hybrid_training/src/dataset.py trains on `load_dataset("cifar10")` despite its
CIFAR-100 naming, and the teacher is an ImageNet ResNet-18 with a NEW, untrained 100-way head. This script measures
what the committed `student_final.pth` (ResNet-18, 100 outputs) actually learned, on the official CIFAR-10 test batch
shipped in the repo (10,000 images never used for training), with the training script's own preprocessing.
Reports top-1 accuracy over all 100 outputs and restricted to the 10 CIFAR-10 classes; chance is 10 %.
"""
import argparse
import hashlib
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn


class BasicBlock(nn.Module):
    """torchvision ResNet BasicBlock, reproduced with identical parameter names (no ARM64 torchvision wheel exists)."""
    def __init__(self, cin, cout, stride=1):
        super().__init__()
        self.conv1 = nn.Conv2d(cin, cout, 3, stride, 1, bias=False); self.bn1 = nn.BatchNorm2d(cout)
        self.conv2 = nn.Conv2d(cout, cout, 3, 1, 1, bias=False); self.bn2 = nn.BatchNorm2d(cout)
        self.relu = nn.ReLU(inplace=True)
        self.downsample = (nn.Sequential(nn.Conv2d(cin, cout, 1, stride, bias=False), nn.BatchNorm2d(cout))
                           if stride != 1 or cin != cout else None)

    def forward(self, x):
        idt = x if self.downsample is None else self.downsample(x)
        out = self.relu(self.bn1(self.conv1(x)))
        return self.relu(self.bn2(self.conv2(out)) + idt)


class ResNet18(nn.Module):
    def __init__(self, num_classes):
        super().__init__()
        self.conv1 = nn.Conv2d(3, 64, 7, 2, 3, bias=False); self.bn1 = nn.BatchNorm2d(64); self.relu = nn.ReLU(inplace=True)
        self.maxpool = nn.MaxPool2d(3, 2, 1)
        chans = [64, 128, 256, 512]
        layers, cin = [], 64
        for i, c in enumerate(chans):
            layers.append(nn.Sequential(BasicBlock(cin, c, 1 if i == 0 else 2), BasicBlock(c, c)))
            cin = c
        self.layer1, self.layer2, self.layer3, self.layer4 = layers
        self.avgpool = nn.AdaptiveAvgPool2d(1); self.fc = nn.Linear(512, num_classes)

    def forward(self, x):
        x = self.maxpool(self.relu(self.bn1(self.conv1(x))))
        x = self.layer4(self.layer3(self.layer2(self.layer1(x))))
        return self.fc(torch.flatten(self.avgpool(x), 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    from PIL import Image

    ckpt = a.repo / "hybrid_training" / "student_final.pth"
    state = torch.load(ckpt, map_location="cpu")
    state = {k[len("model."):] if k.startswith("model.") else k: v for k, v in state.items()}  # StudentModel wraps .model
    n_out = state["fc.weight"].shape[0]  # committed checkpoint's own head size (10), not the current script's 100
    model = ResNet18(n_out)
    model.load_state_dict(state, strict=True)  # strict: proves the architecture is exactly torchvision's resnet18
    model.eval()
    torch.set_num_threads(4)
    batch = pickle.load(open(a.repo / "hybrid_training" / "data" / "cifar-10-batches-py" / "test_batch", "rb"), encoding="bytes")
    x = batch[b"data"].reshape(-1, 3, 32, 32).transpose(0, 2, 3, 1)
    y = np.array(batch[b"labels"])
    if a.limit:
        x, y = x[: a.limit], y[: a.limit]
    mean, std = np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225])

    def tf(img):  # == transforms.Resize((224,224)) (bilinear) + ToTensor + Normalize, as in dataset.py
        arr = np.asarray(img.resize((224, 224), Image.BILINEAR), dtype=np.float32) / 255.0
        return torch.from_numpy(((arr - mean) / std).transpose(2, 0, 1).astype(np.float32))
    preds100, preds10 = [], []
    t0 = time.perf_counter()
    with torch.no_grad():
        for i in range(0, len(x), 100):
            xb = torch.stack([tf(Image.fromarray(img)) for img in x[i:i + 100]])
            logits = model(xb)
            preds100.append(logits.argmax(1).numpy())
            preds10.append(logits[:, :10].argmax(1).numpy())
    p100, p10 = np.concatenate(preds100), np.concatenate(preds10)
    acc100, acc10 = float((p100 == y).mean()), float((p10 == y).mean())
    n = len(y)
    se = lambda p: (p * (1 - p) / n) ** 0.5
    out = dict(checkpoint_head_outputs=int(n_out), checkpoint_sha256=hashlib.sha256(ckpt.read_bytes()).hexdigest(), n_test=n, chance=0.10,
               top1_all_100_outputs=acc100, top1_all_100_outputs_ci95=[acc100 - 1.96 * se(acc100), acc100 + 1.96 * se(acc100)],
               top1_first_10_outputs=acc10, top1_first_10_outputs_ci95=[acc10 - 1.96 * se(acc10), acc10 + 1.96 * se(acc10)],
               predicted_outside_10_classes=float((p100 >= 10).mean()),
               per_class_accuracy={int(c): float((p10[y == c] == c).mean()) for c in range(10)}, seconds=time.perf_counter() - t0,
               protocol_findings=["training loads CIFAR-10 (load_dataset('cifar10')) though named CIFAR-100",
                                  "teacher = ImageNet ResNet-18 with an untrained, newly initialised 100-class head",
                                  f"committed student_final.pth has a {int(n_out)}-way head, i.e. it was produced by a different version than the current 100-class script"])
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(out, indent=1))
    print(json.dumps({"steps": 0, "native_counter": "heldout_evaluation", "environment_interactions": n}))


if __name__ == "__main__":
    main()
