"""Fine-tune DistilBERT on CLINC150 (plus) for intent classification.

Checkpoints go to ./checkpoints; the final model + tokenizer go to ./intent_model.
"""
import numpy as np
from datasets import load_dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    Trainer,
    TrainingArguments,
)

MODEL_NAME = "distilbert-base-uncased"
OUTPUT_DIR = "./intent_model"
CHECKPOINT_DIR = "./checkpoints"
MAX_LENGTH = 64  # CLINC utterances are short; 64 tokens covers them all

# Load CLINC150 dataset (train / validation / test)
dataset = load_dataset("clinc_oos", "plus")

label_names = dataset["train"].features["intent"].names
num_labels = len(label_names)
print(f"Number of intents: {num_labels}")
id2label = dict(enumerate(label_names))
label2id = {name: i for i, name in id2label.items()}

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)


def tokenize(batch):
    # No padding here: DataCollatorWithPadding pads each batch to its longest example.
    return tokenizer(batch["text"], truncation=True, max_length=MAX_LENGTH)


encoded = dataset.map(tokenize, batched=True, remove_columns=["text"])
encoded = encoded.rename_column("intent", "labels")

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME,
    num_labels=num_labels,
    id2label=id2label,
    label2id=label2id,
)


def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {"accuracy": float((preds == labels).mean())}


training_args = TrainingArguments(
    output_dir=CHECKPOINT_DIR,
    per_device_train_batch_size=32,
    per_device_eval_batch_size=64,
    num_train_epochs=4,
    learning_rate=5e-5,
    weight_decay=0.01,
    warmup_ratio=0.1,
    eval_strategy="epoch",
    save_strategy="epoch",
    save_total_limit=1,
    save_only_model=True,
    load_best_model_at_end=True,
    metric_for_best_model="accuracy",
    logging_steps=100,
    report_to="none",
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=encoded["train"],
    eval_dataset=encoded["validation"],
    processing_class=tokenizer,
    data_collator=DataCollatorWithPadding(tokenizer),
    compute_metrics=compute_metrics,
)

trainer.train()

# Save the best model + tokenizer so ./intent_model loads directly with from_pretrained
trainer.save_model(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"Model saved to {OUTPUT_DIR}")

test_metrics = trainer.evaluate(encoded["test"], metric_key_prefix="test")
print(f"Test accuracy: {test_metrics['test_accuracy']:.4f}")
