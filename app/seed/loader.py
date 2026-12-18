"""Seed loader: reads the compact text data files in app/seed and inserts missing rows.

Text formats (one item per line, fields separated by "|", lines starting with "#" are comments):
  vocab_*.py            DATA = {"A1": "word|pos|theme|tamil|pronunciation_ta|example", ...}
  questions_*.py        DATA = {"A1": {"placement": "topic|prompt|A|B|C|D|answer letter|explanation"}}
  grammar_exercises.py  ITEMS = "level|topic|prompt|A|B|C|D|answer letter|explanation"
  passages_*.py         TEXT with blocks:  #LEVEL|Title|theme   paragraph lines   $ word=tamil; ...
                        ? question|A|B|C|D|answer letter|explanation
  lessons.py            LESSONS = [ {...}, ... ]
Every item has a natural key (for example word + type), so sync_* functions only add what is missing.
"""
import importlib
import logging

from app import database
from app.constants import LEVELS
from app.models.content import Lesson, Passage, PassageQuestion, Question, Word
from app.topics import TOPICS

log = logging.getLogger("linguamind.seed")

VOCAB_MODULES = ("vocab_a1", "vocab_a2", "vocab_b1", "vocab_b2", "vocab_c")
QUESTION_MODULES = ("questions_a", "questions_b", "questions_c")
PASSAGE_MODULES = ("passages_a", "passages_b", "passages_c")
GRAMMAR_MODULE = "grammar_exercises"
LESSON_MODULE = "lessons"
KINDS = ("placement", "practice", "grammar")
LETTERS = "ABCD"


def _load(name):
    """Import app/seed/<name>.py. A broken file is logged loudly but never stops the app."""
    try:
        return importlib.import_module(f"app.seed.{name}")
    except Exception as exc:  # noqa: BLE001
        log.error("Seed file app/seed/%s.py could not be loaded: %s", name, exc)
        return None


def _lines(text):
    for raw in (text or "").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            yield line


def _clip(value, size):
    return (value or "").strip()[:size]


# ----------------------------------------------------------------------------- words
def _parse_word(line, level, where):
    parts = [part.strip() for part in line.split("|")]
    if len(parts) != 6 or not all(parts):
        log.warning("%s: bad word line (%s fields): %s", where, len(parts), line[:70])
        return None
    word, pos, topic, tamil, pron, example = parts
    return {
        "word": _clip(word, 80),
        "pos": _clip(pos, 20),
        "level": level,
        "topic": _clip(topic, 40),
        "tamil": _clip(tamil, 200),
        "pronunciation_ta": _clip(pron, 200),
        "example": _clip(example, 300),
    }


def sync_words(db):
    existing = {(word.lower(), pos) for word, pos in db.query(Word.word, Word.pos).all()}
    new_rows = []
    for name in VOCAB_MODULES:
        module = _load(name)
        if module is None:
            continue
        for level in LEVELS:
            for line in _lines(module.DATA.get(level, "")):
                item = _parse_word(line, level, f"{name}/{level}")
                if item is None:
                    continue
                key = (item["word"].lower(), item["pos"])
                if key in existing:
                    continue
                existing.add(key)
                new_rows.append(Word(**item))
    db.add_all(new_rows)
    return len(new_rows)


# -------------------------------------------------------------------------- questions
def _build_question(parts, level, kind, where):
    """parts = topic, prompt, A, B, C, D, answer letter, explanation."""
    topic, prompt, a, b, c, d, answer, explanation = parts
    if topic not in TOPICS:
        log.warning("%s: unknown topic '%s' in: %s", where, topic, prompt[:50])
        return None
    if len(answer) != 1 or answer.upper() not in LETTERS:
        log.warning("%s: bad answer letter '%s' in: %s", where, answer, prompt[:50])
        return None
    options = [a, b, c, d]
    if not all(options) or len({o.lower() for o in options}) < 4:
        log.warning("%s: options are empty or repeated in: %s", where, prompt[:50])
        return None
    return {
        "kind": kind,
        "level": level,
        "topic": topic,
        "prompt": _clip(prompt, 500),
        "option_a": _clip(a, 200),
        "option_b": _clip(b, 200),
        "option_c": _clip(c, 200),
        "option_d": _clip(d, 200),
        "correct_index": LETTERS.index(answer.upper()),
        "explanation": _clip(explanation, 500),
        "tamil_hint": _clip(TOPICS[topic][2], 400),
    }


def _parse_question(line, level, kind, where):
    parts = [part.strip() for part in line.split("|")]
    if len(parts) != 8:
        log.warning("%s: bad question line (%s fields): %s", where, len(parts), line[:70])
        return None
    return _build_question(parts, level, kind, where)


def sync_questions(db):
    existing = {(k, lv, p) for k, lv, p in db.query(Question.kind, Question.level, Question.prompt).all()}
    new_rows = []

    def add(item):
        if item is None:
            return
        key = (item["kind"], item["level"], item["prompt"])
        if key not in existing:
            existing.add(key)
            new_rows.append(Question(**item))

    for name in QUESTION_MODULES:
        module = _load(name)
        if module is None:
            continue
        for level in LEVELS:
            for kind in ("placement", "practice"):
                for line in _lines(module.DATA.get(level, {}).get(kind, "")):
                    add(_parse_question(line, level, kind, f"{name}/{level}/{kind}"))

    grammar = _load(GRAMMAR_MODULE)
    if grammar is not None:
        for line in _lines(grammar.ITEMS):
            parts = [part.strip() for part in line.split("|")]
            if len(parts) != 9 or parts[0] not in LEVELS:
                log.warning("%s: bad grammar line (%s fields): %s", GRAMMAR_MODULE, len(parts), line[:70])
                continue
            add(_build_question(parts[1:], parts[0], "grammar", GRAMMAR_MODULE))

    db.add_all(new_rows)
    return len(new_rows)


