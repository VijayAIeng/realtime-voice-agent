import numpy as np


INPUT_SAMPLE_RATE = 16000
FRAME_SAMPLES = 512
FRAME_MS = FRAME_SAMPLES * 1000 / INPUT_SAMPLE_RATE


def pcm16_to_float(data):

    usable = len(data) - len(data) % 2

    return np.frombuffer(data[:usable], dtype="<i2").astype(np.float32) / 32768.0


def float_to_pcm16(samples):

    clipped = np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0)

    return (clipped * 32767.0).astype("<i2").tobytes()


class FrameSplitter:

    def __init__(self, frame_samples=FRAME_SAMPLES):

        self.frame_samples = frame_samples

        self.pending = np.zeros(0, dtype=np.float32)

    def push(self, samples):

        self.pending = np.concatenate([self.pending, samples])

        while len(self.pending) >= self.frame_samples:

            frame = self.pending[: self.frame_samples]

            self.pending = self.pending[self.frame_samples :]

            yield frame
