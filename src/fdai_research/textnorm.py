"""Text hygiene for untrusted strings: matching normal form and single-line display form."""

from __future__ import annotations

import re
import unicodedata

# Default-ignorable code points that NFKC leaves in place and that can hide inside a word.
_INVISIBLE = re.compile("[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]")


def _drop_hidden(text: str) -> str:
    kept = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch.isspace() or cat in {"Zl", "Zp"}:
            kept.append(" ")
        elif cat in {"Cf", "Cc", "Cs", "Co", "Cn"}:
            continue
        else:
            kept.append(ch)
    return "".join(kept)


def normalise(text: str) -> str:
    """Matching form: NFKC, hidden/format characters removed, whitespace collapsed, casefolded."""
    text = _INVISIBLE.sub("", _drop_hidden(unicodedata.normalize("NFKC", text)))
    return " ".join(text.split()).casefold()


def one_line(text: object) -> str:
    """Display form: control, format and line-break characters become spaces, so text stays on one line."""
    out = []
    for ch in str(text):
        cat = unicodedata.category(ch)
        out.append(" " if ch.isspace() or cat in {"Zl", "Zp", "Cc", "Cf", "Cs", "Co", "Cn"} else ch)
    return " ".join("".join(out).split())
