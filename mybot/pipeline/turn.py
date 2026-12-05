import asyncio
import logging
from contextlib import aclosing

from mybot.pipeline.metrics import now_ms
from mybot.speech.chunker import SentenceChunker


log = logging.getLogger("mybot")


def log_failure(task):

    if not task.cancelled() and task.exception():

        log.error("Turn failed", exc_info=task.exception())


class Turn:

    def __init__(self, turn_id, session_id, text, via, speak, started_ms, services, channel):

        self.turn_id = turn_id
        self.session_id = session_id
        self.text = text
        self.via = via
        self.speak = speak
        self.started_ms = started_ms
        self.services = services
        self.channel = channel

        self.gate = asyncio.Event()
        self.answer = ""
        self.timings = {}
        self.reply = None
        self.saved = False
        self.task = None

    def start(self, on_timer):

        self.on_timer = on_timer

        self.task = asyncio.create_task(self._run())

        self.task.add_done_callback(log_failure)

        return self

    def commit(self, started_ms=None):

        if started_ms is not None:

            self.started_ms = started_ms

        self.gate.set()

    async def cancel(self):

        if self.task is None:

            return

        interrupted = not self.task.done()

        self.task.cancel()

        try:

            await self.task

        except asyncio.CancelledError:

            pass

        except Exception:

            log.debug("Cancelled turn had already failed")

        if interrupted and self.gate.is_set():

            self._save()

    async def _run(self):

        prepared_at = now_ms()

        self.reply = self.services.responder.prepare(self.session_id, self.text)

        pieces = asyncio.Queue()

        producer = asyncio.create_task(self._produce(pieces, prepared_at))

        try:

            await self._deliver(pieces)

            await producer

        finally:

            if not producer.done():

                producer.cancel()

                await asyncio.gather(producer, return_exceptions=True)

    async def _produce(self, pieces, prepared_at):

        chunker = SentenceChunker()

        try:

            async with aclosing(self.reply.tokens) as tokens:

                async for token in tokens:

                    self.timings.setdefault("llm_first_token_ms", round(now_ms() - prepared_at))

                    await pieces.put(("token", token))

                    if self.speak:

                        for sentence in chunker.push(token):

                            await pieces.put(("audio", await self._synthesize(sentence)))

            if self.speak:

                for sentence in chunker.flush():

                    await pieces.put(("audio", await self._synthesize(sentence)))

        finally:

            pieces.put_nowait(("end", None))

    async def _synthesize(self, sentence):

        started = now_ms()

        audio = await self.services.speech.speak(sentence)

        self.timings.setdefault("tts_first_ms", round(now_ms() - started))

        return audio

    async def _deliver(self, pieces):

        await self.gate.wait()

        self.reply.commit()

        self.services.store.add_message(self.session_id, "user", self.text, self.via)

        await self.channel.send_json(
            {"type": "user", "text": self.text, "turn": self.turn_id, "via": self.via}
        )

        measured = False

        while True:

            kind, value = await pieces.get()

            if kind == "end":

                break

            if kind == "token":

                self.answer += value

                await self.channel.send_json(
                    {"type": "token", "text": value, "turn": self.turn_id}
                )

            else:

                pcm, sample_rate = value

                await self.channel.send_audio(self.turn_id, sample_rate, pcm)

            first_output = kind == "audio" if self.speak else kind == "token"

            if first_output and not measured:

                measured = True

                await self._report()

        self._save()

        await self.channel.send_json({"type": "done", "turn": self.turn_id})

        if self.reply.timer_seconds:

            self.on_timer(self.reply.timer_seconds)

    async def _report(self):

        total = now_ms() - self.started_ms

        kind = "voice" if self.via == "voice" else "text"

        self.services.latency.record(kind, total)

        await self.channel.send_json(
            {
                "type": "metrics",
                "turn": self.turn_id,
                "kind": kind,
                "total_ms": round(total),
                "source": self.reply.source,
                **self.timings,
            }
        )

    def _save(self):

        if self.saved or not self.answer.strip():

            return

        self.saved = True

        self.services.store.add_message(
            self.session_id, "assistant", self.answer.strip(), self.via
        )
