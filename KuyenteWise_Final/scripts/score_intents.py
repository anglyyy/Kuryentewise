"""Score the intent classifier on questions it was NOT trained on.

Usage (from the KuyenteWise_Final folder):
    python scripts/score_intents.py [path/to/questions.csv]

The CSV needs two columns: question,intent. Collect the questions from classmates
(English, Bisaya, Tagalog or mixed) and label each with its correct intent. Do NOT
copy these questions into utils/ai_engine.py TRAINING, or the score is no longer a
fair held-out test. The valid intents are the keys of TRAINING (e.g. biggest, bill,
forecast, save, other).
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.ai_engine import CONFIDENCE_THRESHOLD, TRAINING, _classifier  # noqa: E402

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "tests" / "intent_test_questions.csv"
data = pd.read_csv(path).dropna()
if data.empty:
    sys.exit(f"No questions found in {path}. Add rows as: question,intent")
unknown = sorted(set(data.intent) - set(TRAINING))
if unknown:
    sys.exit(f"Unknown intents in {path}: {unknown}. Valid intents: {sorted(TRAINING)}")

model, x, y = _classifier()
model.fit(x, y)
proba = model.predict_proba(data.question)
guess = model.classes_[proba.argmax(axis=1)]
confidence = proba.max(axis=1)
data = data.assign(predicted=guess, confidence=confidence.round(2))
unsure = confidence < CONFIDENCE_THRESHOLD

print(f"Questions scored: {len(data)}")
print(f"Accuracy (top intent, ignoring the threshold): {(data.predicted == data.intent).mean():.1%}")
print(f"Asked to rephrase (confidence < {CONFIDENCE_THRESHOLD}): {unsure.mean():.1%}")
print(f"Answered with the right intent: {((data.predicted == data.intent) & ~unsure).mean():.1%}")
print("\nPer-intent report:")
print(classification_report(data.intent, data.predicted, zero_division=0))
labels = sorted(set(data.intent) | set(data.predicted))
print("Confusion matrix (rows = true intent, columns = predicted):")
print(pd.DataFrame(confusion_matrix(data.intent, data.predicted, labels=labels), index=labels, columns=labels))
wrong = data[data.predicted != data.intent]
if not wrong.empty:
    print("\nMisclassified questions:")
    print(wrong[["question", "intent", "predicted", "confidence"]].to_string(index=False))
