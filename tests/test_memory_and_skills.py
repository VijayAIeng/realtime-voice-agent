import datetime

from mybot.memory.context import ContextBuilder
from mybot.memory.store import MemoryStore
from mybot.skills.router import SkillRouter


def router(store=None):

    clock = lambda: datetime.datetime(2026, 12, 5, 9, 7)

    return SkillRouter(store or MemoryStore(":memory:"), now=clock)


def test_time_and_date():

    assert router().match("What time is it?").reply == "It is 9:07 AM."

    assert router().match("what is the date").reply == "Today is Saturday, 5 December 2026."


def test_timer_understands_words_and_digits():

    assert router().match("Set a timer for ten seconds").timer_seconds == 10

    assert router().match("set a timer for 2 minutes").timer_seconds == 120


def test_remember_waits_for_commit():

    store = MemoryStore(":memory:")

    result = router(store).match("Remember that the key is under the mat")

    assert store.facts() == {}

    result.action()

    assert list(store.facts().values()) == ["the key is under the mat"]


def test_normal_questions_go_to_the_model():

    assert router().match("Explain gravity") is None


def test_context_has_history_and_facts():

    store = MemoryStore(":memory:")

    store.set_fact("name", "Arun")

    store.add_message("s1", "user", "Hello", "text")

    store.add_message("s1", "assistant", "Hi Arun", "text")

    messages = ContextBuilder(store).build("s1", "How are you?")

    assert "name: Arun" in messages[0]["content"]

    assert [m["content"] for m in messages[1:]] == ["Hello", "Hi Arun", "How are you?"]


def test_old_chats_are_recalled():

    store = MemoryStore(":memory:")

    store.add_message("old", "user", "My favourite planet is Saturn", "text")

    messages = ContextBuilder(store).build("new", "Do you remember my favourite planet?")

    assert "Saturn" in messages[0]["content"]


def test_history_is_trimmed_and_sessions_deleted():

    store = MemoryStore(":memory:")

    store.add_message("s", "user", "x" * 100, "text")

    assert len(ContextBuilder(store, char_budget=50).build("s", "hi")) == 2

    store.delete_session("s")

    assert store.sessions() == []
