import re


CONTEXT_WORDS = {
    "i", "me", "my", "mine", "we", "our", "us", "it", "its", "that", "this",
    "these", "those", "they", "them", "he", "him", "she", "her", "his", "their",
    "again", "more", "else", "also", "now", "today", "tomorrow", "yesterday",
    "latest", "current", "previous", "last", "you", "your", "one", "there",
}


def normalise(text):

    return " ".join(re.findall(r"[a-z0-9']+", text.lower()))


def cache_key(text):

    words = normalise(text).split()

    if len(words) < 3 or CONTEXT_WORDS.intersection(words):

        return None

    return " ".join(words)
