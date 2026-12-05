from mybot.audio.pcm import float_to_pcm16


PIPER_FOLDER = "vits-piper-en_US-ljspeech-medium"
KOKORO_FOLDER = "kokoro-en-v0_19"


class SpeechSynthesizer:

    def __init__(self, models_dir, voice="piper", speed=1.0, threads=2):

        import sherpa_onnx

        self.voice = voice

        self.speed = speed

        folder = models_dir / (KOKORO_FOLDER if voice == "kokoro" else PIPER_FOLDER)

        if not folder.exists():

            raise FileNotFoundError(
                f"Voice model missing: {folder}. Run: python scripts/download_models.py"
            )

        if voice == "kokoro":

            model = sherpa_onnx.OfflineTtsModelConfig(
                kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
                    model=str(folder / "model.onnx"),
                    voices=str(folder / "voices.bin"),
                    tokens=str(folder / "tokens.txt"),
                    data_dir=str(folder / "espeak-ng-data"),
                ),
                num_threads=threads,
            )

        else:

            model = sherpa_onnx.OfflineTtsModelConfig(
                vits=sherpa_onnx.OfflineTtsVitsModelConfig(
                    model=str(folder / "en_US-ljspeech-medium.onnx"),
                    tokens=str(folder / "tokens.txt"),
                    data_dir=str(folder / "espeak-ng-data"),
                ),
                num_threads=threads,
            )

        self.engine = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=model))

    def synthesize(self, text):

        audio = self.engine.generate(text, sid=0, speed=self.speed)

        return float_to_pcm16(audio.samples), audio.sample_rate
