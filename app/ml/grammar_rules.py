"""Rule-based grammar engine for the Grammar Checker.

It finds common mistakes of Tamil speakers in five groups:
tense, article, subject_verb, preposition and spelling.
Every issue says what is wrong, the fix, a simple English reason and a Tamil hint.
The ML classifier (grammar_model.py) gives a second opinion on the whole sentence.
"""
import re

CATEGORIES = ("tense", "article", "subject_verb", "preposition", "spelling")

# category -> (English name, Tamil name)
CATEGORY_INFO = {
    "tense": ("Tenses and verb forms", "காலங்களும் வினை வடிவங்களும்"),
    "article": ("Articles", "கட்டுரைச் சொற்கள்"),
    "subject_verb": ("Subject-verb agreement", "எழுவாய்-பயனிலை இசைவு"),
    "preposition": ("Prepositions", "முன்னிடைச் சொற்கள்"),
    "spelling": ("Spelling and capital letters", "எழுத்துப்பிழையும் பெரிய எழுத்தும்"),
}

MAX_TEXT = 2000
MAX_ISSUES = 40


# ------------------------------------------------------------------ verb tables
BASE_VERBS = (
    "go do have work like live play want need eat study watch read write make take come get "
    "say know think love help speak teach drink walk run sleep cook wake start finish enjoy "
    "try use look give buy sit stand learn wait sing swim visit cry fly see meet tell leave "
    "bring find feel keep begin forget break choose drive ride wear fall"
).split()

IRREGULAR_PAST = {
    "go": "went", "do": "did", "have": "had", "eat": "ate", "make": "made", "take": "took",
    "come": "came", "get": "got", "say": "said", "know": "knew", "think": "thought",
    "give": "gave", "buy": "bought", "sit": "sat", "stand": "stood", "speak": "spoke",
    "write": "wrote", "drink": "drank", "run": "ran", "sleep": "slept", "swim": "swam",
    "teach": "taught", "sing": "sang", "fly": "flew", "wake": "woke", "see": "saw",
    "meet": "met", "tell": "told", "leave": "left", "bring": "brought", "find": "found",
    "feel": "felt", "keep": "kept", "begin": "began", "forget": "forgot", "break": "broke",
    "choose": "chose", "drive": "drove", "ride": "rode", "wear": "wore", "fall": "fell",
    "read": "read",
}

PARTICIPLE_DIFF = {
    "go": "gone", "do": "done", "eat": "eaten", "see": "seen", "take": "taken",
    "write": "written", "speak": "spoken", "begin": "begun", "give": "given",
    "know": "known", "fly": "flown", "break": "broken", "choose": "chosen",
    "forget": "forgotten", "drive": "driven", "ride": "ridden", "wear": "worn",
    "fall": "fallen", "swim": "swum", "sing": "sung", "wake": "woken",
}

# verbs that are safe to check after have/has (they are not also common nouns)
PERFECT_BASE = "go eat see take write speak begin give know choose forget do".split()


def third_of(verb):
    """he/she/it form: go -> goes, study -> studies, watch -> watches."""
    if verb == "have":
        return "has"
    if verb == "go":
        return "goes"
    if verb == "do":
        return "does"
    if verb.endswith(("s", "sh", "ch", "x", "z")):
        return verb + "es"
    if verb.endswith("y") and verb[-2:-1] not in ("a", "e", "i", "o", "u"):
        return verb[:-1] + "ies"
    return verb + "s"


def past_of(verb):
    if verb in IRREGULAR_PAST:
        return IRREGULAR_PAST[verb]
    if verb.endswith("e"):
        return verb + "d"
    if verb.endswith("y") and verb[-2:-1] not in ("a", "e", "i", "o", "u"):
        return verb[:-1] + "ied"
    return verb + "ed"


def ing_of(verb):
    if verb in ("sit", "run", "swim", "begin", "get", "forget"):
        return verb + verb[-1] + "ing"
    if verb.endswith("ie"):
        return verb[:-2] + "ying"
    if verb.endswith("e") and not verb.endswith("ee"):
        return verb[:-1] + "ing"
    return verb + "ing"


