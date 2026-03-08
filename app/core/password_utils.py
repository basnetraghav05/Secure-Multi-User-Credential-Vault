from __future__ import annotations


def score_password(password: str) -> int:
    """
    Score password strength from 0 (very weak) to 5 (very strong).
    """
    if not password:
        return 0

    score = 0
    length = len(password)

    if length >= 8:
        score += 1
    if length >= 12:
        score += 1

    has_lower = any(ch.islower() for ch in password)
    has_upper = any(ch.isupper() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    has_symbol = any(not ch.isalnum() for ch in password)

    score += 1 if has_lower and has_upper else 0
    score += 1 if has_digit else 0
    score += 1 if has_symbol else 0

    return min(score, 5)
