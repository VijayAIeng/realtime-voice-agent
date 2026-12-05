# My-bot: Real Time Voice to Voice Assistant

My-bot is an assistant you can talk to, a little like Siri or Jarvis. You speak, it writes down your words, thinks of an answer, and speaks back. You can also type to it.

All the models run **inside My-bot on your own computer**. You do not need Ollama or a paid cloud service. The internet is needed to install the tools and download the models the first time.

## What you get

* **Voice chat** that notices when you stop speaking, and stops talking when you interrupt it.
* **Typed chat** with the same memory, and an option to read replies aloud.
* **Memory and history**, saved in a small database on your computer.
* **A cache**, so a repeated general question does not need fresh thinking.
* **Quick skills** for the time, date, timers and notes.
* **A Next.js screen** with three pages: Assistant, Models and Pipeline.
* **Automatic model download and loading**, with progress shown on the Models page.

## How many models are used, and why

My-bot uses **4 models at the same time**. Think of them as four team members.

| Number | Job | Model in use | Size | What it does and why it was chosen | Licence |
| --- | --- | --- | --- | --- | --- |
| 1 | Voice detection | Silero VAD | about 1 MB | It is the guard who says "someone is talking". It is tiny, so it can check every 32 ms. | MIT |
| 2 | Speech to text | Streaming Zipformer English | about 300 MB | It is the note taker. It writes while you speak, so little work is left when you stop. It was the quickest in testing. | Apache 2.0 |
| 3 | Language model | Qwen 3.5 2B, 4 bit (GGUF) | about 1.3 GB | It is the brain that writes the answer. It is small enough for a laptop. The 4 bit form is a squeezed copy that needs less memory. | Apache 2.0 |
| 4 | Text to speech | Piper LJSpeech | about 65 MB | It is the speaker. It makes a short sentence very quickly. | Voice data is public domain. The Piper and eSpeak tools have their own terms. |

There are also **3 optional models** you can switch on in the `.env` file.

| Instead of | Optional model | Why you might want it | Setting |
| --- | --- | --- | --- |
| Zipformer | Nemotron Speech Streaming 0.6B (NVIDIA Open Model License) | Newer, adds punctuation and often hears better, but was about 200 ms slower to finish. | `MYBOT_ASR_ENGINE=nemotron` |
| Qwen 2B | Qwen 3.5 0.8B (Apache 2.0) | For a slower computer. Quicker, but less clever. | `MYBOT_LLM_SIZE=0.8b` |
| Piper | Kokoro 82M (Apache 2.0) | A more natural voice, but much slower on a normal processor. | `MYBOT_TTS_VOICE=kokoro` |

Newer and bigger models exist. These were chosen because a voice assistant must answer quickly on an ordinary computer. Check each licence page yourself before using a model in a product.

The programs that **run** the models are `llama-cpp-python` for the brain, `sherpa-onnx` for hearing and speaking, and `onnxruntime` for voice detection.

## Versions used

These were checked on 5 December 2026.

| Tool | Version |
| --- | --- |
| Python | 3.12 recommended |
| Node.js | 22 or newer |
| Next.js | 16.5.0 |
| React | 19.3.1 |
| Tailwind CSS | 4.3.5 |
| TypeScript | 7.0.2 |
| FastAPI | 0.165.1 |
| Uvicorn | 0.55.0 |
| llama-cpp-python | 0.3.38 |
| onnxruntime | 1.32.0 |
| NumPy | 2.5.5 |
| sherpa-onnx | 1.13.8 |

`sherpa-onnx` is the one tool kept older on purpose. Version 2.0.3 was tried and the voice models used here did not work with it.

**Important:** the Next.js team has announced security fixes for 15 December 2026. After that date, update Next.js with `npm install next@latest` inside the `frontend` folder, then run `npm run build` again.

## How to run it

You need about 5 GB of free space, 8 GB of memory or more, a microphone, Python 3.12, and Node.js 22 or newer.

The language model runner may need to be built on your computer. If setup complains about a compiler, install the Xcode command line tools on a Mac (`xcode-select --install`), "Visual Studio Build Tools" with C++ on Windows, or `build-essential` and `cmake` on Linux.