THIRD = {third_of(v): v for v in BASE_VERBS}
PAST_FORMS = {past_of(v): v for v in BASE_VERBS if past_of(v) != v}
ING_FORMS = {ing_of(v): v for v in BASE_VERBS}
PAST_TO_PARTICIPLE = {IRREGULAR_PAST[v]: p for v, p in PARTICIPLE_DIFF.items()}
PAST_TO_PARTICIPLE.update({"drank": "drunk", "ran": "run", "came": "come"})
SV_BASE = [v for v in BASE_VERBS if v != "read"]
BE_BASE = (
    "go eat play read write work watch come study sleep walk speak learn wait sit stand "
    "run make take sing live drink cook swim"
).split()
STATIVE = {
    "knowing": "know", "understanding": "understand", "wanting": "want", "liking": "like",
    "loving": "love", "needing": "need", "believing": "believe", "hating": "hate",
}
PROFESSIONS = (
    "teacher doctor engineer student nurse driver farmer lawyer singer player writer manager "
    "officer artist scientist pilot actor dancer"
).split()
PLURAL_SUBJECTS = "people children friends students parents boys girls teachers men women doctors books".split()
PLURAL_VERB = {"is": "are", "was": "were", "has": "have", "does": "do", "goes": "go"}
SINGULAR_FIX = {"are": "is", "have": "has", "were": "was", "do": "does"}

# words that make "he go" / "I go" correct (let him go, did he go, to go ...)
SKIP_BEFORE = {
    "did", "didn't", "didnt", "does", "doesn't", "doesnt", "do", "don't", "dont", "to", "will",
    "won't", "can", "could", "would", "should", "must", "may", "might", "shall", "let",
    "let's", "make", "made", "makes", "help", "helps", "helped", "see", "saw", "hear", "heard",
    "watch", "watched", "tell", "told",
}

_MISSPELLED_TEXT = """
freind=friend recieve=receive beleive=believe wich=which becuase=because becasue=because
definately=definitely seperate=separate occured=occurred untill=until tomorow=tomorrow
tommorow=tomorrow writting=writing comming=coming begining=beginning goverment=government
enviroment=environment necesary=necessary neccessary=necessary adress=address
accomodation=accommodation embarass=embarrass foriegn=foreign wierd=weird thier=their
alot=a_lot sucess=success succesful=successful intresting=interesting diffrent=different
libary=library calender=calendar grammer=grammar langauge=language languege=language
knowlege=knowledge experiance=experience excellant=excellent finaly=finally realy=really
peice=piece speach=speech truely=truly buisness=business buisy=busy beautifull=beautiful
usefull=useful helpfull=helpful carefull=careful wensday=wednesday wendsday=wednesday
febuary=february apparant=apparent cheif=chief exersice=exercise excercise=exercise
completly=completely immediatly=immediately independant=independent medecine=medicine
whith=with wiht=with teh=the adn=and recomend=recommend reccomend=recommend
sincerly=sincerely scedule=schedule writen=written sentance=sentence sentense=sentence
studing=studying mony=money famly=family familly=family hapy=happy enuf=enough
dont=don't doesnt=doesn't didnt=didn't cant=can't isnt=isn't arent=aren't wasnt=wasn't
werent=weren't couldnt=couldn't wouldnt=wouldn't shouldnt=shouldn't havent=haven't
hasnt=hasn't im=I'm wont=won't
"""
MISSPELLED = {}
for _pair in _MISSPELLED_TEXT.split():
    _wrong, _right = _pair.split("=")
    MISSPELLED[_wrong] = _right.replace("_", " ")


# ------------------------------------------------------------------ helpers
def _rx(pattern):
    return re.compile(pattern, re.I)


def _alt(words):
    return "|".join(sorted({re.escape(w) for w in words}, key=len, reverse=True))


def _case(original, fix):
    """Keep a capital first letter when the original had one."""
    if original[:1].isupper() and fix[:1].islower():
        return fix[:1].upper() + fix[1:]
    return fix


def _prev_word(s, pos):
    m = re.search(r"([A-Za-z']+)\W*$", s[:pos])
    return m.group(1).lower() if m else ""


def _issue(start, end, fix, category, topic, message, tamil):
    return (start, end, fix, category, topic, message, tamil)


def _vowel_sound(word):
    """True if the word starts with a vowel SOUND (an hour, a university)."""
    low = word.lower()
    if low.startswith(("hour", "honest", "honour", "honor", "heir")):
        return True
    if low in ("one", "once") or low.startswith(
        ("univers", "unifor", "union", "unit", "uniq", "use", "usua", "util", "euro")
    ):
        return False
    return low[:1] in ("a", "e", "i", "o", "u")


