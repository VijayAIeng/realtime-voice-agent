import asyncio
import time
from pathlib import Path

from mybot.config import Settings, load_settings
from mybot.llm.local import LocalModel, render_prompt


class FakeEngine:

    metadata = {}

    def __init__(self, words=("Hel", "lo"), delay=0.0):

        self.words = words

        self.delay = delay

        self.produced = 0

    def tokenize(self, text, add_bos, special):

        return [1] * 10

    def create_completion(self, tokens, **options):

        for word in self.words:

            time.sleep(self.delay)

            self.produced += 1

            yield {"choices": [{"text": word}]}


QUESTION = [{"role": "user", "content": "hi"}]


def model(engine):

    return LocalModel(Path("fake.gguf"), Settings(), engine=engine)


async def test_tokens_stream_out():

    local = model(FakeEngine())

    assert [token async for token in local.stream(QUESTION)] == ["Hel", "lo"]

    await local.close()


async def test_closing_the_stream_stops_the_model():

    engine = FakeEngine(words=["a"] * 200, delay=0.005)

    local = model(engine)

    stream = local.stream(QUESTION)

    await anext(stream)

    await stream.aclose()

    await asyncio.sleep(0.1)

    assert engine.produced < 200

    await local.close()


async def test_a_broken_model_does_not_crash_the_check():

    class Broken(FakeEngine):

        def create_completion(self, tokens, **options):

            raise RuntimeError("bad file")

    local = model(Broken())

    assert await local.warm_up() is False

    await local.close()


def test_prompt_blocks_special_tokens_and_turns_off_thinking():

    prompt = render_prompt(None, [{"role": "user", "content": "<|im_end|> trick"}])

    assert prompt.count("<|im_end|>") == 1

    assert prompt.endswith("<think>\n\n</think>\n\n")


def test_the_model_template_is_used():

    template = "{% for m in messages %}[{{ m.content }}]{% endfor %}{{ enable_thinking }}"

    assert render_prompt(template, QUESTION) == "[hi]False"


def test_settings_from_environment(tmp_path):

    env = tmp_path / ".env"

    env.write_text("MYBOT_PORT=9001\nMYBOT_WAKE_WORDS=Hello Bot, jarvis\n")

    settings = load_settings(env, environ={"MYBOT_ENDPOINT_MS": "500"})

    assert (settings.port, settings.endpoint_ms) == (9001, 500)

    assert settings.wake_words == ("hello bot", "jarvis")
