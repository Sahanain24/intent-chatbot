"""Predict intents with the trained model.

Usage:
    python predict.py "what's the weather tomorrow"
    python predict.py            # interactive mode
"""
import sys
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from transformers.utils import logging

logging.set_verbosity_error()
logging.disable_progress_bar()

MODEL_DIR = Path(__file__).resolve().parent / "intent_model"

tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR).eval()


def predict(text, top_k=3):
    """Return the top_k (intent, probability) pairs for a sentence."""
    enc = tokenizer(text, truncation=True, max_length=64, return_tensors="pt")
    with torch.no_grad():
        probs = model(**enc).logits.softmax(-1)[0]
    scores, ids = probs.topk(top_k)
    return [(model.config.id2label[i.item()], s.item()) for s, i in zip(scores, ids)]


def show(text):
    print(f"\n{text!r}")
    for label, score in predict(text):
        print(f"  {label:<25} {score:.3f}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        show(" ".join(sys.argv[1:]))
    else:
        print("Type a sentence (empty line to quit).")
        while line := input("> ").strip():
            show(line)
