"""Chat Tutor service. It understands a message with simple local rules and answers from
the word list, the lessons and the Grammar Checker. No outside AI service is used."""
import logging
import re
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from app import grammar_service
from app.models.chat import ChatMessage
from app.models.content import Lesson, Word
from app.models.user import User
log = logging.getLogger("linguamind.chat")
MAX_LEN = 500          # longest message a learner can send
SHOW = 30              # messages shown on the page
KEEP = 200             # messages kept per learner (older ones are deleted)
RATE_LIMIT = 15        # messages per minute per learner
MAX_ISSUES_SHOWN = 5   # mistakes listed inside the chat (the full list is on the result page)
SUGGESTIONS = ["help", "meaning of happy", "explain articles", "I has a apple"]
Reply = Tuple[str, str, str]  # (text, link url, link label)
STOP = {
    "the", "a", "an", "of", "in", "on", "to", "is", "are", "am", "about", "use", "using",
    "how", "and", "for", "me", "my", "with", "please", "rule", "rules", "lesson", "lessons",
    "what", "word", "words", "i", "you",
}
_FORCE_RX = re.compile(
    r"^(?:check|correct|fix)(?:\s+(?:my\s+)?(?:sentence|text|grammar))?\s*[:\-]\s*(.+)$", re.I | re.S
)
_GREET_RX = re.compile(r"^(?:hi+|hello|hey|vanakkam|good\s+(?:morning|afternoon|evening|night))\b")
_THANKS_RX = re.compile(r"^(?:thanks|thank you|thank u|ok thanks|nandri)\b")
_HELP_RX = re.compile(r"^(?:help|menu|what can you do|how does this work|how do i use this)$")
EXPLAIN_PATTERNS = [
    re.compile(
        r"^(?:please\s+)?(?:explain|teach me|teach|lesson on|lesson about|tell me about|how to use|rules? (?:of|for))\s+(.+)$"
    ),
]
MEANING_PATTERNS = [
    re.compile(r"^(?:what\s+is|what's|what\s+does)\s+(?:the\s+)?(?:meaning\s+of\s+)?(.+?)(?:\s+mean)?$"),
    re.compile(r"^(?:meaning|tamil meaning|define|translate|tamil)\s*(?:of|for)?\s+(.+)$"),
    re.compile(r"^(.+?)\s+(?:meaning|means|in tamil)$"),
]
HELP_TEXT = (
    "I am your English tutor. You can:\n"
    "- Ask for a word: \"meaning of happy\" or just type \"happy\".\n"
    "- Ask for a lesson: \"explain articles\" or \"teach me present perfect\".\n"
    "- Write a sentence and I will check the grammar, for example: \"She go to school yesterday.\"\n"
    "I only know the words and lessons inside LinguaMind."
)
# ------------------------------------------------------------------ small helpers
def clean(text: str) -> Tuple[str, Optional[str]]:
    """Clean one chat message and return (text, error or None)."""
    t = (text or "").replace("\x00", "").replace("\r", " ").replace("\n", " ")
    t = re.sub(r"\s+", " ", t).strip()
    if not t:
        return t, "Please type a message."
    if len(t) > MAX_LEN:
        return t, f"Your message is too long. Please use at most {MAX_LEN} characters."
    return t, None
def too_fast(db: Session, user_id: int) -> bool:
    """Basic rate limit so one learner cannot flood the chat."""
    since = datetime.utcnow() - timedelta(seconds=60)
    n = db.scalar(
        select(func.count(ChatMessage.id)).where(
            ChatMessage.user_id == user_id, ChatMessage.role == "user", ChatMessage.created_at >= since
        )
    ) or 0
    return n >= RATE_LIMIT
def recent(db: Session, user_id: int) -> List[ChatMessage]:
    """Newest first. The page shows them with column-reverse, so the newest sits at the bottom."""
    return list(
        db.scalars(
            select(ChatMessage).where(ChatMessage.user_id == user_id).order_by(ChatMessage.id.desc()).limit(SHOW)
        ).all()
    )
def clear(db: Session, user_id: int) -> None:
    db.execute(delete(ChatMessage).where(ChatMessage.user_id == user_id))
    db.commit()
