"""Admin content management: one generic list / add / edit / hide / delete flow for every content type.

Each content type is described by an Entity (fields, list columns, filters). All database access uses
the ORM, every form is CSRF protected and every value is validated on the server.
"""
import logging
import math
import re
from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional
from urllib.parse import parse_qsl, urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app import database
from app.auth import flash, require_admin
from app.constants import LEVEL_INFO, LEVELS
from app.database import get_db
from app.models.content import Lesson, Passage, PassageQuestion, Question, Word
from app.security import verify_csrf
from app.seed.loader import KINDS, sync_all
from app.topics import topic_choices, topic_hint
from app.validators import clean_text
from app.web import render

log = logging.getLogger("linguamind.admin_content")

# Every route in this router needs an admin; others get the 403 page.
router = APIRouter(prefix="/admin/content", dependencies=[Depends(require_admin)])

PER_PAGE = 20
TAMIL_RE = re.compile("[\u0b80-\u0bff]")
MAX_ID = 2_000_000_000

LEVEL_CHOICES = [(lv, f"{lv} · {LEVEL_INFO[lv][0]}") for lv in LEVELS]
KIND_CHOICES = [("placement", "Placement test"), ("practice", "Practice"), ("grammar", "Grammar exercise")]
OPTION_CHOICES = [(0, "A"), (1, "B"), (2, "C"), (3, "D")]
POS_CHOICES = [
    (p, p)
    for p in (
        "noun", "verb", "adjective", "adverb", "preposition", "pronoun",
        "conjunction", "determiner", "phrase", "interjection",
    )
]
STATUS_CHOICES = [("active", "Visible"), ("hidden", "Hidden")]


# ------------------------------------------------------------------ entity description
@dataclass
class F:
    """One form field."""

    name: str
    label: str
    kind: str = "text"  # text | textarea | select | int | bool
    required: bool = True
    max_len: int = 255
    choices: Any = None  # list of (value, label) or a function(db) that returns such a list
    as_int: bool = False
    min_value: int = 0
    max_value: int = 100000
    rows: int = 4
    hint: str = ""
    tamil: bool = False  # text must contain Tamil letters


@dataclass
class Entity:
    key: str
    model: Any
    title: str
    singular: str
    tamil: str
    fields: List[F]
    columns: List[tuple]
    search: List[str]
    filters: List[str]
    order: List[str]
    defaults: dict = field(default_factory=dict)
    validate: Optional[Callable] = None
    links: list = field(default_factory=list)


def _passage_choices(db):
    rows = db.query(Passage.id, Passage.level, Passage.title).order_by(Passage.level, Passage.title).all()
    return [(pid, f"#{pid} · {level} · {title}") for pid, level, title in rows]


def _check_options(values, errors):
    options = [values["option_a"], values["option_b"], values["option_c"], values["option_d"]]
    if len({o.lower() for o in options}) < 4:
        errors["option_a"] = "The four answer options must be different from each other."


def _validate_question(values, errors):
    _check_options(values, errors)
    if not values.get("tamil_hint"):
        values["tamil_hint"] = topic_hint(values.get("topic", ""))  # default Tamil hint from the topic


def _validate_passage(values, errors):
    words = len(values["body"].split())
    if words < 20:
        errors["body"] = "The passage needs at least 20 words."
    lines = [ln.strip() for ln in values.get("glossary", "").splitlines() if ln.strip()]
    for line in lines:
        left, sep, right = line.partition("=")
        if not sep or not left.strip() or not right.strip():
            errors["glossary"] = f'Each line must look like: word = தமிழ். Problem line: "{line[:40]}"'
            break
    values["glossary"] = "\n".join(lines)
    values["word_count"] = words


def _option_fields():
    return [
        F("option_a", "Option A", max_len=200),
        F("option_b", "Option B", max_len=200),
        F("option_c", "Option C", max_len=200),
        F("option_d", "Option D", max_len=200),
        F("correct_index", "Correct answer", "select", choices=OPTION_CHOICES, as_int=True),
    ]


