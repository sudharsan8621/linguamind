"""Shared constants: CEFR levels and user roles."""

LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

# level -> (English name, Tamil name)
LEVEL_INFO = {
    "A1": ("Beginner", "தொடக்கநிலை"),
    "A2": ("Elementary", "அடிப்படை நிலை"),
    "B1": ("Intermediate", "இடைநிலை"),
    "B2": ("Upper intermediate", "மேல் இடைநிலை"),
    "C1": ("Advanced", "மேம்பட்ட நிலை"),
    "C2": ("Proficient", "தேர்ச்சி நிலை"),
}

ROLE_LEARNER = "learner"
ROLE_ADMIN = "admin"
ROLES = (ROLE_LEARNER, ROLE_ADMIN)
