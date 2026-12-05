import numpy as np

from mybot.audio.pcm import INPUT_SAMPLE_RATE


LEAD_IN_SECONDS = 0.3


ENGINES = {
    "zipformer": {
        "folder": "sherpa-onnx-streaming-zipformer-en-2023-06-26",
        "encoder": "encoder-epoch-99-avg-1-chunk-16-left-128.int8.onnx",
        "decoder": "decoder-epoch-99-avg-1-chunk-16-left-128.onnx",
        "joiner": "joiner-epoch-99-avg-1-chunk-16-left-128.int8.onnx",
        "flush_seconds": 0.6,
    },
    "nemotron": {
        "folder": "sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14",
        "encoder": "encoder.int8.onnx",
        "decoder": "decoder.int8.onnx",
        "joiner": "joiner.int8.onnx",
        "flush_seconds": 1.2,
    },
}


def tidy_transcript(text):

    text = " ".join(text.split())

    if text.isupper():

        text = text.lower()

    return text[:1].upper() + text[1:]


class StreamingRecognizer:

    def __init__(self, models_dir, engine="zipformer", threads=2):

        import sherpa_onnx

        spec = ENGINES[engine]

        folder = models_dir / spec["folder"]

        if not folder.exists():

            raise FileNotFoundError(
                f"Speech model missing: {folder}. Run: python scripts/download_models.py"
            )

        self.flush_seconds = spec["flush_seconds"]

        self.recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=str(folder / "tokens.txt"),
            encoder=str(folder / spec["encoder"]),
            decoder=str(folder / spec["decoder"]),
            joiner=str(folder / spec["joiner"]),
            num_threads=threads,
        )

    def new_stream(self):

        stream = self.recognizer.create_stream()

        lead_in = np.zeros(int(INPUT_SAMPLE_RATE * LEAD_IN_SECONDS), dtype=np.float32)

        stream.accept_waveform(INPUT_SAMPLE_RATE, lead_in)

        return stream

    def accept(self, stream, samples):

        stream.accept_waveform(INPUT_SAMPLE_RATE, samples)

        while self.recognizer.is_ready(stream):

            self.recognizer.decode_stream(stream)

        return tidy_transcript(self.recognizer.get_result(stream))

    def flush(self, stream):

        silence = np.zeros(int(INPUT_SAMPLE_RATE * self.flush_seconds), dtype=np.float32)

        return self.accept(stream, silence)
