from dataclasses import dataclass


SPEECH_RELEASES = "https://github.com/k2-fsa/sherpa-onnx/releases/download"

HUGGING_FACE = "https://huggingface.co"


@dataclass(frozen=True)
class ModelSpec:

    key: str

    role: str

    name: str

    target: str

    url: str

    size_mb: int

    licence: str

    job: str

    why: str

    @property
    def is_archive(self):

        return self.url.endswith(".tar.bz2")


def speech_archive(group, folder):

    return f"{SPEECH_RELEASES}/{group}/{folder}.tar.bz2"


def qwen_file(size):

    return f"{HUGGING_FACE}/unsloth/Qwen3.5-{size}-GGUF/resolve/main/Qwen3.5-{size}-Q4_K_M.gguf"


CATALOG = (
    ModelSpec(
        "silero", "vad", "Silero VAD", "silero_vad.onnx",
        f"{SPEECH_RELEASES}/asr-models/silero_vad.onnx", 1, "MIT",
        "Notices when you start and stop speaking.",
        "Tiny and fast enough to check every 32 ms of audio.",
    ),
    ModelSpec(
        "zipformer", "asr", "Streaming Zipformer English",
        "sherpa-onnx-streaming-zipformer-en-2023-06-26",
        speech_archive("asr-models", "sherpa-onnx-streaming-zipformer-en-2023-06-26"),
        300, "Apache 2.0",
        "Turns speech into text while you are still talking.",
        "Finished fastest on a normal processor in testing. Older, so it makes more mistakes.",
    ),
    ModelSpec(
        "nemotron", "asr", "Nemotron Speech Streaming 0.6B",
        "sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14",
        speech_archive("asr-models", "sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14"),
        460, "NVIDIA Open Model License",
        "Optional newer speech to text with punctuation.",
        "Newer and often more accurate, but about 200 ms slower to finish in testing.",
    ),
    ModelSpec(
        "2b", "llm", "Qwen 3.5 2B (Q4_K_M)", "Qwen3.5-2B-Q4_K_M.gguf",
        qwen_file("2B"), 1280, "Apache 2.0",
        "Understands the question and writes the answer.",
        "Small enough for a laptop, with better answers than the 0.8B size.",
    ),
    ModelSpec(
        "0.8b", "llm", "Qwen 3.5 0.8B (Q4_K_M)", "Qwen3.5-0.8B-Q4_K_M.gguf",
        qwen_file("0.8B"), 533, "Apache 2.0",
        "Optional smaller brain for slower computers.",
        "Answers sooner, but makes more mistakes than the 2B size.",
    ),
    ModelSpec(
        "piper", "tts", "Piper LJSpeech", "vits-piper-en_US-ljspeech-medium",
        speech_archive("tts-models", "vits-piper-en_US-ljspeech-medium"),
        65, "Public domain voice data, Piper and eSpeak tools have their own terms",
        "Turns the answer into a voice.",
        "Made a short sentence in about 85 ms on a 2 core test machine.",
    ),
    ModelSpec(
        "kokoro", "tts", "Kokoro 82M English", "kokoro-en-v0_19",
        speech_archive("tts-models", "kokoro-en-v0_19"), 310, "Apache 2.0",
        "Optional more natural voice.",
        "Sounds nicer, but took about 1 second for a short sentence on the test machine.",
    ),
)

ROLES = ("vad", "asr", "llm", "tts")


def find(key):

    return next(spec for spec in CATALOG if spec.key == key)


def selected(settings):

    choice = {
        "vad": "silero",
        "asr": settings.asr_engine,
        "llm": settings.llm_size,
        "tts": settings.tts_voice,
    }

    chosen = {}

    for role, key in choice.items():

        match = [spec for spec in CATALOG if spec.role == role and spec.key == key]

        if not match:

            raise ValueError(f"Unknown {role} model: {key}")

        chosen[role] = match[0]

    return chosen