# ------------------------------------------------------------------ compiled patterns
RX_PAST_MARK = _rx(
    r"\byesterday\b|\blast\s+(?:night|week|weekend|month|year|summer|monday|tuesday|wednesday"
    r"|thursday|friday|saturday|sunday)\b|\bago\b"
)
RX_SV_BASE = _rx(r"\b(he|she|it)\s+(" + _alt(SV_BASE) + r")\b")
RX_PRON_THIRD = _rx(r"\b(I|you|we|they)\s+(" + _alt(THIRD) + r")\b")
RX_PAST_VERB = _rx(
    r"\b(I|he|she|we|they)\s+("
    + _alt([v for v in BASE_VERBS if v != "read"] + [t for t in THIRD if t != "reads"])
    + r")\b"
)
RX_PLURAL_SUBJ = _rx(r"\b(" + _alt(PLURAL_SUBJECTS) + r")\s+(is|was|has|does|goes)\b")
RX_EVERYONE = _rx(r"\b(everyone|everybody|nobody|somebody|someone|anyone|each)\s+(are|have|were|do)\b")
RX_THERE_IS = _rx(
    r"\bthere\s+(is|was)\s+(?=(?:many|several|two|three|four|five|six|seven|eight|nine|ten|a few|few)\b)"
)
RX_HE_DONT = _rx(r"\b(he|she|it)\s+(don'?t|do\s+not)\b")
RX_DO_HE = _rx(r"\b(do)\s+(he|she)\b")
RX_I_DOESNT = _rx(r"\b(I|you|we|they)\s+(doesn'?t|does\s+not)\b")
RX_AFTER_AUX = _rx(
    r"\b(do|does|did|don'?t|doesn'?t|didn'?t)\s+(?:not\s+)?(?:(?:i|you|he|she|it|we|they)\s+)?([a-z]+)\b"
)
MODALS = "can|could|will|would|should|must|may|might|shall"
RX_MODAL_FORM = _rx(r"\b(" + MODALS + r")\s+(" + _alt(list(THIRD) + list(PAST_FORMS)) + r")\b")
RX_MODAL_TO = _rx(r"\b(" + MODALS + r")\s+to\s+(" + _alt(BASE_VERBS) + r")\b")
RX_MODAL_ING = _rx(r"\b(" + MODALS + r")\s+(" + _alt(ING_FORMS) + r")\b")
RX_PERF_PAST = _rx(
    r"\b(have|has|had)\s+(?:(?:I|you|he|she|it|we|they|never|ever|already|just|not)\s+)?("
    + _alt(PAST_TO_PARTICIPLE)
    + r")\b"
)
RX_PERF_BASE = _rx(r"\b(have|has)\s+(?:(?:never|ever|already|just|not)\s+)?(" + _alt(PERFECT_BASE) + r")\b")
RX_MISSING_BE = _rx(r"\b(I|he|she|we|they)\s+(" + _alt(ING_FORMS) + r")\b")
RX_BE_BASE = _rx(r"\b(I|he|she|we|they|you)\s+(am|is|are)\s+(" + _alt(BE_BASE) + r")\b")
RX_STATIVE = _rx(r"\b(I|you|we|they|he|she)\s+(?:am|is|are)\s+(" + _alt(STATIVE) + r")\b")
RX_AM_AGREE = _rx(r"\b(I|you|we|they|he|she)\s+(?:am|is|are)\s+agree\b")
RX_A_PLURAL = _rx(
    r"\b(?:a|an)\s+(books|friends|students|apples|girls|boys|children|pens|cars|days|teachers"
    r"|doctors|things|oranges|eggs|mangoes)\b"
)
RX_ARTICLE = _rx(r"\b(a|an)\s+([A-Za-z][A-Za-z'-]*)")
RX_PROF = _rx(r"\b(am|is)\s+(" + _alt(PROFESSIONS) + r")\b")
RX_THE_PLACE = _rx(
    r"\bthe\s+(India|Chennai|Madurai|Coimbatore|Tamil Nadu|Sri Lanka|Singapore|Malaysia|Delhi|Mumbai"
    r"|Bangalore|Trichy|Salem)\b"
)
RX_PLAY_THE = _rx(
    r"\b(play|plays|played|playing)\s+the\s+(cricket|football|tennis|hockey|chess|badminton"
    r"|volleyball|basketball|kabaddi)\b"
)

