"""Character counting the way X does it.

Follows twitter-text's v3 configuration:
https://github.com/twitter/twitter-text/blob/master/config/v3.json
"""

import re
import unicodedata

import emoji

MAX_LENGTH = 280
URL_LENGTH = 23

# Code point ranges that count as 1. Everything else counts as 2.
_SINGLE_WEIGHT = ((0, 4351), (8192, 8205), (8208, 8223), (8242, 8247))

_URL = re.compile(r"https?://\S+")
# X also links bare domains such as "nasa.gov".
_BARE_DOMAIN = re.compile(
    r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|org|net|gov|edu|io|co|int|space)\b",
    re.IGNORECASE,
)


def contains_link(text: str) -> bool:
    return bool(_URL.search(text) or _BARE_DOMAIN.search(text))


def weighted_length(text: str) -> int:
    """Length of text as X counts it. Bare domains are not handled here."""
    text = unicodedata.normalize("NFC", text)
    text, urls = _URL.subn("", text)
    emojis = emoji.emoji_list(text)
    for found in reversed(emojis):
        text = text[: found["match_start"]] + text[found["match_end"] :]
    characters = sum(
        1 if any(low <= ord(c) <= high for low, high in _SINGLE_WEIGHT) else 2
        for c in text
    )
    return characters + 2 * len(emojis) + URL_LENGTH * urls
