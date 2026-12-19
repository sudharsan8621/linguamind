"""Rule-generated, labelled training sentences for the grammar error classifier.

All rows produced here are SYNTHETIC (is_synthetic=True). Each sentence is built
from small templates: a correct sentence is made first, then one error of a known
category is injected. Labels: ok, tense, article, subject_verb, preposition, spelling.
"""
import random
from typing import List, NamedTuple, Optional

LABELS = ("ok", "tense", "article", "subject_verb", "preposition", "spelling")


class Sample(NamedTuple):
    text: str
    label: str
    is_synthetic: bool


# (base, third person, past, participle, complements)
VERBS = [
    ("play", "plays", "played", "played", ["cricket in the park", "football after school", "chess with friends"]),
    ("work", "works", "worked", "worked", ["in a bank", "very hard", "in a small office"]),
    ("watch", "watches", "watched", "watched", ["television at night", "a good movie", "cricket matches"]),
    ("study", "studies", "studied", "studied", ["English every day", "science at night", "for the exam"]),
    ("cook", "cooks", "cooked", "cooked", ["rice for lunch", "dinner at home", "sambar and rice"]),
    ("write", "writes", "wrote", "written", ["a long letter", "a short story", "notes in class"]),
    ("eat", "eats", "ate", "eaten", ["lunch at noon", "rice with curry", "fruit every morning"]),
    ("go", "goes", "went", "gone", ["to school", "to the market", "to work early"]),
    ("see", "sees", "saw", "seen", ["a beautiful temple", "the new film", "many birds"]),
    ("take", "takes", "took", "taken", ["a bus to town", "a long walk", "the morning train"]),
    ("buy", "buys", "bought", "bought", ["fresh vegetables", "a new phone", "some milk"]),
    ("drink", "drinks", "drank", "drunk", ["tea in the morning", "cold water", "fresh juice"]),
    ("make", "makes", "made", "made", ["good coffee", "a cake", "tasty snacks"]),
    ("speak", "speaks", "spoke", "spoken", ["English with friends", "very slowly", "to the teacher"]),
    ("clean", "cleans", "cleaned", "cleaned", ["the house", "the kitchen", "the classroom"]),
    ("help", "helps", "helped", "helped", ["the neighbours", "the old man", "with homework"]),
    ("visit", "visits", "visited", "visited", ["the temple", "a friend", "the old town"]),
    ("learn", "learns", "learned", "learned", ["new words", "to swim", "music online"]),
]

SING3 = ["she", "he", "my brother", "the teacher", "my mother", "our manager", "the child", "my sister"]
PLURAL = ["they", "we", "my friends", "the students", "our parents", "the children"]
HABIT = ["Every day,", "On Sundays,", "Usually,", "Every morning,", None, None]
PAST_MARK = ["Yesterday,", "Last week,", "Last night,", "Two days ago,", "Last year,"]
FUT_MARK = ["Tomorrow,", "Next week,", "Next month,"]
ADJ = ["happy", "late", "ready", "busy", "tired", "careful", "kind", "hungry"]
LEADS = ["", "", "Today, ", "Sometimes ", "Actually, ", "Now "]

BE_PRES = {"1": "am", "3": "is", "pl": "are"}
BE_PAST = {"1": "was", "3": "was", "pl": "were"}

# (noun phrase, starts with a vowel sound)
NOUNS = [
    ("book", False), ("teacher", False), ("doctor", False), ("pen", False), ("bag", False),
    ("small house", False), ("new phone", False), ("good idea", False), ("big city", False),
    ("apple", True), ("engineer", True), ("umbrella", True), ("orange", True), ("exam", True),
    ("email", True), ("idea", True), ("hour", True), ("old friend", True), ("interesting story", True),
]
ARTICLE_FRAMES = [
    "I need {x} for the class.", "She wants {x}.", "We saw {x} in the shop.",
    "He has {x} at home.", "They bought {x} last week.", "My uncle found {x} on the road.",
]

# (frame, correct preposition, wrong choices); "" means the word is missing
PREP_FRAMES = [
    ("I am interested {p} music.", "in", ["on", "at", "for"]),
    ("She is good {p} maths.", "at", ["in", "on"]),
    ("He arrived {p} the station at noon.", "at", ["to", "in"]),
    ("We depend {p} our parents.", "on", ["of", "in"]),
    ("They are afraid {p} dogs.", "of", ["from", "for"]),
    ("My school starts {p} nine o'clock.", "at", ["in", "on"]),
    ("I was born {p} 2005.", "in", ["on", "at"]),
    ("The meeting is {p} Monday.", "on", ["in", "at"]),
    ("She is married {p} a doctor.", "to", ["with"]),
    ("He is waiting {p} the bus.", "for", ["to", "at"]),
    ("We listen {p} music every day.", "to", ["at", "for", ""]),
    ("I am looking {p} my keys.", "for", ["to", "on"]),
    ("She is angry {p} her brother.", "with", ["on", "to"]),
    ("He is different {p} his sister.", "from", ["of", "with"]),
    ("They live {p} Chennai.", "in", ["at", "on"]),
    ("The book is {p} the table.", "on", ["in", "at"]),
    ("I go to school {p} bus.", "by", ["with", "in"]),
    ("We are proud {p} our team.", "of", ["for", "on"]),
    ("He is late {p} class.", "for", ["in", "on"]),
    ("I agree {p} you.", "with", ["on", "in"]),
]