BE_RULES = [
    (_rx(r"\b(I)\s+(is|are)\b"), "am"),
    (_rx(r"\b(he|she|it)\s+(am|are)\b"), "is"),
    (_rx(r"\b(we|you|they)\s+(is|am)\b"), "are"),
]
WAS_RULES = [
    (_rx(r"\b(I|he|she|it)\s+were\b"), "was", True),
    (_rx(r"\b(we|you|they)\s+was\b"), "were", False),
]

# Tamil hints
TA_SV_THIRD = "He / She / It உடன் வினையின் இறுதியில் -s அல்லது -es சேர்க்க வேண்டும்."
TA_SV_BASE = "I / you / we / they உடன் வினையில் -s சேர்க்கக் கூடாது; மூல வினையைப் பயன்படுத்துங்கள்."
TA_BE = "I உடன் am, He/She/It உடன் is, We/You/They உடன் are."
TA_WAS = "I/He/She/It உடன் was; We/You/They உடன் were."
TA_PLURAL = "பன்மை எழுவாய்க்குப் பன்மை வினை (are, were, have) வரும்."
TA_EVERYONE = "everyone, nobody போன்றவை ஒருமை; is, has, was, does பயன்படுத்துங்கள்."
TA_THERE = "எண்ணிக்கை பன்மை என்றால் There are என்று எழுதுங்கள்."
TA_DOESNT = "He/She/It உடன் doesn't; I/you/we/they உடன் don't."
TA_AUX = "do, does, did-க்குப் பின் மூல வினை மட்டும் வரும் (does he go?)."
TA_PAST = "yesterday, last week, ago போன்ற சொற்கள் இருந்தால் வினையை இறந்தகாலத்தில் எழுதுங்கள்."
TA_MODAL = "can, will, should போன்றவற்றுக்குப் பின் மூல வினை மட்டும் வரும்."
TA_MODAL_TO = "can / will / should-க்குப் பின் \"to\" வராது."
TA_PERFECT = "have / has-க்குப் பின் வினையின் மூன்றாம் வடிவம் வர வேண்டும் (have gone)."
TA_CONT = "இப்போது நடப்பதைச் சொல்ல am/is/are + வினை+ing வேண்டும்."
TA_STATIVE = "know, like, want போன்ற வினைகள் -ing வடிவில் வருவதில்லை; எளிய நிகழ்காலம் பயன்படுத்துங்கள்."
TA_AGREE = "\"agree\" ஒரு வினை; I agree என்று எழுதுங்கள், am சேர்க்க வேண்டாம்."
TA_AN = "உயிரெழுத்து ஒலிக்கு முன் an; மற்றவற்றுக்கு a."
TA_PROF = "தொழிலைச் சொல்லும்போது a/an வேண்டும்: I am a teacher."
TA_THE_PLACE = "நாடு, ஊர் பெயர்களுக்கு முன் the வராது."
TA_PLAY_THE = "விளையாட்டுப் பெயர்களுக்கு முன் the வராது: play cricket."
TA_A_PLURAL = "a / an ஒருமைப் பெயருக்கு மட்டுமே; பன்மைக்கு வராது."

# (pattern, replacement text or function, English message, Tamil hint)
_DAYS = "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
_MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"


def _arrive_fix(m):
    nxt = m.group(2)
    return "%s %s %s" % (m.group(1), "in" if nxt[:1].isupper() else "at", nxt)