ENTITIES = {
    e.key: e
    for e in (
        Entity(
            key="lessons", model=Lesson, title="Lessons", singular="lesson", tamil="பாடங்கள்",
            fields=[
                F("title", "Title", max_len=120),
                F("title_ta", "Title in Tamil", max_len=160, tamil=True),
                F("level", "Level", "select", choices=LEVEL_CHOICES),
                F("topic", "Grammar topic", "select", choices=topic_choices),
                F("summary", "One-line summary", max_len=300),
                F("body", "Lesson text", "textarea", max_len=4000, rows=8),
                F("examples", "Example sentences (one per line)", "textarea", max_len=1500, rows=4),
                F("tamil_tip", "Tamil tip", "textarea", required=False, max_len=1200, rows=3, tamil=True),
                F("position", "Order number", "int", required=False, max_value=9999),
                F("is_active", "Visible to learners", "bool"),
            ],
            columns=[("title", "Title"), ("level", "Level"), ("topic", "Topic"), ("position", "Order")],
            search=["title", "title_ta", "summary"], filters=["level", "topic", "status"],
            order=["position", "id"], defaults={"level": "A1", "position": 0, "is_active": True},
        ),
        Entity(
            key="words", model=Word, title="Vocabulary words", singular="word", tamil="சொற்கள்",
            fields=[
                F("word", "English word", max_len=80),
                F("pos", "Part of speech", "select", choices=POS_CHOICES),
                F("level", "Level", "select", choices=LEVEL_CHOICES),
                F("topic", "Theme", max_len=40, hint="For example: family, food, travel, work."),
                F("tamil", "Tamil meaning", max_len=200, tamil=True),
                F("pronunciation_ta", "Pronunciation in Tamil letters", max_len=200, tamil=True),
                F("example", "Example sentence", max_len=300),
                F("is_active", "Visible to learners", "bool"),
            ],
            columns=[("word", "Word"), ("pos", "Type"), ("level", "Level"), ("tamil", "Tamil")],
            search=["word", "tamil", "topic"], filters=["level", "topic", "status"],
            order=["level", "word"], defaults={"level": "A1", "pos": "noun", "is_active": True},
        ),
        Entity(
            key="questions", model=Question, title="Questions", singular="question", tamil="கேள்விகள்",
            fields=[
                F("kind", "Used for", "select", choices=KIND_CHOICES),
                F("level", "Level", "select", choices=LEVEL_CHOICES),
                F("topic", "Topic", "select", choices=topic_choices),
                F("prompt", "Question text", "textarea", max_len=500, rows=3, hint="Use ___ for the blank."),
                *_option_fields(),
                F("explanation", "Explanation (simple English)", "textarea", max_len=500, rows=3),
                F("tamil_hint", "Tamil hint", "textarea", required=False, max_len=400, rows=2, tamil=True,
                  hint="Leave empty to use the standard hint of the topic."),
                F("is_active", "Visible to learners", "bool"),
            ],
            columns=[("prompt", "Question"), ("kind", "Type"), ("level", "Level"), ("topic", "Topic")],
            search=["prompt", "explanation"], filters=["kind", "level", "topic", "status"],
            order=["level", "kind", "id"],
            defaults={"kind": "practice", "level": "A1", "is_active": True}, validate=_validate_question,
        ),
        Entity(
            key="passages", model=Passage, title="Reading passages", singular="passage", tamil="வாசிப்புப் பகுதிகள்",
            fields=[
                F("title", "Title", max_len=150),
                F("level", "Level", "select", choices=LEVEL_CHOICES),
                F("topic", "Theme", max_len=40, hint="For example: family, travel, health."),
                F("body", "Passage text", "textarea", max_len=6000, rows=12,
                  hint="Leave an empty line between paragraphs."),
                F("glossary", "Tamil word list (one 'word = தமிழ்' per line)", "textarea", required=False,
                  max_len=3000, rows=6),
                F("is_active", "Visible to learners", "bool"),
            ],
            columns=[("title", "Title"), ("level", "Level"), ("topic", "Theme"), ("word_count", "Words")],
            search=["title", "body"], filters=["level", "topic", "status"],
            order=["level", "title"], defaults={"level": "A1", "is_active": True},
            validate=_validate_passage,
            links=[("Questions", "/admin/content/passage-questions?passage_id={id}")],
        ),
        Entity(
            key="passage-questions", model=PassageQuestion, title="Passage questions",
            singular="passage question", tamil="வாசிப்புக் கேள்விகள்",
            fields=[
                F("passage_id", "Passage", "select", choices=_passage_choices, as_int=True),
                F("prompt", "Question text", "textarea", max_len=500, rows=3),
                *_option_fields(),
                F("explanation", "Explanation (simple English)", "textarea", max_len=500, rows=3),
                F("position", "Order number", "int", required=False, max_value=99),
            ],
            columns=[("prompt", "Question"), ("passage_id", "Passage #"), ("position", "Order")],
            search=["prompt"], filters=["passage_id"], order=["passage_id", "position", "id"],
            defaults={"position": 1}, validate=lambda values, errors: _check_options(values, errors),
        ),
    )
}


