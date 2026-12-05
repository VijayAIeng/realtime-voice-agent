import asyncio

import numpy as np

from mybot.config import Settings
from mybot.llm.base import LanguageModel
from mybot.memory.store import MemoryStore
from mybot.pipeline.services import Services, SpeechService


class FakeVadStream:

    def probability(self, frame):

        return 0.9 if np.abs(frame).mean() > 0.1 else 0.0

    def reset(self):

        pass


class FakeVad:

    def new_stream(self):

        return FakeVadStream()


class FakeRecognizer:

    def __init__(self, text="Tell me about space"):

        self.text = text

    def new_stream(self):

        return object()

    def accept(self, stream, samples):

        return self.text

    def flush(self, stream):

        return self.text


class FakeSynthesizer:

    def __init__(self):

        self.calls = []

    def synthesize(self, text):

        self.calls.append(text)

        return b"\x01\x00" * 100, 16000


class FakeModel(LanguageModel):

    name = "fake"

    def __init__(self, tokens=("Space is ", "very big. ", "It is also quiet."), delay=0.0):

        self.tokens = tokens

        self.delay = delay

        self.calls = []

    async def stream(self, messages):

        self.calls.append(messages)

        for token in self.tokens:

            await asyncio.sleep(self.delay)

            yield token


class FakeChannel:

    def __init__(self):

        self.events = []

        self.audio = []

    async def send_json(self, payload):

        self.events.append(payload)

    async def send_audio(self, turn_id, sample_rate, pcm):

        self.audio.append(turn_id)

    def of_type(self, kind):

        return [event for event in self.events if event["type"] == kind]


def build_services(recognizer=None, model=None):

    speech = SpeechService(FakeVad(), recognizer or FakeRecognizer(), FakeSynthesizer())

    return Services(
        Settings(llm_provider="echo"),
        speech=speech,
        model=model or FakeModel(),
        store=MemoryStore(":memory:"),
    )


def loud(milliseconds):

    return (np.full(int(16 * milliseconds), 12000, dtype="<i2")).tobytes()


def quiet(milliseconds):

    return np.zeros(int(16 * milliseconds), dtype="<i2").tobytes()
