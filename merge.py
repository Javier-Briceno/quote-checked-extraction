"""Merge the checked answers for the pages of one organisation."""
from check import quote_status


def merge(answers, texts, fields):
    """answers: {page: {field: {value, quote}}}, texts: {page: plain text}.

    Returns (result, rejected). Values that differ only in case or spacing are one
    value. If pages disagree, the field has no value and lists every candidate.
    """
    result, rejected = {}, []
    for name in fields:
        found = {}
        for page, text in texts.items():
            field = answers.get(page, {}).get(name) or {}
            status = quote_status(field, text)
            if status == "not found":
                rejected.append({"field": name, "page": page, **field})
            elif status == "ok":
                key = " ".join(field["value"].split()).lower()
                entry = found.setdefault(key, {"value": field["value"], "sources": []})
                entry["sources"].append({"page": page, "quote": field["quote"]})
        candidates = list(found.values())
        if len(candidates) == 1:
            result[name] = {"status": "accepted", **candidates[0]}
        else:
            result[name] = {"status": "conflict" if candidates else "missing", "value": None,
                            "candidates": candidates}
    return result, rejected