# ------------------------------------------------------------------------------ helpers
def _entity(key: str) -> Entity:
    entity = ENTITIES.get(key)
    if entity is None:
        raise HTTPException(status_code=404)
    return entity


def _get_item(db: Session, entity: Entity, item_id: int):
    item = db.get(entity.model, item_id) if 0 < item_id <= MAX_ID else None
    if item is None:
        raise HTTPException(status_code=404)
    return item


def _like_pattern(term: str) -> str:
    """Escape LIKE wildcards so the search text is matched literally."""
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _choices(f: F, db: Session):
    if callable(f.choices):
        return list(f.choices(db))
    return list(f.choices or [])


ALLOWED_BACK = {"q", "level", "topic", "kind", "status", "passage_id", "page"}


def _list_url(key: str, back: str = "") -> str:
    """Rebuild a list URL from a stored query string, keeping only known parameters."""
    pairs = [(k, v) for k, v in parse_qsl(back or "") if k in ALLOWED_BACK and len(v) <= 80]
    return f"/admin/content/{key}" + ("?" + urlencode(pairs) if pairs else "")


def _after_url(entity: Entity, item) -> str:
    if entity.key == "passage-questions" and item is not None:
        return f"/admin/content/passage-questions?passage_id={int(item.passage_id)}"
    return f"/admin/content/{entity.key}"


def _filter_views(entity: Entity, db: Session, params: dict):
    views = []
    for name in entity.filters:
        if name == "level":
            label, choices = "Level", LEVEL_CHOICES
        elif name == "kind":
            label, choices = "Type", KIND_CHOICES
        elif name == "status":
            label, choices = "Status", STATUS_CHOICES
        elif name == "passage_id":
            label, choices = "Passage", _passage_choices(db)
        else:  # topic: show the values that exist in this table
            column = entity.model.topic
            values = [v for (v,) in db.query(column).distinct().order_by(column).all()]
            from app.topics import topic_name

            label, choices = "Topic", [(v, topic_name(v)) for v in values]
        views.append({"name": name, "label": label, "choices": choices, "value": str(params.get(name) or "")})
    return views


def _apply_filters(entity: Entity, query, params: dict):
    model = entity.model
    for name in entity.filters:
        value = (params.get(name) or "").strip()
        if not value:
            continue
        if name == "level" and value in LEVELS:
            query = query.filter(model.level == value)
        elif name == "kind" and value in KINDS:
            query = query.filter(model.kind == value)
        elif name == "topic":
            query = query.filter(model.topic == value[:40])
        elif name == "status" and hasattr(model, "is_active"):
            if value == "active":
                query = query.filter(model.is_active.is_(True))
            elif value == "hidden":
                query = query.filter(model.is_active.is_(False))
        elif name == "passage_id" and value.isdigit() and len(value) <= 9:
            query = query.filter(model.passage_id == int(value))
    return query


def _initial_values(entity: Entity) -> dict:
    return {f.name: entity.defaults.get(f.name, False if f.kind == "bool" else "") for f in entity.fields}


def _item_values(entity: Entity, item) -> dict:
    values = {}
    for f in entity.fields:
        current = getattr(item, f.name)
        values[f.name] = current if f.kind == "bool" else ("" if current is None else current)
    return values


def _field_views(entity: Entity, db: Session, values: dict):
    views = []
    for f in entity.fields:
        choices = _choices(f, db) if f.kind == "select" else []
        if f.kind == "select":
            current = str(values.get(f.name, ""))
            if current and current not in {str(v) for v, _ in choices}:
                choices = [(current, current)] + choices  # keep an unusual stored value editable
        views.append({
            "name": f.name, "label": f.label, "type": f.kind, "required": f.required,
            "max_len": f.max_len, "rows": f.rows, "hint": f.hint, "choices": choices,
            "min": f.min_value, "max": f.max_value,
        })
    return views


