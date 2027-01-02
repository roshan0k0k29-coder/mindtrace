MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"
MAX_MODEL_TOKENS = 512
SCORE_BATCH_SIZE = 16

_model = None


def _get_model():
    """Load the model once and reuse it (loading is slow)."""
    global _model
    if _model is None:
        try:
            from transformers import pipeline
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "HuggingFace support is missing. Install dependencies with "
                "'python3 -m pip install -r worker/requirements.txt'"
            ) from exc
        _model = pipeline("sentiment-analysis", model=MODEL_NAME)
    return _model


def _split_text(text):
    """Split text by tokenizer units, preserving every part of the message."""
    if not text or not text.strip():
        return [text]

    classifier = _get_model()
    tokenizer = getattr(classifier, "tokenizer", None)
    if tokenizer is None:
        raise RuntimeError("Sentiment pipeline is missing its tokenizer")

    model_limit = getattr(tokenizer, "model_max_length", MAX_MODEL_TOKENS)
    if not isinstance(model_limit, int) or model_limit <= 0:
        model_limit = MAX_MODEL_TOKENS
    model_limit = min(model_limit, MAX_MODEL_TOKENS)

    reserve_special_tokens = tokenizer.num_special_tokens_to_add(pair=False)
    chunk_token_limit = max(1, model_limit - reserve_special_tokens)
    token_ids = tokenizer.encode(text, add_special_tokens=False, truncation=False)
    if len(token_ids) <= chunk_token_limit:
        return [text]

    chunks = []
    for start in range(0, len(token_ids), chunk_token_limit):
        chunk = tokenizer.decode(
            token_ids[start:start + chunk_token_limit],
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        )
        if chunk.strip():
            chunks.append(chunk)
    return chunks or [text]


def _aggregate_chunk_results(chunk_results):
    """Aggregate chunk predictions into one score for a source message."""
    if not chunk_results:
        return None

    scores_by_label = {}
    counts_by_label = {}
    for result in chunk_results:
        label = str(result["label"]).lower()
        score = float(result["score"])
        scores_by_label[label] = scores_by_label.get(label, 0.0) + score
        counts_by_label[label] = counts_by_label.get(label, 0) + 1

    averages = {
        label: scores_by_label[label] / counts_by_label[label]
        for label in scores_by_label
    }
    label = max(averages, key=averages.get)
    return {
        "label": label,
        "score": averages[label],
        "model": MODEL_NAME,
    }


def score_messages(texts, batch_size=SCORE_BATCH_SIZE):
    """
    Takes a list of message texts.
    Returns a list of the same length. Each item is a dict with
    label, score and model, or None if the text was empty.
    """
    if not isinstance(texts, list):
        raise TypeError("texts must be a list")
    if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size <= 0:
        raise ValueError("batch_size must be a positive integer")
    for message_index, text in enumerate(texts):
        if text is not None and not isinstance(text, str):
            raise TypeError(f"texts[{message_index}] must be a string or None")

    results = [None] * len(texts)
    chunks = []
    chunk_owners = []

    for message_index, text in enumerate(texts):
        if not text or not text.strip():
            results[message_index] = {
                "label": "neutral",
                "score": 0.0,
                "model": MODEL_NAME,
            }
            continue

        message_chunks = _split_text(text)
        for chunk in message_chunks:
            chunks.append(chunk)
            chunk_owners.append(message_index)

    if chunks:
        classifier = _get_model()
        chunk_outputs = []
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start:start + batch_size]
            batch_outputs = classifier(
                batch,
                truncation=True,
                max_length=MAX_MODEL_TOKENS,
                batch_size=batch_size,
            )
            if not isinstance(batch_outputs, list) or len(batch_outputs) != len(batch):
                raise RuntimeError(
                    "Sentiment pipeline returned an unexpected number of results"
                )
            chunk_outputs.extend(batch_outputs)

        chunks_by_message = {}
        for owner, output in zip(chunk_owners, chunk_outputs):
            chunks_by_message.setdefault(owner, []).append(output)

        for message_index, message_results in chunks_by_message.items():
            results[message_index] = _aggregate_chunk_results(message_results)

    return results