PREP_RULES = [
    (r"\b(?:in|at)\s+((?:" + _DAYS + r")s?)\b", "on \\1",
     'Use "on" with days: on Monday.', "நாட்களுக்கு முன் on வரும்: on Monday."),
    (r"\b(?:on|at)\s+(?:the\s+)?(morning|afternoon|evening)\b(?!\s+of)", "in the \\1",
     'Use "in the" with morning, afternoon and evening.', "காலை, மதியம், மாலைக்கு in the வரும்."),
    (r"\b(?:in|on)\s+night\b", "at night",
     'We say "at night".', "இரவில் என்பதற்கு at night என்று சொல்லுங்கள்."),
    (r"\bat\s+the\s+night\b", "at night",
     'We say "at night", without "the".', "at night என்று சொல்லுங்கள்; the வேண்டாம்."),
    (r"\b(?:on|in)\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|o'clock))", "at \\1",
     'Use "at" with clock times: at 5 pm.', "மணி நேரத்துக்கு முன் at வரும்: at 5 pm."),
    (r"\b(?:at|on)\s+((?:19|20)\d\d)\b", "in \\1",
     'Use "in" with years: in 2020.', "ஆண்டுகளுக்கு முன் in வரும்: in 2020."),
    (r"\b(?:on|at)\s+(" + _MONTHS + r")\b(?!\s*\d)", "in \\1",
     'Use "in" with months: in March.', "மாதங்களுக்கு முன் in வரும்: in March."),
    (r"\b(reach(?:ed|es|ing)?)\s+to\b", "\\1",
     'Do not use "to" after "reach": reach Chennai.', "reach-க்குப் பின் to வராது: reach Chennai."),
    (r"\b(discuss(?:ed|es|ing)?)\s+about\b", "\\1",
     'Do not use "about" after "discuss".', "discuss-க்குப் பின் about வராது."),
    (r"\b(is|are|was|were|am)\s+married\s+with\b", "\\1 married to",
     'We say "married to" someone.', "married to என்று சொல்லுங்கள்."),
    (r"\b(listen(?:s|ed|ing)?)\s+(music|songs?|radio|news|him|her|me|them|us)\b", "\\1 to \\2",
     'We say "listen to".', "listen-க்குப் பின் to வேண்டும்."),
    (r"\b(depend(?:s|ed|ing)?)\s+(?:of|from)\b", "\\1 on",
     'We say "depend on".', "depend on என்று சொல்லுங்கள்."),
    (r"\b(good|bad|better|best|poor|excellent)\s+in\s+"
     r"(english|maths?|science|cooking|singing|speaking|writing|sports?|drawing|dancing|tamil|reading)\b",
     "\\1 at \\2", 'We say "good at" a subject or skill.', "திறமைக்கு good at என்று சொல்லுங்கள்."),
    (r"\b(afraid|scared)\s+from\b", "\\1 of",
     'We say "afraid of".', "afraid of என்று சொல்லுங்கள்."),
    (r"\binterested\s+(?:on|at|about)\b", "interested in",
     'We say "interested in".', "interested in என்று சொல்லுங்கள்."),
    (r"\b(angry|upset)\s+on\b", "\\1 with",
     'We say "angry with" a person.', "angry with என்று சொல்லுங்கள்."),
    (r"\b(arrive[sd]?|arriving)\s+to\s+(\w+)", _arrive_fix,
     'Use "at" or "in" after arrive, not "to".', "arrive-க்குப் பின் at அல்லது in வரும்."),
    (r"\b(go|goes|went|going|gone)\s+to\s+(home|abroad|there|here)\b", "\\1 \\2",
     'Do not use "to" before home, abroad, there or here.', "home, abroad, there, here-க்கு முன் to வராது."),
    (r"\b(explain(?:s|ed|ing)?)\s+(me|him|her|us|them)\b", "\\1 to \\2",
     'We say "explain to someone".', "explain to me என்று சொல்லுங்கள்."),
    (r"\bsince\s+(\d+\s+(?:years?|months?|days?|weeks?|hours?))\b", "for \\1",
     'Use "for" with a length of time: for 5 years.', "கால அளவுக்கு for; தொடக்கப் புள்ளிக்கு since."),
    (r"\bfor\s+((?:19|20)\d\d)\b", "since \\1",
     'Use "since" with a starting year: since 2019.', "ஆண்டு தொடக்கத்துக்கு since வரும்."),
    (r"\bby\s+walk(?:ing)?\b", "on foot",
     'We say "on foot".', "on foot என்று சொல்லுங்கள்."),
]
PREP_COMPILED = [(re.compile(p, re.I), r, m, t) for p, r, m, t in PREP_RULES]


