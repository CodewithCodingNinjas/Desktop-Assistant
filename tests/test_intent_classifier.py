"""Unit tests for the on-device intent classifier (learning/intent_classifier.py)."""
import intent_classifier as ic
from intent_classifier import IntentClassifier, evaluate_dataset

_SEED = {
    "volume_up": ["increase volume", "turn up the volume", "louder", "volume up"],
    "greeting": ["hello", "hi there", "hey", "good morning"],
    "time": ["what time is it", "current time", "tell me the time", "what's the time"],
}


def test_train_and_predict(tmp_path):
    clf = IntentClassifier(model_dir=str(tmp_path))
    assert clf.train_initial(_SEED)
    assert clf.is_ready

    label, conf = clf.predict("raise the volume")
    assert label == "volume_up"
    assert 0.0 <= conf <= 1.0


def test_predict_unfitted_returns_none(tmp_path):
    clf = IntentClassifier(model_dir=str(tmp_path))
    label, conf = clf.predict("anything")
    assert label is None and conf == 0.0


def test_learn_and_persist_roundtrip(tmp_path):
    clf = IntentClassifier(model_dir=str(tmp_path))
    clf.train_initial(_SEED)
    assert clf.learn("crank it up", "volume_up")

    # A fresh instance pointed at the same dir must reload the persisted model.
    reloaded = IntentClassifier(model_dir=str(tmp_path))
    assert reloaded.load()
    assert reloaded.is_ready
    assert ("crank it up", "volume_up") in reloaded.training_pairs()


def test_duplicate_learn_is_idempotent(tmp_path):
    clf = IntentClassifier(model_dir=str(tmp_path))
    clf.train_initial(_SEED)
    before = len(clf.training_pairs())
    clf.learn("louder", "volume_up")     # already present
    assert len(clf.training_pairs()) == before


def test_evaluate_dataset_metrics_shape():
    texts, labels = [], []
    for lab, phrases in _SEED.items():
        for p in phrases:
            texts.append(p)
            labels.append(lab)
    r = evaluate_dataset(texts, labels)
    assert 0.0 <= r["accuracy"] <= 1.0
    assert 0.0 <= r["macro_f1"] <= 1.0
    assert r["n"] == len(texts)
    assert r["n_classes"] == len(_SEED)
    assert any(abs(row["threshold"] - 0.45) < 1e-9 for row in r["threshold_sweep"])