# --------------------------------------------------------------------------- passages
def parse_passages(text, where):
    """Turn a passages text block into a list of dicts (see the module docstring for the format)."""
    passages = []
    current = None
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if current:
                passages.append(current)
            head = [part.strip() for part in line[1:].split("|")]
            if len(head) != 3 or head[0] not in LEVELS or not head[1]:
                log.warning("%s: bad passage header: %s", where, line[:70])
                current = None
                continue
            current = {
                "level": head[0],
                "title": head[1],
                "topic": head[2],
                "paragraphs": [],
                "glossary": [],
                "questions": [],
            }
        elif current is None:
            continue
        elif line.startswith("$"):
            for item in line[1:].split(";"):
                english, sep, tamil = item.partition("=")
                if sep and english.strip() and tamil.strip():
                    current["glossary"].append(f"{english.strip()} = {tamil.strip()}")
        elif line.startswith("?"):
            parts = [part.strip() for part in line[1:].split("|")]
            if len(parts) != 7:
                log.warning("%s: bad passage question in '%s': %s", where, current["title"], line[:60])
                continue
            prompt, a, b, c, d, answer, explanation = parts
            options = [a, b, c, d]
            if (
                len(answer) != 1
                or answer.upper() not in LETTERS
                or not all(options)
                or len({o.lower() for o in options}) < 4
            ):
                log.warning("%s: invalid passage question in '%s': %s", where, current["title"], prompt[:50])
                continue
            current["questions"].append((prompt, options, LETTERS.index(answer.upper()), explanation))
        else:
            current["paragraphs"].append(line)
    if current:
        passages.append(current)
    return passages


def sync_passages(db):
    existing = {title.lower() for (title,) in db.query(Passage.title).all()}
    added = 0
    for name in PASSAGE_MODULES:
        module = _load(name)
        if module is None:
            continue
        for item in parse_passages(module.TEXT, name):
            if item["title"].lower() in existing or not item["paragraphs"]:
                continue
            existing.add(item["title"].lower())
            body = "\n\n".join(item["paragraphs"])
            row = Passage(
                title=_clip(item["title"], 150),
                level=item["level"],
                topic=_clip(item["topic"], 40),
                body=body,
                glossary="\n".join(item["glossary"]),
                word_count=len(body.split()),
            )
            for position, (prompt, options, correct, explanation) in enumerate(item["questions"], start=1):
                row.questions.append(
                    PassageQuestion(
                        prompt=_clip(prompt, 500),
                        option_a=_clip(options[0], 200),
                        option_b=_clip(options[1], 200),
                        option_c=_clip(options[2], 200),
                        option_d=_clip(options[3], 200),
                        correct_index=correct,
                        explanation=_clip(explanation, 500),
                        position=position,
                    )
                )
            db.add(row)
            added += 1
    return added


# ---------------------------------------------------------------------------- lessons
def sync_lessons(db):
    module = _load(LESSON_MODULE)
    if module is None:
        return 0
    existing = {title.lower() for (title,) in db.query(Lesson.title).all()}
    added = 0
    for position, item in enumerate(module.LESSONS, start=1):
        title = _clip(item.get("title"), 120)
        if not title or title.lower() in existing:
            continue
        if item.get("topic") not in TOPICS or item.get("level") not in LEVELS:
            log.warning("lessons: bad topic or level in lesson '%s'", title)
            continue
        existing.add(title.lower())
        db.add(
            Lesson(
                title=title,
                title_ta=_clip(item.get("title_ta"), 160),
                level=item["level"],
                topic=item["topic"],
                summary=_clip(item.get("summary"), 300),
                body=(item.get("body") or "").strip(),
                examples="\n".join(item.get("examples", [])),
                tamil_tip=(item.get("tamil_tip") or "").strip(),
                position=position,
            )
        )
        added += 1
    return added


# ------------------------------------------------------------------------ entry points
STEPS = (
    ("words", Word, sync_words),
    ("questions", Question, sync_questions),
    ("passages", Passage, sync_passages),
    ("lessons", Lesson, sync_lessons),
)


def sync_all():
    """Add every seed item that is missing (used by the admin 'Add missing seed items' button)."""
    counts = {}
    with database.SessionLocal() as db:
        for label, _model, function in STEPS:
            counts[label] = function(db)
        db.commit()
    log.info("Seed top-up finished: %s", counts)
    return counts


def seed_if_empty():
    """On startup: fill every content table that is completely empty."""
    for label, model, function in STEPS:
        try:
            with database.SessionLocal() as db:
                if db.query(model.id).first() is not None:
                    log.info("Seed: %s already exist - skipped.", label)
                    continue
                added = function(db)
                db.commit()
                log.info("Seed: added %s %s.", added, label)
        except Exception:  # noqa: BLE001 - a seed problem must never stop the website
            log.exception("Seed step '%s' failed", label)
