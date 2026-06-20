SYMBOLS = "!@#$%^&*"


def validate(password: str) -> list[str]:
    """Return a sorted list of rule-violation codes for the given password.

    Codes:
        TOO_SHORT  - len(password) < 8
        TOO_LONG   - len(password) > 64
        NO_UPPER   - no uppercase letter
        NO_LOWER   - no lowercase letter
        NO_DIGIT   - no digit
        NO_SYMBOL  - no character from "!@#$%^&*"
        HAS_SPACE  - contains any whitespace character

    A fully-valid password returns [].
    """
    errors = []
    if len(password) < 8:
        errors.append("TOO_SHORT")
    if len(password) > 64:
        errors.append("TOO_LONG")
    if not any(c.isupper() for c in password):
        errors.append("NO_UPPER")
    if not any(c.islower() for c in password):
        errors.append("NO_LOWER")
    if not any(c.isdigit() for c in password):
        errors.append("NO_DIGIT")
    if not any(c in SYMBOLS for c in password):
        errors.append("NO_SYMBOL")
    if any(c.isspace() for c in password):
        errors.append("HAS_SPACE")
    return sorted(errors)