# (correct word, common misspelling, frame)
SPELL = [
    ("because", "becouse", "I stayed at home {w} it was raining."),
    ("friend", "freind", "My {w} lives near the school."),
    ("beautiful", "beutiful", "The garden looks very {w} today."),
    ("tomorrow", "tommorow", "We have an exam {w}."),
    ("different", "diffrent", "This book is {w} from that one."),
    ("school", "scool", "My sister goes to {w} by bus."),
    ("necessary", "neccessary", "It is {w} to practise every day."),
    ("receive", "recieve", "I did not {w} your message."),
    ("separate", "seperate", "Please keep the files in {w} folders."),
    ("definitely", "definately", "I will {w} come to the class."),
    ("government", "goverment", "The {w} opened a new library."),
    ("library", "libary", "She borrowed a book from the {w}."),
    ("interesting", "intresting", "The story was very {w}."),
    ("language", "langauge", "English is a useful {w}."),
    ("believe", "beleive", "I {w} that you can do it."),
    ("address", "adress", "Please write your {w} here."),
    ("together", "togather", "We studied {w} for the test."),
    ("people", "peaple", "Many {w} came to the party."),
    ("answer", "anser", "She knew the {w}."),
    ("important", "importent", "Sleep is very {w}."),
]


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _join(marker: Optional[str], *parts: str) -> str:
    body = " ".join(p for p in parts if p).strip()
    body = " ".join(body.split())
    if marker:
        return f"{marker} {body}."
    return _cap(body) + "."


def _lead(rnd: random.Random, s: str) -> str:
    lead = rnd.choice(LEADS)
    if not lead:
        return s
    if not (s.startswith("I ") or s.startswith("I'")):
        s = s[0].lower() + s[1:]
    return lead + s


def _pick_subject(rnd: random.Random):
    """Return (subject text, person) where person is '1', '3' or 'pl'."""
    r = rnd.random()
    if r < 0.45:
        return rnd.choice(SING3), "3"
    if r < 0.55:
        return "I", "1"
    if r < 0.62:
        return "you", "pl"
    return rnd.choice(PLURAL), "pl"


def _regular_past(base: str) -> str:
    if base.endswith("e"):
        return base + "d"
    if base.endswith("y") and base[-2] not in "aeiou":
        return base[:-1] + "ied"
    return base + "ed"


def _typo(rnd: random.Random, word: str) -> str:
    if len(word) < 4:
        return word
    i = rnd.randrange(1, len(word) - 1)
    kind = rnd.choice(("drop", "swap", "double"))
    if kind == "drop":
        return word[:i] + word[i + 1:]
    if kind == "swap":
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]
    return word[:i] + word[i] + word[i:]


# ---------------- correct sentences ----------------
def _ok_present(rnd):
    s, p = _pick_subject(rnd)
    v = rnd.choice(VERBS)
    return _join(rnd.choice(HABIT), s, v[1] if p == "3" else v[0], rnd.choice(v[4]))


def _ok_past(rnd):
    s, _p = _pick_subject(rnd)
    v = rnd.choice(VERBS)
    marker = rnd.choice(PAST_MARK) if rnd.random() < 0.8 else None
    return _join(marker, s, v[2], rnd.choice(v[4]))


def _ok_perfect(rnd):
    s, p = _pick_subject(rnd)
    v = rnd.choice(VERBS)
    adv = rnd.choice(["", "already", "never", "just"])
    return _join(None, s, "has" if p == "3" else "have", adv, v[3], rnd.choice(v[4]))


def _be_sentence(rnd, wrong):
    s, p = _pick_subject(rnd)
    past = rnd.random() < 0.35
    table = BE_PAST if past else BE_PRES
    form = table[p]
    if wrong:
        pool = ("was", "were") if past else ("am", "is", "are")
        form = rnd.choice([f for f in pool if f != form])
    marker = rnd.choice(PAST_MARK) if past else rnd.choice(["Now,", None, None])
    return _join(marker, s, form, rnd.choice(["", "very"]), rnd.choice(ADJ))


