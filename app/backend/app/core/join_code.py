"""Academy join code (FR-1.8, CR-01 rule 3). Pure helpers; the uniqueness check lives with the Academy model."""
import secrets

# 31 characters: no 0, O, 1, I or L (they look alike when a code is read out or copied by hand).
JOIN_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
JOIN_CODE_LENGTH = 8


def generate_join_code() -> str:
    """A random code from the cryptographically secure generator. Not checked for uniqueness."""
    return "".join(secrets.choice(JOIN_CODE_ALPHABET) for _ in range(JOIN_CODE_LENGTH))


def normalize_join_code(raw: str) -> str:
    """What the user typed -> the stored form: any case, surrounding spaces ignored."""
    return raw.strip().upper()
