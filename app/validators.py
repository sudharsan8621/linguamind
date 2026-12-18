"""Input validation helpers. Every function returns (clean_value, error_or_None)."""
import re
import unicodedata

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")

# Very common passwords that are always rejected.
COMMON_PASSWORDS = {
    "password1", "password12", "password123", "12345678", "123456789", "1234567890",
    "qwerty123", "qwertyuiop1", "iloveyou1", "welcome123", "abc12345", "admin123",
    "letmein123", "tamil1234", "india12345",
}


def clean_text(value, max_len=255):
    """Remove control characters, collapse spaces, trim and cut to max_len."""
    if value is None:
        return ""
    text = "".join(ch for ch in str(value) if ch in "\n\t " or unicodedata.category(ch)[0] != "C")
    text = re.sub(r"[ \t]+", " ", text).strip()
    return text[:max_len]


def validate_name(value):
    name = clean_text(value, 60).replace("\n", " ")
    if len(name) < 2:
        return name, "Please enter your name (at least 2 letters)."
    if "<" in name or ">" in name:
        return name, "The name cannot contain < or > characters."
    return name, None


def validate_email(value):
    email = clean_text(value, 254).lower()
    if not email:
        return email, "Please enter your email address."
    if not EMAIL_RE.match(email):
        return email, "This email address does not look right."
    return email, None


def validate_password(password):
    """Return an error message or None. Rules: 8-128 chars, a letter and a number."""
    if password is None or len(password) < 8:
        return "Password must have at least 8 characters."
    if len(password) > 128:
        return "Password can have at most 128 characters."
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        return "Password must contain at least one letter and one number."
    if password.lower() in COMMON_PASSWORDS:
        return "This password is too common. Please choose another one."
    return None