def _clean_term(term: str) -> str:
    t = re.sub(r"[^a-z' -]", " ", (term or "").lower())
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"^(?:the|a|an|to|about)\s+", "", t)
    return t[:40]
def _stem(word: str) -> str:
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word
def _tokens(text: str) -> set:
    return {_stem(w) for w in re.findall(r"[a-z]+", (text or "").lower()) if w not in STOP}
def _excerpt(body: str, limit: int = 500) -> str:
    body = (body or "").strip()
    if len(body) <= limit:
        return body
    cut = body[:limit]
    space = max(cut.rfind(" "), cut.rfind("\n"))
    return (cut[:space] if space > 200 else cut).rstrip() + "..."
# ------------------------------------------------------------------ word and lesson answers
def _word_candidates(term: str) -> List[str]:
    """The typed word plus simple forms: studies -> study, played -> play, making -> make."""
    found = [term]
    for suffix, replacement in (("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ed", "e"), ("ing", ""), ("ing", "e")):
        if term.endswith(suffix) and len(term) > len(suffix) + 2:
            found.append(term[: -len(suffix)] + replacement)
    return list(dict.fromkeys(found))
def _word_reply(db: Session, term: str) -> Optional[Reply]:
    term = _clean_term(term)
    if not term:
        return None
    candidates = _word_candidates(term)
    rows = db.scalars(
        select(Word).where(func.lower(Word.word).in_(candidates), Word.is_active.is_(True)).order_by(Word.id)
    ).all()
    if not rows:
        return None
    by_word = {}
    for row in rows:
        by_word.setdefault(row.word.lower(), row)
    word = next((by_word[c] for c in candidates if c in by_word), None)
    if word is None:
        return None
    lines = [f"{word.word} ({word.pos}) - level {word.level}", f"Tamil: {word.tamil}"]
    if word.pronunciation_ta:
        lines.append(f"Say it: {word.pronunciation_ta}")
    if word.example:
        lines.append(f"Example: {word.example}")
    return "\n".join(lines), "/vocab/words", "Browse all words"
def _lesson_reply(db: Session, term: str) -> Optional[Reply]:
    """Keyword match between the question and each lesson's title, topic and summary."""
    query = _tokens(_clean_term(term))
    if not query:
        return None
    best, best_score = None, 0
    for lesson in db.scalars(select(Lesson).where(Lesson.is_active.is_(True)).order_by(Lesson.position, Lesson.id)).all():
        score = (
            3 * len(query & _tokens(lesson.title))
            + 3 * len(query & _tokens((lesson.topic or "").replace("_", " ")))
            + len(query & _tokens(lesson.summary))
        )
        if score > best_score:
            best, best_score = lesson, score
    if best is None or best_score < 3:
        return None
    lines = [f"Lesson: {best.title} (level {best.level})"]
    if best.summary:
        lines.append(best.summary)
    excerpt = _excerpt(best.body)
    if excerpt:
        lines += ["", excerpt]
    examples = best.example_list[:3]
    if examples:
        lines += ["", "Examples:"] + [f"- {e}" for e in examples]
    if best.tamil_tip:
        lines += ["", f"Tamil tip: {best.tamil_tip}"]
    return "\n".join(lines), f"/mistakes/lesson/{best.id}", "Open full lesson"
def _not_found(db: Session, term: str) -> Reply:
    term = _clean_term(term)
    lines = [f"I could not find \"{term}\" in my word list or lessons."]
    if re.fullmatch(r"[a-z]{3,}", term):
        near = db.scalars(
            select(Word.word).where(Word.word.like(term[:3] + "%"), Word.is_active.is_(True)).order_by(Word.word).limit(5)
        ).all()
        if near:
            lines.append("Did you mean: " + ", ".join(near) + "?")
    lines += ["", "Try one English word, or write a full sentence and I will check the grammar."]
    return "\n".join(lines), "/vocab/words", "Browse the word list"
