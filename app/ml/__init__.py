"""Local machine learning for LinguaMind (scikit-learn only, no external AI service)."""


def log(message):
    # Plain print so the line always shows up in the Render logs.
    print(f"[LinguaMind ML] {message}", flush=True)