def _form_page(request, entity, db, values, errors, item=None, status=200):
    context = {
        "active": "admin_content",
        "entity": entity,
        "fields": _field_views(entity, db, values),
        "values": values,
        "errors": errors,
        "item": item,
    }
    return render(request, "admin_content_form.html", context, status_code=status)


def _clean(entity: Entity, data: dict, db: Session):
    """Validate the posted form. Returns (values for the model, errors by field name)."""
    values, errors = {}, {}
    for f in entity.fields:
        raw = data.get(f.name)
        if f.kind == "bool":
            values[f.name] = raw == "on"
            continue
        if f.kind in ("text", "textarea"):
            text = clean_text(raw, f.max_len + 1)
        else:
            text = (raw or "").strip()[:20]
        if not text:
            if f.required:
                errors[f.name] = "This field is required."
            values[f.name] = 0 if f.kind == "int" else ""
            continue
        if f.kind in ("text", "textarea"):
            if len(text) > f.max_len:
                errors[f.name] = f"Please use at most {f.max_len} characters."
            elif f.tamil and not TAMIL_RE.search(text):
                errors[f.name] = "Please write this in Tamil letters."
            values[f.name] = text
        elif f.kind == "select":
            allowed = {str(v): v for v, _ in _choices(f, db)}
            if text in allowed:
                values[f.name] = allowed[text]
            else:
                errors[f.name] = "Please choose one of the options."
                values[f.name] = ""
        elif f.kind == "int":
            try:
                number = int(text)
            except ValueError:
                errors[f.name] = "Please enter a whole number."
                values[f.name] = 0
                continue
            if not f.min_value <= number <= f.max_value:
                errors[f.name] = f"Enter a number from {f.min_value} to {f.max_value}."
            values[f.name] = number
    if entity.validate and not errors:
        entity.validate(values, errors)
    return values, errors


def _save(request: Request, entity: Entity, item_id, data: dict):
    """Create (item_id None) or update one item. Runs in a worker thread."""
    verify_csrf(request, data.get("csrf_token", ""))
    with database.SessionLocal() as db:
        item = _get_item(db, entity, item_id) if item_id is not None else None
        values, errors = _clean(entity, data, db)
        if errors:
            echo = {f.name: (data.get(f.name) == "on") if f.kind == "bool" else data.get(f.name, "")
                    for f in entity.fields}
            return _form_page(request, entity, db, echo, errors, item, 400)
        if item is None:
            item = entity.model()
            db.add(item)
        for name, value in values.items():
            setattr(item, name, value)
        try:
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            log.exception("Saving %s failed", entity.key)
            flash(request, "The item could not be saved. Please try again.", "error")
            return RedirectResponse(f"/admin/content/{entity.key}", status_code=303)
        flash(request, f"The {entity.singular} was saved.", "success")
        return RedirectResponse(_after_url(entity, item), status_code=303)


async def _read_form(request: Request) -> dict:
    form = await request.form()
    return {k: v for k, v in form.items() if isinstance(v, str)}


# ------------------------------------------------------------------------------ routes
@router.get("")
def content_home(request: Request, db: Session = Depends(get_db)):
    cards = []
    for entity in ENTITIES.values():
        total = db.query(func.count(entity.model.id)).scalar() or 0
        hidden = 0
        if hasattr(entity.model, "is_active"):
            hidden = db.query(func.count(entity.model.id)).filter(entity.model.is_active.is_(False)).scalar() or 0
        cards.append({"entity": entity, "total": total, "hidden": hidden})
    return render(request, "admin_content_home.html", {"active": "admin_content", "cards": cards})


@router.post("/seed")
def seed_top_up(request: Request, csrf_token: str = Form("")):
    verify_csrf(request, csrf_token)
    counts = sync_all()
    total = sum(counts.values())
    if total:
        detail = ", ".join(f"{n} {label}" for label, n in counts.items() if n)
        flash(request, f"Added missing seed items: {detail}.", "success")
    else:
        flash(request, "Nothing to add. All seed items are already in the database.", "info")
    return RedirectResponse("/admin/content", status_code=303)


