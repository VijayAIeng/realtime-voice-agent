import re

from mybot.audio.endpointing import Endpointer, Event
from mybot.audio.pcm import FrameSplitter, pcm16_to_float
from mybot.cache.policy import normalise
from mybot.pipeline.metrics import now_ms
from mybot.pipeline.turn import Turn


def strip_wake_word(text, wake_words):

    for wake in sorted(wake_words, key=len, reverse=True):

        pattern = r"^\W*" + r"\W+".join(map(re.escape, wake.split())) + r"\b\W*"

        match = re.match(pattern, text, re.I)

        if match:

            rest = text[match.end() :].strip()

            return rest[:1].upper() + rest[1:] if rest else "Hello"

    return None


class VoiceSession:

    def __init__(self, session_id, services, channel, timers):

        settings = services.settings

        self.session_id = session_id
        self.services = services
        self.channel = channel
        self.timers = timers

        self.splitter = FrameSplitter()
        self.vad = services.speech.vad_model.new_stream()
        self.endpointer = Endpointer(
            threshold=settings.vad_threshold,
            start_ms=settings.start_ms,
            speculate_ms=settings.speculate_ms,
            endpoint_ms=settings.endpoint_ms,
            preroll_ms=settings.preroll_ms,
            max_utterance_ms=settings.max_utterance_ms,
        )

        self.stream = None
        self.turn = None
        self.draft = None
        self.turn_counter = 0
        self.playing = False
        self.wake_required = False
        self.last_speech_ms = 0.0
        self.partial = ""

    @property
    def bot_busy(self):

        running = self.turn is not None and not self.turn.task.done()

        return running or self.playing

    async def feed_audio(self, data):

        for frame in self.splitter.push(pcm16_to_float(data)):

            await self._process(frame)

    async def _process(self, frame):

        settings = self.services.settings

        probability = self.vad.probability(frame)

        required = settings.barge_in_ms if self.bot_busy else None

        events = self.endpointer.push(frame, probability, required)

        if Event.START in events:

            await self._begin_utterance()

            return

        if Event.SPEECH not in events:

            return

        recognizer = self.services.speech.recognizer

        text = await self.services.speech.run_asr(recognizer.accept, self.stream, frame)

        await self._show_partial(text)

        if Event.PAUSE not in events and probability >= settings.vad_threshold:

            self.last_speech_ms = now_ms()

        if Event.RESUME in events:

            await self._drop_draft()

        if Event.SPECULATE in events:

            await self._speculate()

        if Event.END in events:

            await self._finish_utterance()

    async def _begin_utterance(self):

        await self._drop_draft()

        await self.interrupt()

        self.stream = self.services.speech.recognizer.new_stream()

        self.partial = ""

        self.last_speech_ms = now_ms()

        await self.channel.send_json({"type": "state", "value": "listening"})

        recognizer = self.services.speech.recognizer

        for frame in list(self.endpointer.preroll):

            await self.services.speech.run_asr(recognizer.accept, self.stream, frame)

    async def _show_partial(self, text):

        if text and text != self.partial:

            self.partial = text

            await self.channel.send_json({"type": "partial", "text": text})

    def _command(self, text):

        if not normalise(text):

            return None

        if self.wake_required:

            return strip_wake_word(text, self.services.settings.wake_words)

        return strip_wake_word(text, self.services.settings.wake_words) or text

    def _new_turn(self, text, via, speak, started_ms):

        self.turn_counter += 1

        turn = Turn(
            self.turn_counter,
            self.session_id,
            text,
            via,
            speak,
            started_ms,
            self.services,
            self.channel,
        )

        return turn.start(self._start_timer)

    async def _speculate(self):

        recognizer = self.services.speech.recognizer

        asr_started = now_ms()

        text = await self.services.speech.run_asr(recognizer.flush, self.stream)

        asr_ms = round(now_ms() - asr_started)

        await self._show_partial(text)

        command = self._command(text)

        if command:

            self.draft = self._new_turn(command, "voice", True, self.last_speech_ms)

            self.draft.timings["asr_final_ms"] = asr_ms

    async def _finish_utterance(self):

        started = self.last_speech_ms

        draft, self.draft = self.draft, None

        if draft:

            command = self._command(self.partial) or draft.text

            if normalise(command) != normalise(draft.text):

                await draft.cancel()

                draft = None

        else:

            recognizer = self.services.speech.recognizer

            text = await self.services.speech.run_asr(recognizer.flush, self.stream)

            command = self._command(text)

        self.stream = None

        self.endpointer.reset()

        self.vad.reset()

        if command is None:

            await self.channel.send_json({"type": "state", "value": "idle"})

            return

        turn = draft or self._new_turn(command, "voice", True, started)

        turn.timings["endpoint_ms"] = round(now_ms() - started)

        self.turn = turn

        await self.channel.send_json({"type": "state", "value": "thinking"})

        turn.commit(started)

    async def _drop_draft(self):

        if self.draft:

            draft, self.draft = self.draft, None

            await draft.cancel()

    async def handle_text(self, text, speak):

        started = now_ms()

        await self.interrupt()

        self.turn = self._new_turn(text, "text", speak, started)

        self.turn.commit()

    async def interrupt(self):

        if self.turn is None:

            return

        busy = self.bot_busy

        await self.turn.cancel()

        if busy:

            self.playing = False

            await self.channel.send_json({"type": "stop_audio", "turn": self.turn.turn_id})

    def _start_timer(self, seconds):

        self.timers.start(seconds, self._announce_timer)

    async def _announce_timer(self):

        message = "Your timer is finished."

        self.turn_counter += 1

        pcm, sample_rate = await self.services.speech.speak(message)

        await self.channel.send_json({"type": "notice", "text": message})

        await self.channel.send_audio(self.turn_counter, sample_rate, pcm)

    async def reset_listening(self):

        await self._drop_draft()

        self.stream = None

        self.endpointer.reset()

        self.vad.reset()

    async def close(self):

        await self._drop_draft()

        if self.turn:

            await self.turn.cancel()

        self.timers.cancel_all()
