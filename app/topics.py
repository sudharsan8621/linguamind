"""Grammar and skill topics shared by questions, lessons, mistake tracking and recommendations.

key -> (English name, Tamil name, short Tamil hint)
"""

TOPICS = {
    "present_simple": (
        "Present simple",
        "நிகழ்கால எளிய வினை",
        "பழக்கம், உண்மை ஆகியவற்றைச் சொல்ல. He/She/It உடன் வினையின் இறுதியில் -s/-es சேர்க்க வேண்டும்.",
    ),
    "present_continuous": (
        "Present continuous",
        "நிகழ்கால தொடர்வினை",
        "இப்போது நடந்துகொண்டிருப்பதைச் சொல்ல: am/is/are + வினை+ing.",
    ),
    "past_simple": (
        "Past simple",
        "இறந்தகால எளிய வினை",
        "முடிந்துபோன செயலுக்கு வினையின் இறந்தகால வடிவம். கேள்வி, மறுப்பில் did + மூல வினை.",
    ),
    "present_perfect": (
        "Present perfect",
        "நிகழ்கால முற்றுவினை",
        "have/has + மூன்றாம் வடிவம். அனுபவம் அல்லது இப்போதும் தொடர்பு உள்ள செயலுக்கு. for/since உடன் வரும்.",
    ),
    "future_forms": (
        "Future forms",
        "எதிர்காலம்",
        "will = அப்போதே எடுத்த முடிவு அல்லது கணிப்பு; going to = ஏற்கனவே திட்டமிட்டது.",
    ),
    "articles": (
        "Articles (a, an, the)",
        "கட்டுரைச் சொற்கள்",
        "தமிழில் a/an/the இல்லை. உயிரெழுத்து ஒலிக்கு முன் an, பொதுவான ஒன்றுக்கு a, குறிப்பிட்ட ஒன்றுக்கு the.",
    ),
    "prepositions": (
        "Prepositions",
        "முன்னிடைச் சொற்கள்",
        "in/on/at போன்றவை தமிழில் வேற்றுமை உருபுகளாக வரும். நேரம், இடத்துக்கு ஏற்ப சரியானதைத் தேர்ந்தெடுங்கள்.",
    ),
    "subject_verb": (
        "Subject-verb agreement",
        "எழுவாய்-பயனிலை இசைவு",
        "ஒருமை எழுவாய்க்கு ஒருமை வினை (He goes), பன்மைக்குப் பன்மை வினை (They go).",
    ),
    "pronouns": (
        "Pronouns",
        "பிரதிப்பெயர்கள்",
        "I/me/my, he/him/his போன்ற வடிவங்களை இடத்துக்கு ஏற்றபடி பயன்படுத்துங்கள்.",
    ),
    "plurals": (
        "Nouns and plurals",
        "பெயர்ச்சொல்லும் பன்மையும்",
        "பெரும்பாலும் -s சேர்க்கவும்; man→men, child→children போன்றவை மாறுபடும். எண்ண முடியாத பெயர்களுக்குப் பன்மை இல்லை.",
    ),
    "modals": (
        "Modal verbs",
        "துணை வினைகள்",
        "can, must, should போன்றவற்றுக்குப் பின் மூல வினை மட்டும் வரும் (She can swim).",
    ),
    "conditionals": (
        "Conditionals",
        "நிபந்தனை வாக்கியங்கள்",
        "If + நிகழ்காலம் → will (சாத்தியம்); If + இறந்தகாலம் → would (கற்பனை).",
    ),
    "passive": (
        "Passive voice",
        "செயப்பாட்டு வினை",
        "be + மூன்றாம் வடிவம். செய்பவரை விடச் செயலுக்கு முக்கியத்துவம் தரும்போது பயன்படும்.",
    ),
    "comparatives": (
        "Comparatives and superlatives",
        "ஒப்பீடு",
        "சிறிய சொல்: taller/tallest; நீண்ட சொல்: more/most beautiful.",
    ),
    "relative_clauses": (
        "Relative clauses",
        "தொடர்புடைய உட்பிரிவுகள்",
        "who = ஆள், which = பொருள், that = இரண்டுக்கும் பயன்படும்.",
    ),
    "reported_speech": (
        "Reported speech",
        "மறைமுகக் கூற்று",
        "பிறர் சொன்னதைச் சொல்லும்போது வினையின் காலம் ஒரு படி பின்னோக்கிச் செல்லும்.",
    ),
    "gerund_infinitive": (
        "Gerunds and infinitives",
        "வினைப்பெயரும் வினையெச்சமும்",
        "enjoy + -ing, want + to + வினை. சில வினைகளுக்குப் பின் எது வரும் என்பதை நினைவில் வையுங்கள்.",
    ),
    "connectors": (
        "Linking words",
        "இணைப்புச் சொற்கள்",
        "because = காரணம், but/however = மாறுபாடு, so/therefore = விளைவு.",
    ),
    "question_forms": (
        "Questions and word order",
        "கேள்வி வாக்கிய அமைப்பு",
        "Do/Does/Did + எழுவாய் + மூல வினை. Wh-சொல் வாக்கியத்தின் தொடக்கத்தில் வரும்.",
    ),
    "quantifiers": (
        "Quantifiers",
        "அளவுச் சொற்கள்",
        "many = எண்ணக்கூடியவை, much = எண்ண முடியாதவை; a few / a little.",
    ),
    "vocabulary": (
        "Vocabulary in context",
        "சொல்லின் பொருள்",
        "வாக்கியத்தின் சூழலைப் பார்த்துச் சரியான சொல்லின் பொருளைத் தேர்ந்தெடுங்கள்.",
    ),
    "collocations": (
        "Collocations",
        "சொல் இணைவுகள்",
        "சில சொற்கள் எப்போதும் சேர்ந்தே வரும்: make a decision, do homework.",
    ),
    "phrasal_verbs": (
        "Phrasal verbs",
        "தொடர் வினைகள்",
        "வினை + சிறு சொல் சேர்ந்து புதிய பொருள் தரும்: give up = விட்டுவிடு.",
    ),
    "spelling": (
        "Spelling",
        "எழுத்துப்பிழை",
        "பொதுவான பிழைகளைக் கவனியுங்கள்: receive (c-க்குப் பின் ei), separate, necessary.",
    ),
}


def topic_choices():
    """(key, English name) pairs for select boxes."""
    return [(key, value[0]) for key, value in TOPICS.items()]


def topic_name(key):
    """Readable name for a topic key (also works for free-text themes like 'family')."""
    if key in TOPICS:
        return TOPICS[key][0]
    return str(key or "").replace("_", " ").capitalize()


def topic_hint(key):
    """Short Tamil hint for a topic key (empty text for unknown topics)."""
    return TOPICS[key][2] if key in TOPICS else ""
