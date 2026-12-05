import asyncio

from mybot.pipeline.timers import TimerBox
from mybot.pipeline.voice_session import VoiceSession
from tests.fakes import FakeChannel, FakeModel, FakeRecognizer, build_services, loud, quiet


def new_session(**kwargs):

    services = build_services(**kwargs)

    channel = FakeChannel()

    return services, channel, VoiceSession("a" * 32, services, channel, TimerBox())


async def finish(session):

    await session.turn.task


async def test_speech_becomes_text_reply_and_audio():

    services, channel, session = new_session()

    await session.feed_audio(loud(600) + quiet(600))

    await finish(session)

    assert channel.of_type("user")[0]["text"] == "Tell me about space"

    assert channel.audio

    assert channel.of_type("metrics")[0]["source"] == "llm"

    saved = services.store.session_messages("a" * 32)

    assert [m["role"] for m in saved] == ["user", "assistant"]


async def test_nothing_is_sent_or_saved_before_the_endpoint():

    services, channel, session = new_session()

    await session.feed_audio(loud(600) + quiet(250))

    await asyncio.sleep(0.05)

    assert session.draft is not None

    assert not channel.audio

    assert services.store.sessions() == []

    await session.close()


async def test_resuming_speech_throws_the_draft_away():

    services, channel, session = new_session()

    await session.feed_audio(loud(600) + quiet(250))

    first = session.draft

    await session.feed_audio(loud(300))

    assert session.draft is None

    assert first.task.cancelled()

    await session.close()


async def test_barge_in_stops_the_bot():

    model = FakeModel(tokens=["word. "] * 50, delay=0.02)

    services, channel, session = new_session(model=model)

    await session.feed_audio(loud(600) + quiet(600))

    await asyncio.sleep(0.1)

    await session.feed_audio(loud(500))

    assert channel.of_type("stop_audio")

    assert session.turn.task.done()

    await session.close()


async def test_wake_word_mode_ignores_other_speech():

    services, channel, session = new_session()

    session.wake_required = True

    await session.feed_audio(loud(600) + quiet(600))

    assert session.turn is None

    assert services.store.sessions() == []


async def test_wake_word_mode_accepts_the_wake_word():

    recognizer = FakeRecognizer("Hey bot what time is it")

    services, channel, session = new_session(recognizer=recognizer)

    session.wake_required = True

    await session.feed_audio(loud(600) + quiet(600))

    await finish(session)

    assert channel.of_type("metrics")[0]["source"] == "skill"


async def test_typed_chat_uses_the_cache_second_time():

    services, channel, session = new_session()

    for _ in range(2):

        await session.handle_text("What is a black hole", speak=False)

        await finish(session)

    assert [m["source"] for m in channel.of_type("metrics")] == ["llm", "cache"]

    assert len(services.model.calls) == 1

    assert not channel.audio


async def test_a_late_word_replaces_the_early_guess():

    recognizer = FakeRecognizer("Tell me about the")

    services, channel, session = new_session(recognizer=recognizer)

    await session.feed_audio(loud(600) + quiet(250))

    recognizer.text = "Tell me about the ocean"

    await session.feed_audio(quiet(400))

    await finish(session)

    assert [event["text"] for event in channel.of_type("user")] == ["Tell me about the ocean"]
