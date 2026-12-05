from mybot.cache.lru import LRUCache
from mybot.cache.policy import cache_key
from mybot.memory.facts import extract_facts
from mybot.pipeline.voice_session import strip_wake_word
from mybot.speech.asr import tidy_transcript
from mybot.speech.chunker import SentenceChunker, clean_for_speech


def chunks(tokens):

    chunker = SentenceChunker()

    out = [piece for token in tokens for piece in chunker.push(token)]

    return out + list(chunker.flush())


def test_first_chunk_leaves_early_at_a_comma():

    result = chunks(["Sure thing friend, ", "the sky is blue. ", "Done."])

    assert result == ["Sure thing friend,", "the sky is blue.", "Done."]


def test_decimals_are_not_split():

    assert chunks(["Pi is 3.14 roughly. "]) == ["Pi is 3.14 roughly."]


def test_markdown_and_emoji_are_not_spoken():

    assert clean_for_speech("**Hello** `world` \U0001F600") == "Hello world"


def test_cache_only_for_standalone_questions():

    assert cache_key("What is a black hole?") == "what is a black hole"

    assert cache_key("Tell me more about it") is None

    assert cache_key("What is my name?") is None


def test_lru_evicts_and_expires():

    now = [0.0]

    cache = LRUCache(capacity=2, ttl_seconds=10, clock=lambda: now[0])

    for key in "abc":

        cache.put(key, key)

    assert cache.get("a") is None

    assert cache.get("c") == "c"

    now[0] = 11

    assert cache.get("c") is None


def test_facts_are_extracted():

    found = extract_facts("My name is arun and I live in chennai")

    assert found == {"name": "Arun", "city": "Chennai"}


def test_wake_word():

    words = ("hey bot", "my bot")

    assert strip_wake_word("Hey bot, what time is it", words) == "What time is it"

    assert strip_wake_word("Hey bottle", words) is None


def test_upper_case_transcripts_are_tidied():

    assert tidy_transcript("  HELLO   THERE ") == "Hello there"