# ------------------------------------------------------------------ rules (one sentence)
def _r_spelling(s):
    out = []
    for m in re.finditer(r"(?<![\w'])i(?![\w'])(?!\.\w)", s):
        out.append(_issue(m.start(), m.end(), "I", "spelling", "spelling",
                          'Write the word "I" with a capital letter.',
                          "'I' என்பதை எப்போதும் பெரிய எழுத்தில் (I) எழுத வேண்டும்."))
    for m in re.finditer(r"[A-Za-z']+", s):
        word = m.group(0)
        fix = MISSPELLED.get(word.lower())
        if fix and not (len(word) > 1 and word.isupper()):
            out.append(_issue(m.start(), m.end(), _case(word, fix), "spelling", "spelling",
                              '"%s" is not spelled correctly. Write "%s".' % (word, fix),
                              'எழுத்துப்பிழை: சரியான சொல் "%s".' % fix))
    first = re.search(r"[A-Za-z]", s)
    if first and first.group(0).islower():
        out.append(_issue(first.start(), first.end(), first.group(0).upper(), "spelling", "spelling",
                          "A sentence starts with a capital letter.",
                          "வாக்கியம் பெரிய எழுத்தில் தொடங்க வேண்டும்."))
    return out


def _r_subject_verb(s):
    out = []
    past = bool(RX_PAST_MARK.search(s))
    if not past:
        for m in RX_SV_BASE.finditer(s):
            if _prev_word(s, m.start()) in SKIP_BEFORE:
                continue
            fix = third_of(m.group(2).lower())
            out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), fix), "subject_verb",
                              "subject_verb", 'With "%s" the verb needs -s or -es: "%s %s".'
                              % (m.group(1), m.group(1), fix), TA_SV_THIRD))
        for m in RX_PRON_THIRD.finditer(s):
            base = THIRD[m.group(2).lower()]
            out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), base), "subject_verb",
                              "subject_verb", 'With "%s" use the base verb: "%s %s".'
                              % (m.group(1), m.group(1), base), TA_SV_BASE))
    for rx, word in BE_RULES:
        for m in rx.finditer(s):
            out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), word), "subject_verb",
                              "subject_verb", 'Use "%s" with "%s": %s %s.'
                              % (word, m.group(1), m.group(1), word), TA_BE))
    for rx, word, check_if in WAS_RULES:
        for m in rx.finditer(s):
            if check_if and _prev_word(s, m.start()) in ("if", "wish", "though", "as"):
                continue  # "If I were you" is correct
            out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), word), "subject_verb",
                              "subject_verb", 'Use "%s" with "%s": %s %s.'
                              % (word, m.group(1), m.group(1), word), TA_WAS))
    for m in RX_PLURAL_SUBJ.finditer(s):
        fix = PLURAL_VERB[m.group(2).lower()]
        out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), fix), "subject_verb",
                          "subject_verb", '"%s" is plural, so use "%s".' % (m.group(1), fix), TA_PLURAL))
    for m in RX_EVERYONE.finditer(s):
        fix = SINGULAR_FIX[m.group(2).lower()]
        out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), fix), "subject_verb",
                          "subject_verb", '"%s" is singular, so use "%s".' % (m.group(1), fix), TA_EVERYONE))
    for m in RX_THERE_IS.finditer(s):
        fix = "are" if m.group(1).lower() == "is" else "were"
        out.append(_issue(m.start(1), m.end(1), fix, "subject_verb", "subject_verb",
                          'Use "%s" with a plural noun: There %s many...' % (fix, fix), TA_THERE))
    for m in RX_HE_DONT.finditer(s):
        fix = "does not" if " " in m.group(2) else "doesn't"
        out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), fix), "subject_verb",
                          "subject_verb", 'With "%s" use "%s".' % (m.group(1), fix), TA_DOESNT))
    for m in RX_DO_HE.finditer(s):
        out.append(_issue(m.start(), m.end(), "%s %s" % (_case(m.group(1), "does"), m.group(2)),
                          "subject_verb", "subject_verb",
                          'In questions with "%s" use "does".' % m.group(2), TA_DOESNT))
    for m in RX_I_DOESNT.finditer(s):
        fix = "do not" if " " in m.group(2) else "don't"
        out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), fix), "subject_verb",
                          "subject_verb", 'With "%s" use "%s".' % (m.group(1), fix), TA_DOESNT))
    for m in RX_AFTER_AUX.finditer(s):
        word = m.group(2).lower()
        if word in THIRD:
            base, category = THIRD[word], "subject_verb"
        elif word in PAST_FORMS:
            base, category = PAST_FORMS[word], "tense"
        else:
            continue
        out.append(_issue(m.start(2), m.end(2), base, category,
                          "subject_verb" if category == "subject_verb" else "past_simple",
                          'After "%s" use the base verb: "%s".' % (m.group(1).lower(), base), TA_AUX))
    return out