def _neg_sentence(rnd, mode):
    s, p = _pick_subject(rnd)
    v = rnd.choice(VERBS)
    third = p == "3"
    aux = "doesn't" if third else "don't"
    verb = v[0]
    if mode == "aux":
        aux = "don't" if third else "doesn't"
    elif mode == "verb":
        verb = v[1]
    return _join(None, s, aux, verb, rnd.choice(v[4]))


def _article_sentence(rnd, mode):
    noun, vowel = rnd.choice(NOUNS)
    right = "an" if vowel else "a"
    if mode == "ok":
        x = f"{right} {noun}"
    elif mode == "missing":
        x = noun
    else:
        x = f"{'a' if vowel else 'an'} {noun}"
    return _lead(rnd, rnd.choice(ARTICLE_FRAMES).format(x=x))


def _prep_sentence(rnd, wrong):
    frame, right, wrongs = rnd.choice(PREP_FRAMES)
    p = rnd.choice(wrongs) if wrong else right
    return _lead(rnd, " ".join(frame.format(p=p).split()))


def _spell_sentence(rnd, wrong):
    word, bad, frame = rnd.choice(SPELL)
    w = word
    if wrong:
        w = bad if rnd.random() < 0.5 else _typo(rnd, word)
        if w == word:
            w = bad
    return _lead(rnd, frame.format(w=w))


# ---------------- sentences with one injected error ----------------
def _t_past_base(rnd):
    s, _p = _pick_subject(rnd)
    v = rnd.choice(VERBS)
    return _join(rnd.choice(PAST_MARK), s, v[0], rnd.choice(v[4]))


def _t_past_third(rnd):
    v = rnd.choice(VERBS)
    return _join(rnd.choice(PAST_MARK), rnd.choice(SING3), v[1], rnd.choice(v[4]))


def _t_regularized(rnd):
    irregular = [v for v in VERBS if v[2] != _regular_past(v[0])]
    v = rnd.choice(irregular)
    s, _p = _pick_subject(rnd)
    return _join(rnd.choice(PAST_MARK), s, _regular_past(v[0]), rnd.choice(v[4]))


def _t_perfect(rnd):
    irregular = [v for v in VERBS if v[2] != v[3]]
    v = rnd.choice(irregular)
    s, p = _pick_subject(rnd)
    bad = v[2] if rnd.random() < 0.6 else v[0]
    return _join(None, s, "has" if p == "3" else "have", bad, rnd.choice(v[4]))


def _t_future_past(rnd):
    s, _p = _pick_subject(rnd)
    v = rnd.choice(VERBS)
    return _join(rnd.choice(FUT_MARK), s, v[2], rnd.choice(v[4]))


def _s_third_base(rnd):
    v = rnd.choice(VERBS)
    return _join(rnd.choice(HABIT), rnd.choice(SING3), v[0], rnd.choice(v[4]))


def _s_plural_third(rnd):
    v = rnd.choice(VERBS)
    s = rnd.choice(["I", "you"] + PLURAL)
    return _join(rnd.choice(HABIT), s, v[1], rnd.choice(v[4]))


GENERATORS = {
    "ok": [
        _ok_present, _ok_present, _ok_past, _ok_perfect,
        lambda r: _be_sentence(r, False), lambda r: _neg_sentence(r, "ok"),
        lambda r: _article_sentence(r, "ok"), lambda r: _prep_sentence(r, False),
        lambda r: _spell_sentence(r, False),
    ],
    "tense": [_t_past_base, _t_past_third, _t_regularized, _t_perfect, _t_future_past],
    "subject_verb": [
        _s_third_base, _s_plural_third, lambda r: _be_sentence(r, True),
        lambda r: _neg_sentence(r, "aux"), lambda r: _neg_sentence(r, "verb"),
    ],
    "article": [lambda r: _article_sentence(r, "missing"), lambda r: _article_sentence(r, "form")],
    "preposition": [lambda r: _prep_sentence(r, True)],
    "spelling": [lambda r: _spell_sentence(r, True)],
}


def generate(per_class: int = 240, seed: int = 7) -> List[Sample]:
    """Build a shuffled, de-duplicated synthetic dataset (about per_class rows per label)."""
    rnd = random.Random(seed)
    rows: List[Sample] = []
    for label, funcs in GENERATORS.items():
        seen = set()
        tries = 0
        while len(seen) < per_class and tries < per_class * 30:
            tries += 1
            try:
                text = rnd.choice(funcs)(rnd)
            except Exception:
                continue
            if text:
                seen.add(text)
        rows.extend(Sample(t, label, True) for t in sorted(seen))
    rnd.shuffle(rows)
    return rows
