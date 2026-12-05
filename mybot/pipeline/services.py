import asyncio
from concurrent.futures import ThreadPoolExecutor

from mybot.cache.lru import LRUCache
from mybot.memory.context import ContextBuilder
from mybot.memory.store import MemoryStore
from mybot.pipeline.metrics import LatencyBoard
from mybot.pipeline.responder import Responder
from mybot.skills.router import SkillRouter
from mybot.speech.selftest import check_hearing, check_voice_detection, resample_for_listening


class SpeechService:

    def __init__(self, vad_model, recognizer, synthesizer):

        self.vad_model = vad_model

        self.recognizer = recognizer

        self.synthesizer = synthesizer

        self.asr_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="asr")

        self.tts_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tts")

        self.audio_cache = LRUCache(capacity=200, ttl_seconds=86400)

    async def run_asr(self, function, *args):

        loop = asyncio.get_running_loop()

        return await loop.run_in_executor(self.asr_pool, function, *args)

    async def speak(self, text):

        cached = self.audio_cache.get(text)

        if cached:

            return cached

        loop = asyncio.get_running_loop()

        result = await loop.run_in_executor(self.tts_pool, self.synthesizer.synthesize, text)

        if len(text) <= 160:

            self.audio_cache.put(text, result)

        return result

    async def synthesize_fresh(self, text):

        loop = asyncio.get_running_loop()

        return await loop.run_in_executor(self.tts_pool, self.synthesizer.synthesize, text)

    async def self_test(self, role, sentence):

        pcm, rate = await self.speak(sentence)

        audio = resample_for_listening(pcm, rate)

        if role == "asr":

            return await self.run_asr(check_hearing, self.recognizer, audio)

        return await self.run_asr(check_voice_detection, self.vad_model, audio)

    def close(self):

        self.asr_pool.shutdown(wait=False, cancel_futures=True)

        self.tts_pool.shutdown(wait=False, cancel_futures=True)


class Services:

    def __init__(self, settings, speech=None, model=None, store=None):

        self.settings = settings

        self.store = store or MemoryStore(settings.data_dir / "mybot.db")

        self.response_cache = LRUCache(capacity=256, ttl_seconds=3600)

        self.latency = LatencyBoard()

        self.speech = None

        self.model = None

        self.responder = None

        if speech and model:

            self.attach(speech, model)

    def attach(self, speech, model):

        self.speech = speech

        self.model = model

        self.responder = Responder(
            self.store,
            ContextBuilder(
                self.store, self.settings.history_turns, self.settings.history_char_budget
            ),
            SkillRouter(self.store),
            model,
            self.response_cache,
        )

    @property
    def ready(self):

        return self.responder is not None