def _r_tense(s):
    out = []
    if RX_PAST_MARK.search(s):
        for m in RX_PAST_VERB.finditer(s):
            if _prev_word(s, m.start()) in SKIP_BEFORE:
                continue
            word = m.group(2).lower()
            base = THIRD.get(word, word)
            past = past_of(base)
            if past == base:
                continue
            out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), past), "tense", "past_simple",
                              "This sentence is about the past, so use the past form: \"%s %s\"."
                              % (m.group(1), past), TA_PAST))
    for m in RX_MODAL_FORM.finditer(s):
        word = m.group(2).lower()
        base = THIRD.get(word) or PAST_FORMS.get(word)
        out.append(_issue(m.start(2), m.end(2), base, "tense", "modals",
                          'After "%s" use the base verb: "%s %s".' % (m.group(1).lower(), m.group(1).lower(), base),
                          TA_MODAL))
    for m in RX_MODAL_TO.finditer(s):
        out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), m.group(2)), "tense", "modals",
                          'Do not use "to" after "%s".' % m.group(1).lower(), TA_MODAL_TO))
    for m in RX_MODAL_ING.finditer(s):
        base = ING_FORMS[m.group(2).lower()]
        out.append(_issue(m.start(2), m.end(2), base, "tense", "modals",
                          'After "%s" use the base verb: "%s %s".' % (m.group(1).lower(), m.group(1).lower(), base),
                          TA_MODAL))
    for m in RX_PERF_PAST.finditer(s):
        fix = PAST_TO_PARTICIPLE[m.group(2).lower()]
        out.append(_issue(m.start(2), m.end(2), fix, "tense", "present_perfect",
                          'After "%s" use the third form of the verb: "%s".' % (m.group(1).lower(), fix),
                          TA_PERFECT))
    for m in RX_PERF_BASE.finditer(s):
        base = m.group(2).lower()
        fix = PARTICIPLE_DIFF.get(base) or past_of(base)
        out.append(_issue(m.start(2), m.end(2), fix, "tense", "present_perfect",
                          'After "%s" use the third form of the verb: "%s".' % (m.group(1).lower(), fix),
                          TA_PERFECT))
    for m in RX_MISSING_BE.finditer(s):
        if _prev_word(s, m.start()) in ("saw", "see", "watch", "watched", "heard", "hear", "let", "make", "made", "help"):
            continue
        subject = m.group(1)
        be = "am" if subject.lower() == "i" else ("is" if subject.lower() in ("he", "she") else "are")
        out.append(_issue(m.start(), m.end(), "%s %s %s" % (subject, be, m.group(2)), "tense",
                          "present_continuous",
                          'An -ing verb needs am, is or are: "%s %s %s".' % (subject, be, m.group(2)), TA_CONT))
    for m in RX_BE_BASE.finditer(s):
        ing = ing_of(m.group(3).lower())
        out.append(_issue(m.start(), m.end(), "%s %s %s" % (m.group(1), m.group(2), ing), "tense",
                          "present_continuous",
                          'After "%s" use the -ing form: "%s".' % (m.group(2).lower(), ing), TA_CONT))
    for m in RX_STATIVE.finditer(s):
        base = STATIVE[m.group(2).lower()]
        fix = third_of(base) if m.group(1).lower() in ("he", "she") else base
        out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), fix), "tense", "present_simple",
                          '"%s" is not used in the -ing form. Say "%s %s".' % (base, m.group(1), fix), TA_STATIVE))
    for m in RX_AM_AGREE.finditer(s):
        fix = "agrees" if m.group(1).lower() in ("he", "she") else "agree"
        out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), fix), "tense", "present_simple",
                          '"agree" is already a verb. Say "%s %s".' % (m.group(1), fix), TA_AGREE))
    return out


