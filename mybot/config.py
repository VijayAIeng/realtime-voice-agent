import os
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:

    host: str = "127.0.0.1"
    port: int = 8000

    llm_provider: str = "local"
    llm_size: str = "2b"
    llm_threads: int = 0
    gpu_layers: int = -1
    llm_max_tokens: int = 220
    llm_temperature: float = 0.6
    llm_context_size: int = 4096

    asr_engine: str = "zipformer"
    tts_voice: str = "piper"
    tts_speed: float = 1.0
    speech_threads: int = 2

    vad_threshold: float = 0.5
    start_ms: int = 96
    speculate_ms: int = 96
    endpoint_ms: int = 400
    barge_in_ms: int = 250
    preroll_ms: int = 640
    max_utterance_ms: int = 20000

    history_turns: int = 8
    history_char_budget: int = 6000

    wake_words: tuple = ("hey bot", "my bot", "okay bot", "jarvis")

    models_dir: Path = ROOT / "models"
    data_dir: Path = ROOT / "data"
    web_dir: Path = ROOT / "frontend" / "out"

    dev_origins: tuple = ("http://localhost:3000", "http://127.0.0.1:3000")


def read_env_file(path):

    values = {}

    if not path.exists():

        return values

    for line in path.read_text(encoding="utf-8").splitlines():

        if "=" in line:

            key, value = line.split("=", 1)

            values[key.strip()] = value.strip()

    return values


def load_settings(env_file=ROOT / ".env", environ=None):

    source = read_env_file(env_file)

    source.update(os.environ if environ is None else environ)

    defaults = Settings()

    overrides = {}

    for name in Settings.__dataclass_fields__:

        raw = source.get(f"MYBOT_{name.upper()}")

        if raw is None or raw == "":

            continue

        current = getattr(defaults, name)

        if isinstance(current, tuple):

            overrides[name] = tuple(
                item.strip().lower() for item in raw.split(",") if item.strip()
            )

        elif isinstance(current, Path):

            overrides[name] = Path(raw)

        else:

            overrides[name] = type(current)(raw)

    return Settings(**overrides)
