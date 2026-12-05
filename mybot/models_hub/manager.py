import logging
import threading
import time

from mybot.models_hub.catalog import CATALOG, ROLES, selected
from mybot.models_hub.downloader import DownloadStopped, ensure_model


log = logging.getLogger("mybot")


def default_loaders():

    def vad(path, settings):

        from mybot.audio.vad import SileroModel

        return SileroModel(path)

    def asr(path, settings):

        from mybot.speech.asr import StreamingRecognizer

        return StreamingRecognizer(path.parent, settings.asr_engine, settings.speech_threads)

    def llm(path, settings):

        from mybot.llm.local import LocalModel

        return LocalModel(path, settings)

    def tts(path, settings):

        from mybot.speech.tts import SpeechSynthesizer

        return SpeechSynthesizer(
            path.parent, settings.tts_voice, settings.tts_speed, settings.speech_threads
        )

    return {"vad": vad, "asr": asr, "llm": llm, "tts": tts}


class ModelManager:

    def __init__(self, settings, loaders=None, fetch=ensure_model):

        self.settings = settings

        self.loaders = loaders or default_loaders()

        self.fetch = fetch

        self.chosen = selected(settings)

        if settings.llm_provider == "echo":

            del self.chosen["llm"]

        self.status = {
            role: {"state": "waiting", "percent": 0, "load_ms": None, "error": None}
            for role in self.chosen
        }

        self.loaded = {}

        self.stopping = threading.Event()

    def prepare(self):

        for role in ROLES:

            if role not in self.chosen or self.stopping.is_set():

                continue

            self._prepare_one(role)

        return self.ready

    def _prepare_one(self, role):

        spec = self.chosen[role]

        status = self.status[role]

        def progress(done, total):

            percent = int(done * 100 / total) if total else 0

            if percent >= status["percent"] + 10:

                log.info("Downloading %s: %s%%", spec.name, percent)

            status["percent"] = percent

        try:

            status.update(state="downloading", error=None)

            log.info("Checking %s", spec.name)

            path = self.fetch(spec, self.settings.models_dir, progress, self.stopping.is_set)

            status.update(state="loading", percent=100)

            started = time.perf_counter()

            self.loaded[role] = self.loaders[role](path, self.settings)

            status.update(state="ready", load_ms=round((time.perf_counter() - started) * 1000))

            log.info("%s is ready", spec.name)

        except DownloadStopped:

            status.update(state="waiting")

        except Exception as error:

            log.exception("Could not prepare %s", spec.name)

            status.update(state="error", error=str(error)[:300])

    def stop(self):

        self.stopping.set()

    @property
    def ready(self):

        return all(item["state"] == "ready" for item in self.status.values())

    def describe(self):

        rows = []

        for spec in CATALOG:

            active = spec.role in self.chosen and self.chosen[spec.role].key == spec.key

            status = self.status[spec.role] if active else {}

            rows.append(
                {
                    "key": spec.key,
                    "role": spec.role,
                    "name": spec.name,
                    "job": spec.job,
                    "why": spec.why,
                    "licence": spec.licence,
                    "size_mb": spec.size_mb,
                    "source": spec.url,
                    "active": active,
                    "downloaded": (self.settings.models_dir / spec.target).exists(),
                    **status,
                }
            )

        return rows