def _r_articles(s):
    out = []
    for m in RX_A_PLURAL.finditer(s):
        out.append(_issue(m.start(), m.end(), m.group(1), "article", "articles",
                          'Do not use "a" or "an" before a plural noun: "%s".' % m.group(1), TA_A_PLURAL))
    first_alpha = re.search(r"[A-Za-z]", s)
    for m in RX_ARTICLE.finditer(s):
        word = m.group(2)
        art = m.group(1)
        if len(word) > 1 and word.isupper():
            continue  # acronyms such as "a UN meeting" are too tricky
        if art == "A" and first_alpha and m.start() > first_alpha.start():
            continue  # a capital A in the middle is a letter (Plan A)
        want = "an" if _vowel_sound(word) else "a"
        if art.lower() == want:
            continue
        reason = "a vowel sound" if want == "an" else "a consonant sound"
        out.append(_issue(m.start(1), m.end(1), _case(art, want), "article", "articles",
                          'Use "%s" before "%s", because it starts with %s.' % (want, word, reason), TA_AN))
    for m in RX_PROF.finditer(s):
        noun = m.group(2)
        art = "an" if noun[:1].lower() in ("a", "e", "i", "o", "u") else "a"
        out.append(_issue(m.start(2), m.end(2), "%s %s" % (art, noun), "article", "articles",
                          'Say "%s %s". A job needs a or an.' % (art, noun), TA_PROF))
    for m in RX_THE_PLACE.finditer(s):
        out.append(_issue(m.start(), m.end(), m.group(1), "article", "articles",
                          'Do not use "the" before "%s".' % m.group(1), TA_THE_PLACE))
    for m in RX_PLAY_THE.finditer(s):
        out.append(_issue(m.start(), m.end(), "%s %s" % (m.group(1), m.group(2)), "article", "articles",
                          'We say "%s %s", without "the".' % (m.group(1), m.group(2)), TA_PLAY_THE))
    return out


def _r_prepositions(s):
    out = []
    for rx, repl, message, tamil in PREP_COMPILED:
        for m in rx.finditer(s):
            fix = repl(m) if callable(repl) else m.expand(repl)
            fix = _case(m.group(0), fix)
            if fix == m.group(0):
                continue
            out.append(_issue(m.start(), m.end(), fix, "preposition", "prepositions", message, tamil))
    return out


RULES = (_r_spelling, _r_subject_verb, _r_tense, _r_articles, _r_prepositions)


def _check_sentence(sentence):
    """Run every rule on one sentence and drop issues that overlap an earlier one."""
    candidates = []
    for rule in RULES:
        try:
            candidates += rule(sentence)
        except Exception:  # noqa: BLE001 - one broken rule must never break the checker
            continue
    candidates.sort(key=lambda c: c[0])  # stable: earlier rules win when starts are equal
    accepted = []
    last_end = -1
    for start, end, fix, category, topic, message, tamil in candidates:
        if start < last_end:
            continue
        last_end = end
        accepted.append(
            {
                "start": start,
                "end": end,
                "wrong": sentence[start:end],
                "fix": fix,
                "category": category,
                "topic": topic,
                "message": message,
                "tamil": tamil,
            }
        )
    return accepted


# ------------------------------------------------------------------ public functions
def check_text(text):
    """Return a list of issue dicts for the whole text (positions are relative to the text)."""
    text = (text or "")[:MAX_TEXT]
    issues = []
    for m in re.finditer(r"[^.!?\n]+", text):
        sentence = m.group(0)
        if not re.search(r"[A-Za-z]", sentence):
            continue
        offset = m.start()
        for item in _check_sentence(sentence):
            item["start"] += offset
            item["end"] += offset
            issues.append(item)
        if len(issues) >= MAX_ISSUES:
            break
    return issues[:MAX_ISSUES]


def apply_fixes(text, issues):
    """Return the text with every suggested fix applied."""
    text = (text or "")[:MAX_TEXT]
    for item in sorted(issues, key=lambda i: i["start"], reverse=True):
        text = text[: item["start"]] + item["fix"] + text[item["end"]:]
    return text


def count_by_category(issues):
    counts = {}
    for item in issues:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
    return counts


def main_category(issues):
    """The most frequent error category, or "ok" when nothing was found."""
    counts = count_by_category(issues)
    if not counts:
        return "ok"
    return sorted(counts.items(), key=lambda kv: (-kv[1], CATEGORIES.index(kv[0])))[0][0]
