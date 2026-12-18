# Seed lessons for LinguaMind.
# Each lesson: title, title_ta, level, topic, summary, body, examples, tamil_tip.
# The topic must be a key from app/topics.py and the level one of A1-C2.
# The title is the natural key, so the loader never adds the same title twice.

LESSONS = [
    {
        "title": "Present Simple: Daily Habits",
        "title_ta": "Present Simple: தினசரி பழக்கங்கள்",
        "level": "A1",
        "topic": "present_simple",
        "summary": "Use the present simple for habits, routines and facts.",
        "body": """We use the present simple for things we do every day, for routines and for facts.

Form:
I / you / we / they + base verb: I work, they play.
He / she / it + verb with s: she works, he plays.

Negative: do not (don't) or does not (doesn't) + base verb.
Question: Do / Does + subject + base verb?

Time words: every day, always, usually, often, sometimes, never, on Mondays.

Remember: after he, she and it, the main verb takes s or es (goes, watches). After does or doesn't, the verb has no s.""",
        "examples": [
            "I get up at six o'clock every day.",
            "She works in a bank.",
            "They don't watch TV in the morning.",
            "Does he drink tea? Yes, he does.",
            "The sun rises in the east.",
        ],
        "tamil_tip": "தமிழில் 'அவள் தினமும் வேலைக்குப் போகிறாள்' என்போம். ஆங்கிலத்தில் he / she / it வந்தால் வினையுடன் s சேர்க்க வேண்டும்: she goes. ஆனால் does வந்தால் வினையில் s வேண்டாம்: Does she go?",
    },
    {
        "title": "Present Continuous: Happening Now",
        "title_ta": "Present Continuous: இப்போது நடப்பது",
        "level": "A1",
        "topic": "present_continuous",
        "summary": "Use am / is / are + verb-ing for actions happening now or around now.",
        "body": """We use the present continuous for actions that are happening at this moment and for temporary situations.

Form: am / is / are + verb-ing.
I am eating. She is reading. They are playing.

Negative: am not, isn't, aren't + verb-ing.
Question: Is she reading? Are you listening?

Time words: now, right now, at the moment, today, this week.

Spelling: make becomes making (drop e), run becomes running (double the last letter), play becomes playing.

Some verbs are not normally used in the continuous: know, like, love, want, need, understand. We say I know the answer, not I am knowing the answer.""",
        "examples": [
            "I am studying English now.",
            "Look! It is raining.",
            "They are not working today.",
            "Are you listening to me?",
            "She is staying with her aunt this week.",
        ],
        "tamil_tip": "'நான் இப்போது படித்துக்கொண்டிருக்கிறேன்' என்பதற்கு I am studying now. am / is / are என்ற துணை வினையை மறக்காதீர்கள். I studying now என்பது தவறு.",
    },
    {
        "title": "Past Simple: Finished Actions",
        "title_ta": "Past Simple: முடிந்த செயல்கள்",
        "level": "A2",
        "topic": "past_simple",
        "summary": "Use the past simple for actions that finished at a definite time in the past.",
        "body": """We use the past simple for finished actions in the past, often with a time word.

Regular verbs: add ed. work becomes worked, play becomes played, study becomes studied.
Irregular verbs have special forms: go - went, see - saw, have - had, buy - bought, eat - ate, take - took.

Negative: did not (didn't) + base verb. I didn't go.
Question: Did + subject + base verb? Did you go?

Time words: yesterday, last week, two days ago, in 2019, when I was a child.

Important: after did or didn't, always use the base verb. The past form is only in the positive sentence.""",
        "examples": [
            "I visited my grandmother yesterday.",
            "She bought a new phone last week.",
            "We didn't see the film.",
            "Did you finish your homework?",
            "He went to Chennai two days ago.",
        ],
        "tamil_tip": "தமிழில் வினை இறந்தகாலத்தில் மாறும்: போனேன். ஆங்கிலத்தில் did வந்தால் வினை மறுபடி மாறாது. Did you go? என்பதே சரி, Did you went? தவறு.",
    },
    {
        "title": "Present Perfect: Past and Now",
        "title_ta": "Present Perfect: கடந்த காலமும் இப்போதும்",
        "level": "B1",
        "topic": "present_perfect",
        "summary": "Use have / has + past participle to connect the past with the present.",
        "body": """The present perfect links the past with the present. We do not say exactly when the action happened.

Form: have / has + past participle.
I have finished. She has gone. They have lived here for ten years.

We use it for:
1. Life experience: I have visited Delhi.
2. Recent actions with a result now: I have lost my keys (I can't find them now).
3. Situations that started in the past and continue now, with for and since.

for + a period of time: for two years, for a long time.
since + a starting point: since 2020, since Monday.

Do not use the present perfect with finished-time words such as yesterday, last year or in 2015. Use the past simple instead.

Useful words: ever, never, already, yet, just, recently.""",
        "examples": [
            "I have lived in Madurai since 2018.",
            "She has never eaten sushi.",
            "Have you finished your work yet?",
            "They have known each other for five years.",
            "I have just seen the manager.",
        ],
        "tamil_tip": "'நான் 2018 முதல் இங்கே வசிக்கிறேன்' என்று தமிழில் நிகழ்காலத்தில் சொல்வோம். ஆனால் ஆங்கிலத்தில் I have lived here since 2018 என்று present perfect வேண்டும். I live here since 2018 என்பது தவறு.",
    },
    {
        "title": "Talking About the Future",
        "title_ta": "எதிர்காலத்தைப் பற்றிப் பேசுதல்",
        "level": "A2",
        "topic": "future_forms",
        "summary": "Choose between will, going to and the present continuous for future plans.",
        "body": """English has more than one way to talk about the future.

will + base verb:
- decisions made at the moment of speaking: It's cold. I'll close the window.
- predictions and promises: It will rain tomorrow. I will help you.

be going to + base verb:
- plans and intentions we already decided: I am going to start a course next month.
- predictions with evidence now: Look at those clouds. It is going to rain.

Present continuous:
- fixed arrangements with a time and a place: I am meeting the doctor at 5 pm tomorrow.

Negative: will not (won't), am not / isn't / aren't going to.
Question: Will you come? Are you going to study?

Time words: tomorrow, next week, soon, in two days, tonight.""",
        "examples": [
            "I'll call you later.",
            "She is going to buy a car next year.",
            "We are visiting my uncle on Sunday.",
            "I think India will win the match.",
            "Are you going to apply for the job?",
        ],
        "tamil_tip": "'நான் நாளை வருவேன்' என்பதற்கு I will come tomorrow. ஏற்கனவே திட்டம் போட்டிருந்தால் I am going to come tomorrow என்று சொல்லுங்கள். will-க்குப் பிறகு வினை எப்போதும் அடிப்படை வடிவத்தில் இருக்கும்: will go.",
    },
    {
        "title": "A, An and The",
        "title_ta": "A, An மற்றும் The",
        "level": "A1",
        "topic": "articles",
        "summary": "Learn when to use a, an, the, or no article at all.",
        "body": """Articles are small words before nouns: a, an and the.

a / an means one, not a special one. We use them with singular countable nouns.
Use a before a consonant sound: a book, a teacher, a university (it starts with a y sound).
Use an before a vowel sound: an apple, an hour (the h is silent), an engineer.

the means a specific thing that the listener already knows, or something unique.
I bought a car. The car is red. (We already mentioned it.)
The sun, the moon, the Internet, the president.

No article:
- plural or uncountable nouns in general: I like music. Dogs are loyal.
- names of most countries, cities and people: India, Chennai, Ravi.
- meals, languages and sports: I eat breakfast at 8. She speaks Tamil. He plays cricket.

Remember: the choice depends on the sound, not the spelling.""",
        "examples": [
            "She is an honest girl.",
            "I saw a dog. The dog was very big.",
            "He wants to be an engineer.",
            "The moon is bright tonight.",
            "We play cricket on Sundays.",
        ],
        "tamil_tip": "தமிழில் articles இல்லை, அதனால் அடிக்கடி விடுபடும். 'ஒரு' என்பது a / an போன்றது. 'அந்த' என்று குறிப்பிட்ட ஒன்றைச் சொல்ல the பயன்படுத்துங்கள். எழுத்தை அல்ல, ஒலியைப் பாருங்கள்: an hour, a university.",
    },
    {
        "title": "Prepositions of Time and Place",
        "title_ta": "நேரம் மற்றும் இடத்தின் Prepositions",
        "level": "A1",
        "topic": "prepositions",
        "summary": "Use at, on and in correctly for time and place.",
        "body": """Time:
at + exact time or a point: at 6 o'clock, at night, at noon, at the weekend.
on + days and dates: on Monday, on 15 August, on my birthday.
in + months, years, seasons and long periods: in May, in 2024, in summer, in the morning.

Place:
at + a point or an address: at the bus stop, at home, at school, at 12 Main Street.
on + a surface or a line: on the table, on the wall, on the second floor.
in + an enclosed space, a city or a country: in the room, in Coimbatore, in India.

Movement:
to shows direction: I go to school.
from shows the starting point: She comes from Salem.

Common mistake: we say in the morning but at night, and on Friday morning.""",
        "examples": [
            "The class starts at 9 o'clock.",
            "My birthday is on 12 March.",
            "We moved to this city in 2020.",
            "The keys are on the table.",
            "He lives in Chennai.",
        ],
        "tamil_tip": "தமிழில் 'மணிக்கு', 'அன்று', 'இல்' போன்றவை சொல்லின் பின்னால் வரும். ஆங்கிலத்தில் முன்னால் வரும்: at 5 o'clock, on Monday, in May. நேரம் சிறியதானால் at, நாளுக்கு on, நீண்ட காலத்துக்கு in.",
    },
    {
        "title": "Subject and Verb Agreement",
        "title_ta": "எழுவாயும் வினையும் இணைதல்",
        "level": "A2",
        "topic": "subject_verb",
        "summary": "The verb must match the subject: singular with singular, plural with plural.",
        "body": """A singular subject takes a singular verb. A plural subject takes a plural verb.

The boy plays. The boys play.
My sister lives here. My sisters live here.

Rules to remember:
1. Two subjects joined by and are plural: Ravi and Kumar are friends.
2. each, every, everyone, everybody, someone and nobody are singular: Everyone is here. Each student has a book.
3. Ignore words between the subject and the verb: The box of apples is on the table. (The subject is box, not apples.)
4. There is + singular, there are + plural: There is a pen. There are two pens.
5. Some nouns look plural but are singular: news, mathematics, physics. The news is good.
6. People, police and cattle are plural: The police are here.

Be careful with have: he has, they have. And with do: he does, they do.""",
        "examples": [
            "My brother works in Bangalore.",
            "Ravi and Mala are my neighbours.",
            "Everyone has finished the test.",
            "The price of vegetables is high.",
            "There are three books on the shelf.",
        ],
        "tamil_tip": "தமிழில் வினை மரியாதை மற்றும் பால் பொறுத்து மாறும். ஆங்கிலத்தில் எழுவாய் ஒருமையா பன்மையா என்று பார்த்து வினையைத் தேர்ந்தெடுங்கள். Everyone ஒருமை: Everyone is happy, Everyone are happy அல்ல.",
    },
    {
        "title": "Pronouns: I, Me, My and Mine",
        "title_ta": "Pronouns: I, Me, My, Mine",
        "level": "A1",
        "topic": "pronouns",
        "summary": "Know the subject, object and possessive forms of pronouns.",
        "body": """A pronoun takes the place of a noun.

Subject pronouns (before the verb): I, you, he, she, it, we, they.
Object pronouns (after the verb or a preposition): me, you, him, her, it, us, them.
Possessive adjectives (before a noun): my, your, his, her, its, our, their.
Possessive pronouns (stand alone): mine, yours, his, hers, ours, theirs.

I like her. She likes me.
This is my book. This book is mine.
Their house is big. The big house is theirs.

Common mistakes:
- Say My friend and I went, not Me and my friend went.
- its has no apostrophe when it shows possession: The dog wagged its tail. It's means it is.
- Use reflexive pronouns (myself, himself, themselves) when the subject and object are the same: She hurt herself.""",
        "examples": [
            "He gave me a gift.",
            "Is this pen yours or mine?",
            "They love their teacher, and she loves them.",
            "My brother and I study together.",
            "The cat licked its paws.",
        ],
        "tamil_tip": "தமிழில் 'என்னை', 'எனக்கு', 'என்', 'என்னுடையது' என்று சொல் மாறும். ஆங்கிலத்தில் அதே மாற்றம்: I - me - my - mine. வினைக்கு முன் I, வினைக்குப் பின் me: She helps me.",
    },
    {
        "title": "Making Plural Nouns",
        "title_ta": "பன்மை சொற்களை உருவாக்குதல்",
        "level": "A1",
        "topic": "plurals",
        "summary": "Learn the regular spelling rules and the common irregular plurals.",
        "body": """Most nouns: add s. book - books, pen - pens, car - cars.

Add es after s, x, z, ch, sh: bus - buses, box - boxes, watch - watches, dish - dishes.

Nouns ending in consonant + y: change y to ies. baby - babies, city - cities, story - stories.
Vowel + y just adds s: boy - boys, day - days.

Nouns ending in f or fe: often change to ves. leaf - leaves, knife - knives, wife - wives.

Nouns ending in o: some add es. tomato - tomatoes, potato - potatoes. But photo - photos, piano - pianos.

Irregular plurals (learn them by heart):
man - men, woman - women, child - children, foot - feet, tooth - teeth, person - people, mouse - mice.

Same singular and plural: sheep, fish, deer.

Uncountable nouns have no plural: water, rice, advice, information, furniture. We do not say advices or furnitures.""",
        "examples": [
            "There are three buses at the stop.",
            "The children are playing in the garden.",
            "She has two babies.",
            "I need some advice about my studies.",
            "My teeth are very clean.",
        ],
        "tamil_tip": "தமிழில் 'கள்' சேர்த்தால் பன்மை. ஆங்கிலத்தில் பொதுவாக s சேர்ப்போம், ஆனால் child - children போன்றவை விதிவிலக்கு. rice, water, advice போன்றவற்றுக்குப் பன்மை இல்லை.",
    },
    {
        "title": "Modal Verbs: Can, Should, Must",
        "title_ta": "Modal Verbs: Can, Should, Must",
        "level": "A2",
        "topic": "modals",
        "summary": "Use can, could, should and must for ability, advice and obligation.",
        "body": """Modal verbs are helping verbs. They are followed by the base verb, without to, and they never take s.

can: ability and permission. I can swim. Can I open the window?
could: past ability and polite requests. I could read at four. Could you help me?
should: advice. You should drink more water.
must: strong obligation or a rule. You must wear a helmet.
mustn't: it is forbidden. You mustn't smoke here.
don't have to: it is not necessary. You don't have to come early.
may / might: possibility. It might rain.

Negative: add not after the modal (cannot, should not, must not).
Question: put the modal before the subject. Should I go?

Wrong: She can sings. He musts go. I should to go.
Right: She can sing. He must go. I should go.""",
        "examples": [
            "She can speak three languages.",
            "You should see a doctor.",
            "Students must arrive on time.",
            "You mustn't use your phone in the exam.",
            "Could you open the door, please?",
        ],
        "tamil_tip": "'நீ போக வேண்டும்' என்பதற்கு You must go அல்லது You should go. should என்பது அறிவுரை, must என்பது கட்டாயம். modal-க்குப் பிறகு வினை அடிப்படை வடிவத்தில்: She can sing, She can sings அல்ல.",
    },
    {
        "title": "First and Second Conditionals",
        "title_ta": "முதல் மற்றும் இரண்டாம் Conditionals",
        "level": "B1",
        "topic": "conditionals",
        "summary": "Use the first conditional for real possibilities and the second for unreal or unlikely situations.",
        "body": """A conditional sentence has an if part and a result part.

First conditional (real or very possible future):
If + present simple, will + base verb.
If it rains, we will stay at home.
If you study hard, you will pass.

Second conditional (unreal, imaginary or unlikely):
If + past simple, would + base verb.
If I had a lot of money, I would travel the world.
If I were you, I would apologise. (We use were for all persons in formal English.)

The if part can come second, with no comma: We will stay at home if it rains.

Do not use will in the if part: If it will rain is wrong.

unless means if not: Unless you hurry, you will be late.

The past tense in the second conditional does not talk about the past. It shows that the situation is unreal.""",
        "examples": [
            "If it rains tomorrow, I will take an umbrella.",
            "If she calls, I will tell her the news.",
            "If I won the lottery, I would buy a house.",
            "If I were you, I would talk to the manager.",
            "Unless we leave now, we will miss the train.",
        ],
        "tamil_tip": "'மழை பெய்தால் நாங்கள் வீட்டில் இருப்போம்' என்பது நடக்கக்கூடியது: If it rains, we will stay. 'நான் பறவையாக இருந்தால்' என்பது கற்பனை: If I were a bird, I would fly. if பகுதியில் will போடாதீர்கள்.",
    },
    {
        "title": "Third Conditional and Mixed Forms",
        "title_ta": "மூன்றாம் Conditional மற்றும் கலப்பு வடிவங்கள்",
        "level": "B2",
        "topic": "conditionals",
        "summary": "Talk about imaginary results in the past and their effects now.",
        "body": """Third conditional (unreal past):
If + past perfect, would have + past participle.
If I had studied harder, I would have passed the exam. (But I didn't study, and I didn't pass.)
If they had left earlier, they wouldn't have missed the bus.

It expresses regret or criticism about the past, and it cannot be changed.

Mixed conditionals combine different times.
1. Past condition, present result:
If + past perfect, would + base verb.
If I had taken that job, I would be rich now.
2. Present condition, past result:
If + past simple, would have + past participle.
If she were more careful, she would not have made that mistake.

Other modals are possible in the result clause: might have, could have.
If he had asked, we could have helped him.

Inversion makes the sentence more formal: Had I known, I would have told you.""",
        "examples": [
            "If I had known about the meeting, I would have come.",
            "She would have won if she had practised more.",
            "If we had saved money, we would be on holiday now.",
            "If he were more organised, he wouldn't have lost the file.",
            "Had they listened, they would have avoided the problem.",
        ],
        "tamil_tip": "'அன்று நான் படித்திருந்தால் தேர்ச்சி பெற்றிருப்பேன்' என்பது If I had studied, I would have passed. 'படித்திருந்தால்' என்பதற்கு had studied, 'பெற்றிருப்பேன்' என்பதற்கு would have passed. இது கடந்த காலத்தின் வருத்தத்தைக் காட்டும்.",
    },
    {
        "title": "The Passive Voice",
        "title_ta": "செயப்பாட்டு வினை (Passive Voice)",
        "level": "B1",
        "topic": "passive",
        "summary": "Use be + past participle when the action is more important than who did it.",
        "body": """In an active sentence the subject does the action: The chef cooked the meal.
In a passive sentence the object becomes the subject: The meal was cooked by the chef.

Form: be + past participle. The tense is shown by the verb be.
Present simple: The room is cleaned every day.
Past simple: The bridge was built in 1990.
Present perfect: The work has been finished.
Future: The results will be announced tomorrow.
Modal: This door must be kept closed.

We use the passive when:
- we do not know who did the action: My bike was stolen.
- the doer is not important: English is spoken all over the world.
- we want to focus on the result: The window was broken.

Add by + agent only when it is useful: The Taj Mahal was built by Shah Jahan.

Only transitive verbs (verbs with an object) can be passive. We cannot say It was happened.""",
        "examples": [
            "Rice is grown in Tamil Nadu.",
            "The letter was sent yesterday.",
            "The new library will be opened next month.",
            "My phone has been repaired.",
            "Homework must be submitted on time.",
        ],
        "tamil_tip": "தமிழில் 'கடிதம் அனுப்பப்பட்டது' என்பது செயப்பாட்டு வினை. ஆங்கிலத்தில் The letter was sent. was + sent என்ற அமைப்பை நினைவில் வையுங்கள். யார் செய்தார் என்பது முக்கியமில்லாதபோது passive பயன்படுத்துங்கள்.",
    },
    {
        "title": "Advanced Passive Structures",
        "title_ta": "மேம்பட்ட Passive அமைப்புகள்",
        "level": "C1",
        "topic": "passive",
        "summary": "Use impersonal passives, causative have and passive infinitives in formal English.",
        "body": """Advanced writers use the passive to sound formal and objective.

1. Impersonal passive with reporting verbs (say, believe, think, report, expect, know):
It is said that the company is losing money.
The company is said to be losing money.
He is believed to have left the country. (perfect infinitive for an earlier action)

2. Causative have / get: arrange for someone else to do something.
I had my car repaired. She is having her hair cut. We got the house painted.

3. Passive with modals and perfect forms:
The report should have been submitted yesterday.
The problem could be solved easily.

4. Passive gerund and infinitive:
She hates being told what to do.
He expects to be promoted.
The patient needs to be examined.

5. Passive after verbs with two objects:
She was given a prize. A prize was given to her.

In formal writing, passives help to keep the focus on the process and not the person.""",
        "examples": [
            "The suspect is thought to have fled abroad.",
            "We had the documents translated.",
            "The decision ought to have been made earlier.",
            "He dislikes being interrupted.",
            "The new policy is expected to be introduced in March.",
        ],
        "tamil_tip": "'அவர் நாட்டை விட்டுச் சென்றார் என்று நம்பப்படுகிறது' என்பது He is believed to have left the country. 'நான் என் காரைப் பழுது பார்க்க வைத்தேன்' என்பது I had my car repaired. மற்றவர் செய்யும் வேலைக்கு have + object + past participle.",
    },
    {
        "title": "Comparatives and Superlatives",
        "title_ta": "ஒப்பீடு மற்றும் உயர்வு நிலை",
        "level": "A2",
        "topic": "comparatives",
        "summary": "Compare two things with -er / more and three or more with -est / most.",
        "body": """Comparative: compares two things. Superlative: compares one thing with all the others.

Short adjectives (one syllable): add er / est.
tall - taller - the tallest, fast - faster - the fastest.
Spelling: big - bigger - biggest (double the last letter), happy - happier - happiest (y becomes i).

Long adjectives (two or more syllables): use more / most.
beautiful - more beautiful - the most beautiful, expensive - more expensive - the most expensive.

Irregular:
good - better - the best
bad - worse - the worst
far - farther (further) - the farthest (furthest)

Use than after a comparative: She is taller than me.
Use the before a superlative: He is the tallest boy in the class.
Use as ... as for equality: This book is as good as that one. Not as ... as means less: It is not as cold as yesterday.

Never use two forms together: more taller and most best are wrong.""",
        "examples": [
            "My house is bigger than your house.",
            "This is the most interesting book I have read.",
            "Today is hotter than yesterday.",
            "She is not as tall as her brother.",
            "He is the best player in the team.",
        ],
        "tamil_tip": "தமிழில் 'விட' என்பது than: 'அவனை விட உயரம்' - taller than him. 'எல்லாவற்றிலும் மிக' என்பது the + est: the tallest. more taller என்று இரண்டையும் சேர்க்காதீர்கள்.",
    },
    {
        "title": "Relative Clauses",
        "title_ta": "Relative Clauses: தொடர்புடைய உட்பிரிவுகள்",
        "level": "B1",
        "topic": "relative_clauses",
        "summary": "Join sentences and add information with who, which, that, whose and where.",
        "body": """A relative clause gives more information about a noun.

who: for people. The woman who lives next door is a doctor.
which: for things. The book which I bought is interesting.
that: for people or things in defining clauses. The man that called you is waiting.
whose: possession. I know a girl whose father is a pilot.
where: places. This is the town where I was born.
when: times. I remember the day when we met.

Defining clauses give essential information and have no commas.
The students who study regularly get good marks.

Non-defining clauses give extra information, with commas, and we cannot use that.
My brother, who lives in Dubai, is visiting us. Chennai, which is a big city, is hot.

We can leave out who, which or that when it is the object of the clause:
The film (that) we watched was long.
We cannot leave it out when it is the subject: The man who called you is here.""",
        "examples": [
            "The teacher who taught us yesterday is absent.",
            "This is the phone that I want to buy.",
            "She has a friend whose brother is an actor.",
            "That is the school where my father studied.",
            "My car, which is ten years old, still runs well.",
        ],
        "tamil_tip": "தமிழில் 'நேற்று வந்த ஆசிரியர்' என்று பெயர்ச்சொல்லுக்கு முன்னால் வினையெச்சம் வரும். ஆங்கிலத்தில் பெயர்ச்சொல்லுக்குப் பின்னால் who / which: the teacher who came yesterday. மனிதருக்கு who, பொருளுக்கு which.",
    },
    {
        "title": "Reported Speech",
        "title_ta": "Reported Speech: பிறர் சொன்னதைச் சொல்லுதல்",
        "level": "B2",
        "topic": "reported_speech",
        "summary": "Report what people said by shifting tenses, pronouns and time words.",
        "body": """We use reported (indirect) speech to tell someone what another person said.

Direct: She said, 'I am tired.'
Reported: She said that she was tired.

When the reporting verb is in the past, the tense usually moves one step back:
present simple - past simple: 'I work' - he said he worked.
present continuous - past continuous: 'I am working' - he said he was working.
present perfect - past perfect: 'I have finished' - he said he had finished.
past simple - past perfect: 'I saw it' - he said he had seen it.
will - would, can - could, may - might.

Pronouns change with the speaker: 'I like my job,' she said - She said she liked her job.

Time and place words change:
today - that day, tomorrow - the next day, yesterday - the day before, now - then, here - there, next week - the following week.

Questions: no question order and no do / does.
'Where do you live?' - He asked me where I lived.
Yes/no questions use if or whether: She asked if I was ready.

Commands: He told me to sit down. She asked him not to be late.
say + that, tell + person: She told me that she was busy.""",
        "examples": [
            "He said that he was going to the market.",
            "She told me that she had finished the work.",
            "They asked where the station was.",
            "The teacher asked if we had done our homework.",
            "My mother told me not to go out late.",
        ],
        "tamil_tip": "தமிழில் 'அவன் நான் சோர்வாக இருக்கிறேன் என்றான்' என்று நிகழ்காலத்திலேயே சொல்லலாம். ஆங்கிலத்தில் said என்பது இறந்தகாலம் என்பதால் வினையும் ஒரு படி பின்னால் போகும்: am - was. கேள்வியில் வரிசை சாதாரண வாக்கியம் போல: asked where he lived.",
    },
    {
        "title": "Gerund or Infinitive?",
        "title_ta": "Gerund அல்லது Infinitive?",
        "level": "B1",
        "topic": "gerund_infinitive",
        "summary": "Learn which verbs are followed by -ing and which by to + verb.",
        "body": """After some verbs we use the gerund (verb-ing). After others we use the infinitive (to + base verb).

Verb + gerund:
enjoy, avoid, finish, mind, suggest, keep, practise, consider, miss, give up.
I enjoy reading. She avoided answering. Do you mind opening the window?

Verb + infinitive:
want, decide, hope, plan, need, promise, learn, agree, manage, refuse, afford.
I want to learn English. He decided to leave. They promised to help.

After prepositions we always use the gerund:
She is good at singing. I am interested in learning French. Thanks for helping me.

Verbs that can take both with the same meaning: like, love, hate, start, begin.
I like swimming. I like to swim.

Verbs that change meaning:
stop doing = finish an action: He stopped smoking.
stop to do = pause in order to do something: He stopped to buy water.
remember doing = remember a past action: I remember locking the door.
remember to do = do not forget: Remember to lock the door.

The gerund can also be the subject: Swimming is good exercise.""",
        "examples": [
            "She enjoys cooking for her family.",
            "I decided to join a yoga class.",
            "He is afraid of flying.",
            "We stopped to take photos of the sunset.",
            "Remember to switch off the lights.",
        ],
        "tamil_tip": "'எனக்கு படிக்கப் பிடிக்கும்' என்பதற்கு I like reading அல்லது I like to read. 'விரும்புகிறேன்' (want) வந்தால் to வேண்டும்: want to go. enjoy வந்தால் -ing வேண்டும்: enjoy going. preposition-க்குப் பிறகு எப்போதும் -ing.",
    },
    {
        "title": "Linking Ideas with Connectors",
        "title_ta": "Connectors மூலம் கருத்துகளை இணைத்தல்",
        "level": "B1",
        "topic": "connectors",
        "summary": "Use and, but, so, because, although and however to join ideas clearly.",
        "body": """Connectors join words, sentences and ideas, and they make writing clear.

Adding: and, also, too. I like tea and coffee.
Contrast: but, although, however, while.
Reason: because, since, as.
Result: so, therefore.
Choice: or, otherwise.
Time and order: first, then, after that, finally, meanwhile.

because + reason: I stayed at home because I was ill.
so + result: I was ill, so I stayed at home.

but joins two ideas in one sentence: I was tired, but I finished the work.
although + clause: Although I was tired, I finished the work.
however starts a new sentence and has a comma: I was tired. However, I finished the work.
despite / in spite of + noun or -ing: Despite the rain, we played.

Do not use two contrast words together: Although it was cold, but we went out is wrong. Write: Although it was cold, we went out.

while shows two actions at the same time or a contrast: While I cooked, she cleaned.""",
        "examples": [
            "I was hungry, so I made a sandwich.",
            "She passed the exam because she worked hard.",
            "Although it was late, he kept studying.",
            "I like cricket. However, I don't like football.",
            "Despite feeling tired, they walked home.",
        ],
        "tamil_tip": "தமிழில் 'ஆனால்' என்பதும் 'இருந்தாலும்' என்பதும் தனித்தனி. ஆங்கிலத்தில் although-உடன் but சேர்க்காதீர்கள்: Although it rained, we went out. because என்பது காரணம், so என்பது விளைவு.",
    },
    {
        "title": "Formal Linking Words",
        "title_ta": "முறையான இணைப்புச் சொற்கள்",
        "level": "C1",
        "topic": "connectors",
        "summary": "Use furthermore, nevertheless, consequently and similar words in formal writing.",
        "body": """In essays, reports and formal emails we use more formal linking words.

Adding: furthermore, moreover, in addition, besides.
Contrast: nevertheless, nonetheless, on the other hand, whereas, while.
Concession: in spite of, notwithstanding, even though.
Result: consequently, as a result, therefore, thus, hence.
Purpose: so as to, in order to, with a view to.
Example and emphasis: for instance, in particular, indeed.
Conclusion: in conclusion, to sum up, overall.

Punctuation:
A linking adverb at the start of a sentence is followed by a comma.
The plan is costly. Nevertheless, it is worth the investment.
Between two main clauses, use a semicolon before the linker.
The plan is costly; nevertheless, it is worth the investment.

whereas and while show a contrast inside one sentence.
Urban areas are crowded, whereas rural areas are quiet.

Avoid overuse. One well-chosen linker is better than a long list of them.

in spite of / despite must be followed by a noun, a gerund or the fact that: In spite of the delay, we arrived on time. Despite the fact that it was late, we continued.""",
        "examples": [
            "The company reduced its prices; consequently, sales rose sharply.",
            "Online learning is flexible. Moreover, it is affordable.",
            "The results were poor. Nevertheless, the team stayed positive.",
            "Some people prefer cities, whereas others prefer villages.",
            "In conclusion, regular practice is the key to fluency.",
        ],
        "tamil_tip": "பேச்சுத் தமிழிலும் எழுத்துத் தமிழிலும் வேறுபாடு இருப்பது போல ஆங்கிலத்திலும் உண்டு. பேச்சில் but, so; கட்டுரையில் however, therefore, furthermore. Nevertheless என்பது 'அப்படியிருந்தும்' என்ற பொருள் தரும்.",
    },
    {
        "title": "Making Questions",
        "title_ta": "கேள்விகள் அமைத்தல்",
        "level": "A1",
        "topic": "question_forms",
        "summary": "Form yes/no questions and wh-questions with the correct word order.",
        "body": """Yes / no questions:
With the verb be, put be before the subject: You are a student. - Are you a student?
With other verbs, use do / does / did: Do you like tea? Does she work here? Did they come?
With modals: Can you swim? Should I go?

Wh- questions: wh- word + auxiliary + subject + main verb.
What do you want? Where does he live? When did they arrive? Why are you late? How do you go to work?

Question words:
what (things), where (places), when (time), who (people), whose (owner), which (choice), why (reason), how (manner), how much / how many (quantity), how old / how long.

When who or what is the subject, there is no do / does:
Who lives here? What happened? (not Who does live here?)

After does and did, the main verb is in the base form: Does she like it? Did he go?

Short answers: Yes, I do. No, she doesn't. Yes, they are.
In speech, a rising voice can turn a statement into a question: You are coming?""",
        "examples": [
            "Are you a teacher?",
            "Where do you live?",
            "What time does the film start?",
            "Why did she leave early?",
            "Who is calling you?",
        ],
        "tamil_tip": "தமிழில் கேள்விச் சொல்லுடன் 'ஆ' அல்லது 'என்ன' சேர்ப்போம். ஆங்கிலத்தில் வரிசை முக்கியம்: Where do you live? என்பதே சரி, Where you live? என்பது தவறு. do / does / did-க்குப் பிறகு வினை அடிப்படை வடிவில்.",
    },
    {
        "title": "Much, Many, Some and Any",
        "title_ta": "Much, Many, Some மற்றும் Any",
        "level": "A2",
        "topic": "quantifiers",
        "summary": "Choose the right quantity word for countable and uncountable nouns.",
        "body": """Countable nouns can be counted: books, apples, students.
Uncountable nouns cannot be counted: water, rice, money, time, information.

many + plural countable nouns: How many books do you have? There aren't many people.
much + uncountable nouns: How much water do you need? I don't have much time.
a lot of / lots of: both types, mostly in positive sentences. She has a lot of friends. He drinks a lot of water.

some: positive sentences. I have some questions.
any: negative sentences and questions. I don't have any money. Do you have any questions?
Offers and requests use some: Would you like some tea? Can I have some water?

a few + countable (a small number): A few students were absent.
a little + uncountable (a small amount): There is a little milk left.
few and little without a mean almost none: Few people came. (negative idea)

Use enough before a noun: We have enough chairs. Use too much / too many for more than needed: There is too much noise.""",
        "examples": [
            "How many students are in your class?",
            "I don't have much time today.",
            "There are some mangoes in the basket.",
            "Do you have any brothers or sisters?",
            "We have a little rice and a few vegetables.",
        ],
        "tamil_tip": "எண்ணக்கூடியவற்றுக்கு many, எண்ண முடியாதவற்றுக்கு much. 'எவ்வளவு தண்ணீர்' - how much water, 'எத்தனை புத்தகங்கள்' - how many books. உறுதியான வாக்கியத்தில் some, எதிர்மறை மற்றும் கேள்வியில் any.",
    },
    {
        "title": "Learning Vocabulary in Groups",
        "title_ta": "சொற்களைக் குழுவாகக் கற்றல்",
        "level": "A2",
        "topic": "vocabulary",
        "summary": "Learn new words by theme, word family, opposites and example sentences.",
        "body": """Learning single words from a list is slow. These methods help you remember more.

1. Learn by theme.
Group words together: food (rice, vegetable, spicy, bake), travel (ticket, platform, luggage, delay).

2. Learn word families.
happy - unhappy - happiness - happily
care - careful - careless - carefully
Common endings: -ful, -less, -ness, -ly, -tion. Common beginnings: un-, re-, dis-, pre-.

3. Learn opposites and similar words.
big - small, early - late, cheap - expensive, begin - start, buy - purchase.

4. Learn the word in a sentence.
Do not write only 'borrow'. Write: May I borrow your pen?

5. Note the part of speech and the pronunciation.
Is the word a noun, a verb or an adjective? Say it aloud.

6. Review often.
Look at new words after one day, three days, one week and one month. This is called spaced repetition and the Vocabulary Builder in LinguaMind uses it.

7. Use the words.
Make your own sentence with every new word, and use it in speaking within 24 hours.""",
        "examples": [
            "I will meet you at the platform before the train arrives.",
            "She is a careful driver, but he is careless.",
            "May I borrow your dictionary?",
            "The hotel was cheap, but the food was excellent.",
            "Learning ten new words a day will build your vocabulary quickly.",
        ],
        "tamil_tip": "ஒரு சொல்லை மட்டும் மனப்பாடம் செய்வதை விட வாக்கியத்துடன் கற்றுக்கொள்ளுங்கள். ஒரே குடும்பச் சொற்களைச் சேர்த்துப் படியுங்கள்: care, careful, careless. தினமும் சிறிது நேரம் மீண்டும் பாருங்கள், அதுவே spaced repetition.",
    },
    {
        "title": "Common Collocations",
        "title_ta": "பொதுவான Collocations",
        "level": "B1",
        "topic": "collocations",
        "summary": "Learn which words naturally go together, such as make a decision and heavy rain.",
        "body": """Collocations are words that naturally go together. Using them makes your English sound natural.

make and do:
make: make a mistake, make a decision, make progress, make a phone call, make money, make friends, make an effort.
do: do homework, do the dishes, do your best, do business, do exercise, do someone a favour.

take, have and get:
take: take a photo, take a break, take a bus, take a chance, take care.
have: have a shower, have a meal, have a look, have fun, have a rest.
get: get a job, get ready, get married, get lost, get better.

Adjective + noun:
heavy rain (not strong rain), strong tea, fast food, deep sleep, high price, light traffic.

Verb + noun:
pay attention, keep a promise, break a rule, catch a cold, save time, tell the truth, give advice.

Learn collocations as complete chunks. Do not translate word by word from Tamil, because the verb that fits in Tamil may not fit in English.""",
        "examples": [
            "I made a big mistake in the test.",
            "Please do your homework before dinner.",
            "We had a great time at the festival.",
            "Pay attention to the teacher.",
            "There was heavy rain last night.",
        ],
        "tamil_tip": "தமிழில் 'தேநீர் குடி', 'முடிவு எடு' என்று சொல்வோம். ஆங்கிலத்தில் make a decision (take a decision அல்ல, பெரும்பாலும்), do homework, have a shower. சொல்லுக்குச் சொல் மொழிபெயர்க்காமல் முழு தொடராகக் கற்றுக்கொள்ளுங்கள்.",
    },
    {
        "title": "Phrasal Verbs",
        "title_ta": "Phrasal Verbs: வினை + சிறு சொல்",
        "level": "B1",
        "topic": "phrasal_verbs",
        "summary": "Understand common verb + particle combinations and how they behave in sentences.",
        "body": """A phrasal verb is a verb with a small word (a particle) such as up, off, out, in, on. The meaning is often different from the verb alone.

give up = stop trying or stop a habit: He gave up smoking.
look for = search: I'm looking for my keys.
look after = take care of: She looks after her grandmother.
get on with = have a good relationship with: I get on well with my cousins.
put off = delay: Don't put off your homework.
run out of = have none left: We ran out of milk.
find out = discover information: I found out the answer.
take off = leave the ground (a plane) or remove clothes: The plane took off. Take off your shoes.
turn on / turn off = start or stop a machine or light.
come across = find by chance: I came across an old photo.

Separable phrasal verbs: the object can go in the middle. Turn off the light. Turn the light off. When the object is a pronoun it must go in the middle: Turn it off. (not Turn off it)
Inseparable phrasal verbs: the object always follows. Look after the children. Look after them.

Learn phrasal verbs in sentences, and use a dictionary to check meanings.""",
        "examples": [
            "Please turn off the fan when you leave.",
            "I'm looking for a good English dictionary.",
            "They put off the meeting until Friday.",
            "We have run out of sugar.",
            "She gave up her job to study again.",
        ],
        "tamil_tip": "தமிழிலும் 'எடுத்துக்கொள்', 'விட்டுவிடு' போன்ற கூட்டு வினைகள் உண்டு. அதேபோல் give up என்றால் 'விட்டுவிடு'. சிறு சொல் (up, off, out) பொருளை மாற்றும், அதனால் முழு தொடரையும் ஒன்றாகக் கற்றுக்கொள்ளுங்கள்.",
    },
    {
        "title": "Spelling Rules",
        "title_ta": "எழுத்துப்பிழை தவிர்க்கும் விதிகள்",
        "level": "A2",
        "topic": "spelling",
        "summary": "Learn simple rules for adding endings and for words that are often confused.",
        "body": """Useful spelling rules:

1. i before e, except after c: believe, friend, receive, ceiling.
Exceptions exist: weird, neighbour.

2. Silent e: drop the e before -ing and -ed. make - making, write - writing, love - loved.
Keep the e before a consonant ending: hope - hopeful, care - careful.

3. Double the last consonant when a short word has one vowel and one final consonant:
stop - stopping, run - running, big - bigger, plan - planned.
Do not double after two vowels or two consonants: rain - raining, help - helping.

4. Consonant + y: change y to i before es or ed.
study - studies - studied, carry - carried. But keep y before -ing: studying.

5. Words that sound the same but are spelled differently:
their (belongs to them) / there (place) / they're (they are)
your (belongs to you) / you're (you are)
its (belongs to it) / it's (it is)
to / too / two, hear / here, write / right, know / no.

6. Common difficult words: beautiful, because, different, separate, tomorrow, library, February.""",
        "examples": [
            "I will receive my certificate tomorrow.",
            "She is studying in the library.",
            "They're going to their friend's house over there.",
            "The children were running in the garden.",
            "Your idea is good, but you're too late.",
        ],
        "tamil_tip": "தமிழில் எழுத்தும் ஒலியும் கிட்டத்தட்ட ஒன்றாக இருக்கும். ஆங்கிலத்தில் அப்படி இல்லை, அதனால் விதிகளையும் வார்த்தைகளையும் நினைவில் வைக்க வேண்டும். ஒலி ஒன்றாக இருந்தாலும் their, there, they're வேறு வேறு சொற்கள்.",
    },
    {
        "title": "Tricky Spellings for Advanced Learners",
        "title_ta": "மேம்பட்ட கற்பவர்களுக்கான கடினமான எழுத்துப்பிழைகள்",
        "level": "B2",
        "topic": "spelling",
        "summary": "Master double letters, silent letters, endings and commonly confused words.",
        "body": """Advanced learners often make mistakes with these patterns.

1. Double letters:
accommodate (double c, double m), embarrass (double r, double s), occurrence (double c, double r), necessary (one c, two s), committee (double m, double t), address, success.

2. Silent letters:
knowledge (k), island (s), receipt (p), Wednesday (d), doubt (b), column (n), foreign (g).

3. -ance or -ence, -able or -ible:
independence, performance, difference, existence, important.
acceptable, comfortable, possible, responsible, incredible.

4. Words often confused:
affect (verb) / effect (noun): The weather affects my mood. It has a bad effect.
principal (head) / principle (rule).
complement (go well with) / compliment (praise).
advice (noun) / advise (verb).
practice (noun) / practise (verb, in British English).
lose (verb) / loose (adjective).

5. British and American spelling:
colour / color, centre / center, travelling / traveling, organise / organize, programme / program.
Choose one style and use it consistently in the same text.

Tip: keep a list of your own frequent mistakes and check it before you submit any writing.""",
        "examples": [
            "The hotel can accommodate two hundred guests.",
            "Her knowledge of history is impressive.",
            "The new rule will affect all students.",
            "He gave me good advice, and I will advise others too.",
            "I received a compliment from the principal.",
        ],
        "tamil_tip": "ஆங்கிலத்தில் எழுதப்படும் எல்லா எழுத்தும் உச்சரிக்கப்படுவதில்லை: knowledge-இல் k ஒலிக்காது. உங்களுக்கு அடிக்கடி தவறாகும் சொற்களைத் தனிப் பட்டியலாக எழுதி வைத்து, எழுதுவதற்கு முன் பாருங்கள்.",
    },
    {
        "title": "Past Perfect: The Earlier Past",
        "title_ta": "Past Perfect: அதற்கு முந்திய இறந்தகாலம்",
        "level": "B2",
        "topic": "past_simple",
        "summary": "Use had + past participle for an action that happened before another past action.",
        "body": """The past perfect shows that one past action happened before another past action or time.

Form: had + past participle.
Negative: had not (hadn't) + past participle.
Question: Had + subject + past participle?

When I arrived at the station, the train had already left.
(First the train left. Then I arrived.)
She was tired because she had worked all day.
I didn't recognise him. He had changed a lot.

Common time words: before, after, by the time, already, just, never, when, until.
After she had finished, she went home.
By the time we got there, the film had started.

Use the past simple for the later action and the past perfect for the earlier action.
If the actions follow each other in order and there is no need to stress the order, the past simple is enough: She finished her work and went home.

The past perfect is also used in reported speech (He said he had seen it) and in the third conditional (If I had known, I would have told you).""",
        "examples": [
            "When we reached the cinema, the film had already begun.",
            "He had never flown before that trip.",
            "She had finished her homework before her mother came home.",
            "I realised that I had left my wallet at home.",
            "By the time the doctor came, the patient had recovered.",
        ],
        "tamil_tip": "இரண்டு இறந்தகால நிகழ்வுகளில் முதலில் நடந்ததற்கு had + past participle: 'நான் போவதற்கு முன் ரயில் போயிருந்தது' - The train had left before I arrived. முதலில் நடந்தது past perfect, பின்னால் நடந்தது past simple.",
    },
    {
        "title": "Future Perfect and Future Continuous",
        "title_ta": "Future Perfect மற்றும் Future Continuous",
        "level": "B2",
        "topic": "future_forms",
        "summary": "Talk about actions in progress at a future time and actions finished before a future time.",
        "body": """Future continuous: will be + verb-ing.
It describes an action in progress at a certain time in the future.
This time tomorrow, I will be travelling to Mumbai.
Don't call me at 8. I will be having dinner.
It is also used for polite questions about plans: Will you be using the car this evening?

Future perfect: will have + past participle.
It describes an action that will be finished before a certain time in the future.
By next June, I will have finished my degree.
She will have left by the time you arrive.

Common time expressions: by, by the time, by then, by next week, by 2030, this time next week.

Negative: won't be working, won't have finished.
Question: Will you be working? Will they have arrived?

Contrast:
At 5 pm I will be working. (the work is in progress at 5 pm)
By 5 pm I will have worked for eight hours. (the work is complete, counted up to 5 pm)

After time words such as when, before, after and by the time, use the present simple, not will: By the time you arrive, I will have cooked dinner.""",
        "examples": [
            "This time next week, we will be lying on a beach.",
            "I will be waiting for you at the gate.",
            "By the end of this year, she will have saved enough money.",
            "They will have completed the project by Friday.",
            "Will you be coming to the party tonight?",
        ],
        "tamil_tip": "'நாளை இந்த நேரத்தில் நான் பயணம் செய்துகொண்டிருப்பேன்' - I will be travelling. 'அடுத்த வருடத்துக்குள் நான் படிப்பை முடித்திருப்பேன்' - I will have finished. நடந்துகொண்டிருப்பதற்கு will be + -ing, முடிந்திருப்பதற்கு will have + past participle.",
    },
]
