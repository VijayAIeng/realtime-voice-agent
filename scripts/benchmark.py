import argparse
import asyncio
import json
import statistics
import sys
import time
import uuid
import wave
from pathlib import Path

import numpy as np
import websockets

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mybot.audio.pcm import FRAME_SAMPLES, float_to_pcm16
from mybot.config import load_settings
from mybot.speech.selftest import resample_for_listening
from mybot.speech.tts import SpeechSynthesizer


QUESTIONS = (
    "Can you tell me a fun fact about the ocean?",
    "How do I stay focused while studying?",
    "What is machine learning in simple words?",
    "Please suggest a healthy breakfast idea.",
    "Why does the sky look blue during the day?",
)


def to_microphone_pcm(pcm, sample_rate):

    resampled = resample_for_listening(pcm, sample_rate)

    silence = np.zeros(16000, dtype=np.float32)

    return float_to_pcm16(np.concatenate([resampled, silence]))


def read_wav(path):

    with wave.open(str(path)) as handle:

        return to_microphone_pcm(handle.readframes(handle.getnframes()), handle.getframerate())


async def stream_audio(socket, audio):

    step = FRAME_SAMPLES * 2

    started = time.perf_counter()

    for index in range(0, len(audio), step):

        await socket.send(audio[index : index + step])

        due = started + (index + step) / 32000

        await asyncio.sleep(max(0, due - time.perf_counter()))


async def ask(url, audio=None, text=None):

    async with websockets.connect(f"{url}?session={uuid.uuid4().hex}", max_size=None) as socket:

        await socket.recv()

        if audio is not None:

            sender = asyncio.create_task(stream_audio(socket, audio))

        else:

            sender = None

            await socket.send(json.dumps({"type": "text", "text": text, "speak": False}))

        heard = ""

        metrics = {}

        answer = ""

        async with asyncio.timeout(60):

            while True:

                message = await socket.recv()

                if isinstance(message, bytes):

                    continue

                data = json.loads(message)

                if data["type"] == "user":

                    heard = data["text"]

                elif data["type"] == "token":

                    answer += data["text"]

                elif data["type"] == "metrics":

                    metrics = data

                elif data["type"] == "done":

                    break

        if sender:

            await sender

        return heard, answer.strip(), metrics


async def run(options):

    settings = load_settings()

    url = options.url

    if options.wav:

        clips = [(path, read_wav(path)) for path in options.wav]

    else:

        voice = SpeechSynthesizer(settings.models_dir, settings.tts_voice)

        clips = [(text, to_microphone_pcm(*voice.synthesize(text))) for text in QUESTIONS]

    totals = {"voice": [], "text": []}

    for label, audio in clips:

        heard, answer, metrics = await ask(url, audio=audio)

        totals["voice"].append(metrics["total_ms"])

        print(f"\nAsked : {label}\nHeard : {heard}\nReply : {answer[:100]}")

        print("Voice :", {k: v for k, v in metrics.items() if k.endswith("_ms") or k == "source"})

    for question in QUESTIONS:

        _, _, metrics = await ask(url, text=question)

        totals["text"].append(metrics["total_ms"])

    print()

    for kind, values in totals.items():

        ordered = sorted(values)

        print(
            f"{kind:5}  runs {len(values)}  median {statistics.median(ordered):.0f} ms  "
            f"worst {ordered[-1]} ms"
        )


def main():

    parser = argparse.ArgumentParser(description="Measure My-bot latency against a running server")

    parser.add_argument("--url", default="ws://127.0.0.1:8000/ws")

    parser.add_argument("--wav", nargs="*", type=Path, help="Mono 16 bit WAV files of your voice")

    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":

    main()
