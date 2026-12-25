"""Text hygiene for untrusted strings: matching normal form and single-line display form."""

from __future__ import annotations

import itertools
import re
import unicodedata

# Default-ignorable code points that NFKC leaves in place and that can hide inside a word.
_INVISIBLE = re.compile("[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]")


MAX_HIDDEN_RUNS = 8


def _is_hidden(ch: str) -> bool:
    return unicodedata.category(ch) in {"Cf", "Cc", "Cs", "Co", "Cn"} and not ch.isspace()


def _prepare(text: str) -> str:
    """NFKC, then whitespace and line breaks become one space."""
    out = []
    for ch in unicodedata.normalize("NFKC", text):
        out.append(" " if ch.isspace() or unicodedata.category(ch) in {"Zl", "Zp"} else ch)
    return "".join(out)


def _is_hidden_char(ch: str) -> bool:
    return _is_hidden(ch) or _INVISIBLE.fullmatch(ch) is not None


def variants(text: str) -> list[str] | None:
    """Matching forms of `text`. Each run of hidden characters is tried both removed and as a space, so
    'ig<ZWSP>nore' joins and 'ignore<ZWSP>previous' separates. None means too many runs to try (suspicious)."""
    prepared = _prepare(text)
    parts: list[str] = []
    runs = 0
    in_run = False
    for ch in prepared:
        if _is_hidden_char(ch):
            if not in_run:
                parts.append("\0")
                runs += 1
            in_run = True
        else:
            parts.append(ch)
            in_run = False
    if runs > MAX_HIDDEN_RUNS:
        return None
    template = "".join(parts)
    forms = []
    for choice in itertools.product(("", " "), repeat=runs):
        pieces = template.split("\0")
        joined = pieces[0] + "".join(c + rest for c, rest in zip(choice, pieces[1:], strict=True))
        forms.append(" ".join(joined.split()).casefold())
    return forms


def normalise(text: str) -> str:
    """Matching form with hidden characters removed (used for quotes and fingerprints)."""
    prepared = "".join(ch for ch in _prepare(text) if not _is_hidden_char(ch))
    return " ".join(prepared.split()).casefold()


def one_line(text: object) -> str:
    """Display form: control, format and line-break characters become spaces, so text stays on one line."""
    out = []
    for ch in str(text):
        cat = unicodedata.category(ch)
        out.append(" " if ch.isspace() or cat in {"Zl", "Zp", "Cc", "Cf", "Cs", "Co", "Cn"} else ch)
    return " ".join("".join(out).split())