@router.get("/{key}")
def list_items(
    key: str,
    request: Request,
    q: str = "",
    level: str = "",
    topic: str = "",
    kind: str = "",
    status: str = "",
    passage_id: str = "",
    page: int = 1,
    db: Session = Depends(get_db),
):
    entity = _entity(key)
    q = clean_text(q, 80)
    params = {"level": level, "topic": topic, "kind": kind, "status": status, "passage_id": passage_id}
    query = db.query(entity.model)
    if q and entity.search:
        pattern = _like_pattern(q)
        query = query.filter(or_(*[getattr(entity.model, n).ilike(pattern, escape="\\") for n in entity.search]))
    query = _apply_filters(entity, query, params)
    total = query.count()
    pages = max(1, math.ceil(total / PER_PAGE))
    page = max(1, min(page, pages))
    order = [getattr(entity.model, name) for name in entity.order]
    rows = query.order_by(*order).offset((page - 1) * PER_PAGE).limit(PER_PAGE).all()

    keep = {"q": q}
    keep.update({name: params[name] for name in entity.filters if params[name]})
    keep = {k: v for k, v in keep.items() if v}
    qs = urlencode(keep)
    back = urlencode({**keep, "page": page})
    new_qs = urlencode({k: v for k, v in keep.items() if k in ("level", "topic", "kind", "passage_id")})
    context = {
        "active": "admin_content",
        "entity": entity,
        "rows": rows,
        "filters": _filter_views(entity, db, params),
        "q": q,
        "page": page,
        "pages": pages,
        "total": total,
        "qs": qs,
        "back": back,
        "new_qs": new_qs,
        "has_filters": bool(keep),
        "has_active": hasattr(entity.model, "is_active"),
    }
    return render(request, "admin_content_list.html", context)


@router.get("/{key}/new")
def new_form(
    key: str,
    request: Request,
    level: str = "",
    topic: str = "",
    kind: str = "",
    passage_id: str = "",
    db: Session = Depends(get_db),
):
    entity = _entity(key)
    values = _initial_values(entity)
    names = {f.name for f in entity.fields}
    for name, value in (("level", level), ("topic", topic), ("kind", kind), ("passage_id", passage_id)):
        if value and name in names:
            values[name] = value[:80]
    return _form_page(request, entity, db, values, {})


@router.post("/{key}/new")
async def create_item(key: str, request: Request):
    entity = _entity(key)
    data = await _read_form(request)
    return await run_in_threadpool(_save, request, entity, None, data)


@router.get("/{key}/{item_id}/edit")
def edit_form(key: str, item_id: int, request: Request, db: Session = Depends(get_db)):
    entity = _entity(key)
    item = _get_item(db, entity, item_id)
    return _form_page(request, entity, db, _item_values(entity, item), {}, item)


@router.post("/{key}/{item_id}/edit")
async def update_item(key: str, item_id: int, request: Request):
    entity = _entity(key)
    data = await _read_form(request)
    return await run_in_threadpool(_save, request, entity, item_id, data)


@router.post("/{key}/{item_id}/toggle")
def toggle_item(
    key: str,
    item_id: int,
    request: Request,
    csrf_token: str = Form(""),
    back: str = Form(""),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    entity = _entity(key)
    item = _get_item(db, entity, item_id)
    if hasattr(item, "is_active"):
        item.is_active = not item.is_active
        db.commit()
        flash(request, f"The {entity.singular} is now {'visible' if item.is_active else 'hidden'}.", "success")
    return RedirectResponse(_list_url(entity.key, back), status_code=303)


@router.post("/{key}/{item_id}/delete")
def delete_item(
    key: str,
    item_id: int,
    request: Request,
    csrf_token: str = Form(""),
    confirm: str = Form(""),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    entity = _entity(key)
    item = _get_item(db, entity, item_id)
    if confirm != "yes":
        flash(request, "Tick the confirmation box to delete.", "error")
        return RedirectResponse(f"/admin/content/{entity.key}/{item_id}/edit", status_code=303)
    after = _after_url(entity, item)
    db.delete(item)  # a passage also deletes its questions (ORM cascade)
    db.commit()
    flash(request, f"The {entity.singular} was deleted.", "success")
    return RedirectResponse(after, status_code=303)
