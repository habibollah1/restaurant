"""Helpers for validating integer path identifiers."""


def parse_positive_int(value):
    """
    Return a positive integer primary key, or None when the value is invalid.

    Boolean values are rejected because ``True``/``False`` are ``int``
    subclasses in Python.
    """
    if isinstance(value, bool) or value is None:
        return None

    if isinstance(value, int):
        return value if value > 0 else None

    text = str(value).strip()
    if not text.isdigit():
        return None

    number = int(text)
    return number if number > 0 else None
