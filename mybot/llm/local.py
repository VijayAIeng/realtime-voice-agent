import asyncio
import os
import threading
from concurrent.futures import ThreadPoolExecutor

from jinja2.sandbox import ImmutableSandboxedEnvironment

from mybot.llm.base import LanguageModel, LanguageModelError


SPECIAL_MARKERS = ("<|", "|>")

STOP_STRINGS = ["<|im_end|>", "<|endoftext|>"]


def make_safe(text):

    for marker in SPECIAL_MARKERS:

        text = text.replace(marker, " ")

    return text


def chatml_prompt(messages):

    parts = [f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages]

    return "".join(parts) + "<|im_start|>assistant\n<think>\n\n</think>\n\n"


def render_prompt(template, messages):

    safe = [{"role": m["role"], "content": make_safe(m["content"])} for m in messages]

    if not template:

        return chatml_prompt(safe)

    def raise_exception(message):

        raise ValueError(message)

    environment = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)

    return environment.from_string(template).render(
        messages=safe,
        add_generation_prompt=True,
        enable_thinking=False,
        raise_exception=raise_exception,
    )


def load_llama(path, settings):

    from llama_cpp import Llama

    threads = settings.llm_threads or max(2, (os.cpu_count() or 4) // 2)

    return Llama(
        model_path=str(path),
        n_ctx=settings.llm_context_size,
        n_threads=threads,
        n_gpu_layers=settings.gpu_layers,
        verbose=False,
    )


class LocalModel(LanguageModel):

    def __init__(self, path, settings, engine=None):

        self.name = path.stem

        self.settings = settings

        self.engine = engine or load_llama(path, settings)

        self.template = (self.engine.metadata or {}).get("tokenizer.chat_template")

        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="llm")

        self.active = set()

    def _generate(self, prompt, stop, emit):

        try:

            if stop.is_set():

                return

            tokens = self.engine.tokenize(prompt.encode(), add_bos=False, special=True)

            room = self.settings.llm_context_size - len(tokens)

            if room < 16:

                raise LanguageModelError("The conversation is too long for the model")

            chunks = self.engine.create_completion(
                tokens,
                max_tokens=min(self.settings.llm_max_tokens, room),
                temperature=self.settings.llm_temperature,
                top_p=0.9,
                repeat_penalty=1.1,
                stop=STOP_STRINGS,
                stream=True,
            )

            for chunk in chunks:

                if stop.is_set():

                    break

                text = chunk["choices"][0]["text"]

                if text:

                    emit(text)

        except Exception as error:

            emit(LanguageModelError(f"The local model failed: {error}"))

        finally:

            emit(None)

    async def stream(self, messages):

        loop = asyncio.get_running_loop()

        queue = asyncio.Queue()

        stop = threading.Event()

        def emit(item):

            if not loop.is_closed():

                loop.call_soon_threadsafe(queue.put_nowait, item)

        prompt = render_prompt(self.template, messages)

        self.active.add(stop)

        self.pool.submit(self._generate, prompt, stop, emit)

        try:

            while (item := await queue.get()) is not None:

                if isinstance(item, Exception):

                    raise item

                yield item

        finally:

            stop.set()

            self.active.discard(stop)

    async def warm_up(self):

        stream = self.stream([{"role": "user", "content": "Hi"}])

        try:

            async for _ in stream:

                break

            return True

        except LanguageModelError:

            return False

        finally:

            await stream.aclose()

    async def close(self):

        for stop in list(self.active):

            stop.set()

        self.pool.shutdown(wait=True, cancel_futures=True)