### The easy way: one command

Open a terminal inside the `My-bot` folder.

```bash
python3.12 scripts/setup.py
```

On Windows, type `py -3.12 scripts/setup.py` instead. This makes a private Python space, installs everything, builds the screen, and downloads the four models. It can take a while. If it stops, run it again and downloads continue from where they stopped.

Then start My-bot.

```bash
.venv/bin/python run.py
```

On Windows, use `.venv\Scripts\python run.py`. Open `http://127.0.0.1:8000`, press **Start talking** and allow the microphone. Headphones help, because My-bot will not hear itself.

### The step by step way

This does the same thing, one step at a time, so you can learn what happens.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
cd frontend
npm install
npm run build
cd ..
python run.py
```

You do not have to download the models yourself. When `run.py` starts, it checks which models are missing, downloads them, and loads them. Watch the progress on the Models page or in the terminal.

### While you are changing the screen

Run the backend in one terminal with `python run.py`. In a second terminal, run these lines, then open `http://localhost:3000`. The page updates as soon as you save a file.

```bash
cd frontend
npm run dev
```

## Testing

A short version is here. The full lesson is in `docs/TESTING.md`.

```bash
source .venv/bin/activate
pytest
```

With the server running, measure the speed from a second terminal.

```bash
python scripts/benchmark.py
```

## About the 500 ms goal

The goal is that My-bot starts speaking less than half a second after you stop. **This has not been proven with the real language model.** Qwen could not be downloaded in the place where this was built.

What was measured on a small 2 core cloud machine, with real hearing and speaking models:

* With a demo brain that answers almost at once, the middle result of 5 spoken questions was about 420 ms. Several of those replies reused cached voice, which makes them look quicker.
* In an earlier test with a pretend brain that waited 150 ms, the middle results were about 515 to 603 ms.

A real Qwen model needs time to read the question and write the first words, and this may well push the total above 500 ms on a processor only computer. A graphics chip or an Apple Silicon Mac should help. Measure on your own computer and use only that number.

## Settings

| Setting in `.env` | Meaning |
| --- | --- |
| `MYBOT_LLM_SIZE` | `2b` or `0.8b`. |
| `MYBOT_LLM_THREADS` | Processor threads for the brain. `0` lets My-bot choose. |
| `MYBOT_GPU_LAYERS` | `-1` puts the brain on the graphics chip when the runner supports it. `0` uses only the processor. |
| `MYBOT_ASR_ENGINE` | `zipformer` or `nemotron`. |
| `MYBOT_TTS_VOICE` | `piper` or `kokoro`. |
| `MYBOT_ENDPOINT_MS` | Silence that means "I have finished". Lower is quicker but may cut you off. |
| `MYBOT_LLM_PROVIDER` | `local` for the real brain, or `echo` to test everything else without it. |

## Fixing problems

| Problem | What to do |
| --- | --- |
| The screen says "Loading models" for a long time | Open the Models page to see the download progress. |
| A model shows "Error" | Read the message on its card, check your internet and free space, then restart. |
| Installing `llama-cpp-python` fails | Install the compiler tools listed above, and use Python 3.12. |
| The page says the screen is not built | Run `npm run build` inside `frontend`. |
| The microphone does not start | Use `127.0.0.1` or `localhost` and allow the microphone. |
| It hears wrong words | Speak closer, or try `nemotron`. |
| It interrupts itself | Wear headphones, or raise `MYBOT_BARGE_IN_MS`. |
| Replies are slow | Try `MYBOT_LLM_SIZE=0.8b`. |

## Honest limits

* English only, and built for one person on one computer.
* There is no login. Do not put it on the public internet as it is.
* The default speech to text model can mishear words, especially with noise or some accents.
* Memory of facts only understands simple sentences such as "my name is".
* A small language model can be confidently wrong.

## More reading

* `docs/ARCHITECTURE.md` for the pipeline pictures and design choices.
* `docs/TESTING.md` to learn testing step by step.
* `docs/CODE_GUIDE.md` to learn how the modular code is written.
* `docs/RESUME_AND_INTERVIEW.md` to present the project.
