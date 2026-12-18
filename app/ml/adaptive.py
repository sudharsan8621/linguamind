"""Adaptive placement logic. No database and no web code in this file.

How it works (a light IRT-style model):
* Every CEFR level is an item difficulty on one scale: A1=0, A2=1, B1=2, B2=3, C1=4, C2=5.
* The learner has a hidden ability "theta" on the same scale.
* P(correct) is a logistic curve with a guessing floor of 0.25 (four options).
* After every answer we update a probability distribution over theta (Bayes rule on a grid).
* The next question level is the one closest to the current estimate, so a correct
  answer always moves the test up and a wrong answer always moves it down.
"""
import math

from app.constants import LEVELS

N_LEVELS = len(LEVELS)
MAX_QUESTIONS = 20
MIN_FOR_EARLY_STOP = 15
EARLY_STOP_SD = 0.32

GUESS = 0.25  # chance of a lucky guess with four options
SLOPE = 1.7  # how sharply the chance changes with ability
OFFSET = 0.3  # a learner AT a level answers that level correctly about 70% of the time
PRIOR_MEAN = 1.0  # start the test around A2
PRIOR_SD = 1.5

# ability grid from -0.5 to 5.5 in steps of 0.05 (121 points)
GRID = [-0.5 + 0.05 * i for i in range(121)]


def p_correct(theta, level_idx, slope=SLOPE):
    """Probability that a learner with ability theta answers a question of this level correctly."""
    z = slope * (theta - (level_idx - OFFSET))
    return GUESS + (1.0 - GUESS) / (1.0 + math.exp(-z))


# Pre-computed log-likelihood tables so every update is just 121 additions.
_LOG_OK = [[math.log(p_correct(t, lv)) for t in GRID] for lv in range(N_LEVELS)]
_LOG_BAD = [[math.log(1.0 - p_correct(t, lv)) for t in GRID] for lv in range(N_LEVELS)]
_PRIOR = [-0.5 * ((t - PRIOR_MEAN) / PRIOR_SD) ** 2 for t in GRID]


class Posterior:
    """Belief about the learner's ability, updated one answer at a time."""

    def __init__(self, answers=()):
        self.logp = list(_PRIOR)
        self.n = 0
        for level_idx, ok in answers:
            self.update(level_idx, ok)

    def update(self, level_idx, ok):
        table = _LOG_OK[level_idx] if ok else _LOG_BAD[level_idx]
        self.logp = [a + b for a, b in zip(self.logp, table)]
        self.n += 1

    def mean_sd(self):
        top = max(self.logp)
        weights = [math.exp(x - top) for x in self.logp]
        total = sum(weights)
        mean = sum(t * w for t, w in zip(GRID, weights)) / total
        var = sum(((t - mean) ** 2) * w for t, w in zip(GRID, weights)) / total
        return mean, math.sqrt(var)


def estimate(answers):
    """answers: list of (level_idx, correct). Returns (theta_mean, theta_sd)."""
    return Posterior(answers).mean_sd()


def target_level(mean):
    """Level index of the most informative next question for ability estimate `mean`."""
    return max(0, min(N_LEVELS - 1, int(math.floor(mean + OFFSET + 0.5))))


def level_from_theta(theta):
    """Plain rule-based level index from an ability estimate."""
    return max(0, min(N_LEVELS - 1, int(math.floor(theta + 0.5))))


def next_level(answers):
    mean, _ = estimate(answers)
    return target_level(mean)


def is_finished(n_answered, sd, max_questions=MAX_QUESTIONS):
    """Stop after 20 questions, or after 15 if the estimate is already very sure."""
    if n_answered >= max_questions:
        return True
    return n_answered >= MIN_FOR_EARLY_STOP and sd < EARLY_STOP_SD
