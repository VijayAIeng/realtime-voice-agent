import re


PATTERNS = (
    ("name", re.compile(r"\bmy name is ([a-z][a-z ]{1,30})", re.I)),
    ("city", re.compile(r"\bi live in ([a-z][a-z ]{1,30})", re.I)),
    ("work", re.compile(r"\bi work (?:at|for) ([a-z0-9][a-z0-9 ]{1,40})", re.I)),
    ("likes", re.compile(r"\bi (?:like|love|enjoy) ([a-z0-9][a-z0-9 ]{1,40})", re.I)),
)

STOP_WORDS = re.compile(r"\s+(?:and|but|so|because)\s+.*$", re.I)


def extract_facts(text):

    found = {}

    for key, pattern in PATTERNS:

        match = pattern.search(text)

        if match:

            value = STOP_WORDS.sub("", match.group(1)).strip()

            if value:

                found[key] = value.title() if key in ("name", "city") else value

    return found
