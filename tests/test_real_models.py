import pytest

from mybot.audio.pcm import FrameSplitter, pcm16_to_float
from mybot.config import load_settings
from mybot.llm.local import LocalModel
from mybot.models_hub.catalog import selected
from mybot.models_hub.manager import default_loaders
from scripts.benchmark import to_microphone_pcm


settings = load_settings()

chosen = selected(settings)


def path_of(role):

    return settings.models_dir / chosen[role].target


def need(*roles):

    return pytest.mark.skipif(
        not all(path_of(role).exists() for role in roles),
        reason="Run python scripts/download_models.py first",
    )


@need("vad", "asr", "tts")
def test_voice_goes_out_and_comes_back_as_text():

    loaders = default_loaders()

    models = {role: loaders[role](path_of(role), settings) for role in ("vad", "asr", "tts")}

    pcm, rate = models["tts"].synthesize("The weather is very nice today.")

    audio = pcm16_to_float(to_microphone_pcm(pcm, rate))

    vad = models["vad"].new_stream()

    probabilities = [vad.probability(frame) for frame in FrameSplitter().push(audio)]

    assert max(probabilities) > 0.5

    assert probabilities[-1] < 0.35

    stream = models["asr"].new_stream()

    models["asr"].accept(stream, audio)

    assert "weather" in models["asr"].flush(stream).lower()


@need("llm")
async def test_the_real_language_model_answers():

    model = LocalModel(path_of("llm"), settings)

    question = [{"role": "user", "content": "What is the capital of France? One word."}]

    answer = "".join([token async for token in model.stream(question)])

    await model.close()

    assert "paris" in answer.lower()
