"""Accept a value only if the quote given for it really appears in the source text."""
import re


def _norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_status(field, text):
    """'empty' (no value), 'ok' or 'not found'. A value without a quote is 'not found'.

    Whitespace and upper/lower case are ignored; everything else must match.
    """
    if not (field.get("value") or "").strip():
        return "empty"
    quote = _norm(field.get("quote") or "")
    return "ok" if quote and quote in _norm(text) else "not found"
