import numpy as np

from mybot.audio.pcm import INPUT_SAMPLE_RATE, FrameSplitter, pcm16_to_float
from mybot.pipeline.metrics import now_ms


def resample_for_listening(pcm, sample_rate):

    samples = pcm16_to_float(pcm)

    length = int(len(samples) * INPUT_SAMPLE_RATE / sample_rate)

    positions = np.linspace(0, len(samples) - 1, length)

    return np.interp(positions, np.arange(len(samples)), samples).astype(np.float32)


def check_hearing(recognizer, audio):

    started = now_ms()

    stream = recognizer.new_stream()

    recognizer.accept(stream, audio)

    text = recognizer.flush(stream)

    return {"output": f"Heard: {text}", "elapsed_ms": now_ms() - started}


def check_voice_detection(vad_model, audio):

    started = now_ms()

    stream = vad_model.new_stream()

    scores = [stream.probability(frame) for frame in FrameSplitter().push(audio)]

    spoken = sum(score > 0.5 for score in scores)

    return {
        "output": f"Speech found in {spoken} of {len(scores)} pieces",
        "elapsed_ms": now_ms() - started,
    }
