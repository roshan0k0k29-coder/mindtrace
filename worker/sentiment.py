from transformers import pipeline

MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"

_model = None


def _get_model():
    """Load the model once and reuse it (loading is slow)."""
    global _model
    if _model is None:
        _model = pipeline("sentiment-analysis", model=MODEL_NAME)
    return _model


def score_messages(texts):
    """
    Takes a list of message texts.
    Returns a list of the same length. Each item is a dict with
    label, score and model, or None if the text was empty.
    """
    results = [None] * len(texts)
    valid = [(i, t) for i, t in enumerate(texts) if t and t.strip()]

    if valid:
        outputs = _get_model()(
            [t for _, t in valid],
            truncation=True,   # cut very long messages instead of crashing
            max_length=512,
            batch_size=16,
        )
        for (i, _), out in zip(valid, outputs):
            results[i] = {
                "label": out["label"],
                "score": out["score"],
                "model": MODEL_NAME,
            }
    return results