# ------------------------------------------------------------------ grammar answer
def _grammar(db: Session, user: User, text: str) -> Reply:
    """Reuse the Grammar Checker: it also saves the check, gives XP and stores training rows."""
    cleaned, error = grammar_service.validate(text)
    if error:
        return error, "", ""
    sub = grammar_service.check_and_save(db, user, cleaned)
    data = grammar_service.get_result(db, user.id, sub.id)
    link = f"/grammar/result/{sub.id}"
    if data is None:
        return "I checked your text, but I could not load the result.", link, "Open result"
    issues, xp = data["issues"], data.get("xp", 0)
    if not issues:
        reply = "Your sentence looks correct. Well done!"
        if xp:
            reply += f"\n+{xp} XP"
        return reply, link, "See full result"
    count = len(issues)
    lines = [f"I found {count} mistake{'' if count == 1 else 's'}:"]
    for n, issue in enumerate(issues[:MAX_ISSUES_SHOWN], start=1):
        lines.append(f"{n}. \"{issue['wrong']}\" -> \"{issue['fix']}\"")
        lines.append(f"   {issue['message']}")
        if issue.get("tamil"):
            lines.append(f"   {issue['tamil']}")
    if count > MAX_ISSUES_SHOWN:
        lines.append(f"...and {count - MAX_ISSUES_SHOWN} more in the full result.")
    lines += ["", f"Corrected: {data['corrected']}"]
    if xp:
        lines.append(f"+{xp} XP")
    return "\n".join(lines), link, "See full result"
# ------------------------------------------------------------------ main entry
def _answer(db: Session, user: User, text: str) -> Reply:
    forced = _FORCE_RX.match(text)
    if forced:
        return _grammar(db, user, forced.group(1).strip())
    if not re.search(r"[A-Za-z]", text):
        return "Please write in English letters. Type \"help\" to see what I can do.", "", ""
    plain = re.sub(r"[\s?!.,;:]+$", "", text.lower()).strip()
    n_words = len(re.findall(r"[A-Za-z']+", text))
    name = getattr(user, "first_name", "") or "there"
    if _HELP_RX.match(plain):
        return HELP_TEXT, "", ""
    if n_words <= 3 and _GREET_RX.match(plain):
        return f"Hello {name}! Ask me for a word, a lesson, or write a sentence to check.\n\n{HELP_TEXT}", "", ""
    if n_words <= 4 and _THANKS_RX.match(plain):
        return "You are welcome! Keep practising a little every day.", "", ""
    for rx in EXPLAIN_PATTERNS:
        m = rx.match(plain)
        if m:
            term = m.group(1)
            return _lesson_reply(db, term) or _word_reply(db, term) or _not_found(db, term)
    for rx in MEANING_PATTERNS:
        m = rx.match(plain)
        if m:
            term = m.group(1)
            found = _word_reply(db, term) or _lesson_reply(db, term)
            if found:
                return found
            if len(_clean_term(term).split()) <= 2:
                return _not_found(db, term)
            break  # a long phrase is probably a normal sentence: check its grammar
    if n_words <= 2:
        return _word_reply(db, plain) or _lesson_reply(db, plain) or _not_found(db, plain)
    return _grammar(db, user, text)
def respond(db: Session, user: User, text: str) -> None:
    """Answer one message and store both the question and the answer."""
    try:
        reply, url, label = _answer(db, user, text)
    except Exception as exc:  # noqa: BLE001 - the chat must never crash the page
        log.exception("Chat answer failed: %s", exc)
        db.rollback()
        reply, url, label = "Sorry, I had a problem with that message. Please try again.", "", ""
    now = datetime.utcnow()
    db.add(ChatMessage(user_id=user.id, role="user", text=text, created_at=now))
    db.add(ChatMessage(user_id=user.id, role="bot", text=reply, link_url=url, link_label=label, created_at=now))
    db.flush()
    # keep only the newest KEEP messages of this learner
    cutoff = db.scalar(
        select(ChatMessage.id).where(ChatMessage.user_id == user.id).order_by(ChatMessage.id.desc()).offset(KEEP).limit(1)
    )
    if cutoff:
        db.execute(delete(ChatMessage).where(ChatMessage.user_id == user.id, ChatMessage.id <= cutoff))
    db.commit()
