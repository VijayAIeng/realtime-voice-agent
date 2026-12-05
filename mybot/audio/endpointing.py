from collections import deque
from enum import Enum, auto

from mybot.audio.pcm import FRAME_MS


class Event(Enum):

    START = auto()
    SPEECH = auto()
    PAUSE = auto()
    SPECULATE = auto()
    RESUME = auto()
    END = auto()


class Endpointer:

    def __init__(
        self,
        threshold=0.5,
        start_ms=96,
        speculate_ms=96,
        endpoint_ms=400,
        preroll_ms=640,
        max_utterance_ms=20000,
    ):

        self.threshold = threshold
        self.start_ms = start_ms
        self.speculate_ms = speculate_ms
        self.endpoint_ms = endpoint_ms
        self.max_utterance_ms = max_utterance_ms

        self.preroll = deque(maxlen=max(1, int(preroll_ms / FRAME_MS)))

        self.reset()

    def reset(self):

        self.active = False
        self.speculated = False
        self.voiced_ms = 0.0
        self.silence_ms = 0.0
        self.total_ms = 0.0
        self.preroll.clear()

    def push(self, frame, probability, required_start_ms=None):

        if not self.active:

            return self._wait_for_speech(frame, probability, required_start_ms)

        return self._track_speech(probability)

    def _wait_for_speech(self, frame, probability, required_start_ms):

        self.preroll.append(frame)

        if probability >= self.threshold:

            self.voiced_ms += FRAME_MS

        else:

            self.voiced_ms = 0.0

        needed = self.start_ms if required_start_ms is None else required_start_ms

        if self.voiced_ms >= needed:

            self.active = True
            self.total_ms = self.voiced_ms
            self.silence_ms = 0.0

            return [Event.START]

        return []

    def _track_speech(self, probability):

        self.total_ms += FRAME_MS

        events = [Event.SPEECH]

        still_talking = probability >= self.threshold - 0.15

        if still_talking:

            if self.speculated:

                events.append(Event.RESUME)

            self.speculated = False
            self.silence_ms = 0.0

        else:

            if self.silence_ms == 0.0:

                events.append(Event.PAUSE)

            self.silence_ms += FRAME_MS

        if not self.speculated and self.silence_ms >= self.speculate_ms:

            self.speculated = True
            events.append(Event.SPECULATE)

        if self.silence_ms >= self.endpoint_ms or self.total_ms >= self.max_utterance_ms:

            events.append(Event.END)

        return events
