"""Synthetic placement sessions so the level model has training data from day one.

Each fake learner has a true CEFR level. We run the SAME adaptive test logic that real
learners get, and answer with a probability that depends on the true level. Every row is
marked is_synthetic=True, so real learner data can be weighted higher later.
"""
import random
from datetime import datetime, timedelta

from sqlalchemy import func, select

from app.constants import LEVELS
from app.ml import log
from app.ml.adaptive import Posterior, is_finished, p_correct, target_level
from app.models.learning import Interaction
from app.topics import TOPICS

SESSIONS_PER_LEVEL = 70
MIN_SYNTHETIC_ROWS = 2000
SEED = 20240601


def simulate_session(rng, true_idx):
    """Run one fake placement test. Returns a list of (level_idx, correct, seconds)."""
    theta_true = true_idx + rng.gauss(0.0, 0.3)  # people near a boundary exist
    slope = max(0.9, rng.gauss(1.6, 0.25))  # a little different from the model's own slope
    post = Posterior()
    rows = []
    while True:
        mean, sd = post.mean_sd()
        if is_finished(post.n, sd):
            break
        lvl = target_level(mean)
        p = p_correct(theta_true, lvl, slope) * 0.97  # 3% careless slips
        ok = rng.random() < p
        expected_secs = 9.0 + 3.0 * lvl + 2.0 * (lvl - theta_true)
        secs = min(90.0, max(2.5, rng.gauss(expected_secs, 3.0)))
        post.update(lvl, ok)
        rows.append((lvl, ok, round(secs, 1)))
    return rows


def _flush(db, batch):
    if batch:
        db.bulk_insert_mappings(Interaction, batch)
        batch.clear()


def ensure_synthetic(db):
    """Create the synthetic interaction records once. Returns the number of rows added."""
    have = (
        db.execute(
            select(func.count(Interaction.id))
            .where(Interaction.is_synthetic.is_(True))
            .where(Interaction.kind == "placement")
        ).scalar()
        or 0
    )
    if have >= MIN_SYNTHETIC_ROWS:
        return 0

    rng = random.Random(SEED)
    topics = list(TOPICS.keys())
    now = datetime.utcnow()
    batch = []
    total = 0
    session_no = 0
    for true_idx, true_level in enumerate(LEVELS):
        for _ in range(SESSIONS_PER_LEVEL):
            session_no += 1
            ref = f"syn-{session_no:05d}"
            clock = now - timedelta(days=rng.randint(0, 60), minutes=rng.randint(0, 1400))
            for lvl, ok, secs in simulate_session(rng, true_idx):
                clock += timedelta(seconds=secs + 2)
                batch.append(
                    {
                        "user_id": None,
                        "session_ref": ref,
                        "kind": "placement",
                        "question_id": None,
                        "level": LEVELS[lvl],
                        "topic": rng.choice(topics),
                        "chosen": None,
                        "correct": bool(ok),
                        "time_taken": secs,
                        "user_level": true_level,
                        "is_synthetic": True,
                        "created_at": clock,
                    }
                )
                total += 1
            if len(batch) >= 2000:
                _flush(db, batch)
    _flush(db, batch)
    db.commit()  # one transaction: either all synthetic rows exist or none
    log(f"Synthetic data: added {total} placement interactions in {session_no} sessions")
    return total
