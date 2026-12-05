# My-bot

My-bot is a voice assistant that I run on my own computer. I speak into the microphone, it writes down my words, thinks of an answer and speaks back. I can also type to it.

All the models run locally. After the first download, my voice and chats stay on my machine.

![My-bot ready to listen](docs/images/01-ready.png)

## Contents

1. [Why I made it](#why-i-made-it)
2. [What it does](#what-it-does)
3. [Screens](#screens)
4. [How it works](#how-it-works)
5. [Models I used](#models-i-used)
6. [Tech stack](#tech-stack)
7. [How to run it](#how-to-run-it)
8. [How I test it](#how-i-test-it)
9. [Speed: what I got and how to reach 500 ms](#speed-what-i-got-and-how-to-reach-500-ms)
10. [Problems and fixes](#problems-and-fixes)
11. [What is still not good](#what-is-still-not-good)
12. [What I will do next](#what-i-will-do-next)

## Why I made it

I wanted to talk to an assistant the way I talk to a person. I speak, I stop, and it answers. If it talks too long, I cut in and it stops.

I also wanted to see every step myself: hearing, writing, thinking and speaking. So I did not call one paid voice service. Each step is a separate part that I can open, change and measure.

## What it does

* **Voice chat.** It notices when I start and stop speaking, so I do not press a button for every question.
* **Interrupt.** When I speak while it is talking, it stops and listens.
* **Typed chat.** The same assistant answers typed messages and can read them aloud.
* **Memory.** It saves my chats, and simple facts such as my name and city.
* **Cache.** When I ask the same general question again, it reuses the answer.
* **Quick jobs.** Time, date, timers and notes are answered without the language model.
* **Wake word.** When I switch it on, it answers only after "Hey bot" or "Jarvis".
* **Speed panel.** It shows how many milliseconds the last reply took.

## Screens

### Voice chat

I told it my name, and it appeared under Memory on the right. This screen also shows a problem I hit: small sounds were written as "Oh", "Ay" and "He", and the bot answered each one.

![Voice chat with the speed panel](docs/images/02-voice-chat.png)

### Memory

I asked "What's my name". A quick job answered from saved memory in 475 ms, without using the language model.

![The bot remembers my name](docs/images/03-memory.png)

### Typed chat

A typed question got its first word in 217 ms. The same screen shows wrong words from voice input, such as "Daniel duets me missen lining".

![Typed chat](docs/images/04-typed-chat.png)

### Models page

Each model has a card with its job, size, licence and a live test button.

![Models page with live tests](docs/images/05-models.png)

## How it works

### The full pipeline

```mermaid
flowchart LR
    subgraph Screen[Next.js screen]
        Mic[Microphone]
        Speaker[Speaker]
        Pages[Assistant, Models, Pipeline]
    end
    subgraph Backend[FastAPI backend]
        VAD[Silero VAD] --> ASR[Zipformer speech to text]
        ASR --> Router{Who can answer?}
        Router --> Skill[Quick job]
        Router --> Cache[Saved answer]
        Router --> LLM[Qwen 3.5 2B]
        Skill --> Cut[Sentence cutter]
        Cache --> Cut
        LLM --> Cut
        Cut --> TTS[Piper text to speech]
        DB[(SQLite memory)] --> LLM
    end
    Mic -- audio over WebSocket --> VAD
    TTS -- audio over WebSocket --> Speaker
    Router -- text --> Pages
```

### One voice turn

The slowest part of a voice assistant is waiting to be sure the person has finished. I use that waiting time to prepare the answer.

```mermaid
sequenceDiagram
    participant Me
    participant Bot as My-bot
    participant Brain as Qwen
    Me->>Bot: I speak
    Bot->>Bot: writes words while I talk
    Me-->>Bot: 96 ms of silence
    Bot->>Brain: starts a hidden answer
    Brain-->>Bot: first words
    Me-->>Bot: 400 ms of silence
    Bot->>Me: plays the answer
    Me->>Bot: I cut in
    Bot->>Me: stops and listens
```

If I start speaking again, or a late word changes my sentence, the hidden answer is thrown away. Nothing from it is saved or played.

### States of the bot

```mermaid
stateDiagram-v2
    [*] --> Ready
    Ready --> Listening: I start speaking
    Listening --> Thinking: I stop
    Thinking --> Speaking: first sound
    Speaking --> Ready: answer ends
    Speaking --> Listening: I cut in
```

### Startup

```mermaid
flowchart LR
    Run[python run.py] --> Check{Model on disk?}
    Check -- No --> Download[Download, continue if broken]
    Check -- Yes --> Load[Load into memory]
    Download --> Load
    Load --> Warm[Warm up] --> Open[Chat is ready]
```

### Technical details

| Part | How I did it |
| --- | --- |
| Audio from browser | An AudioWorklet changes the microphone sound to 16 kHz, 16 bit, one channel, and sends 512 samples (32 ms) at a time. |
| Transport | One WebSocket carries audio and messages in both directions. |
| Turn detection | Silero scores each piece. Speech starts after 96 ms of voice and ends after 400 ms of silence. |
| Early answer | Starts after 96 ms of silence and waits behind a gate until the turn is confirmed. |
| Interrupt | While the bot is busy, 250 ms of speech cancels the reply and stops the audio. |
| Streaming | Words from the model are cut at commas and full stops, and each piece is spoken at once. |
| Threads | Speech to text, language model and text to speech each have their own worker, so the server keeps listening. |
| Memory | SQLite holds chats and facts. The last messages and facts are given to the model with each question. |
| Cache | General questions are reused. Questions with words like "it", "my" or "today" are never cached. |
| Safety | The server runs on my machine only and rejects connections from other websites. |

### Folder layout

```text
My-bot/
  run.py              starts the backend
  mybot/
    audio/            sound conversion, voice detection, turn rules
    speech/           speech to text, text to speech, sentence cutter
    llm/              local language model
    models_hub/       model list, download and loading
    memory/           database, facts, context
    cache/            saved answers
    skills/           quick jobs
    pipeline/         joins everything into one conversation
    server/           web and WebSocket addresses
  frontend/           Next.js screen
  scripts/            setup, download, speed test
  tests/              automatic tests
```

## Models I used

Four models work together.

| Job | Model | Size | Why I use it |
| --- | --- | --- | --- |
| Voice detection | Silero VAD | about 1 MB | Small enough to check every 32 ms of audio. |
| Speech to text | Streaming Zipformer English | about 300 MB | Writes words while I am still speaking. |
| Language model | Qwen 3.5 2B, Q4_K_M | about 1.3 GB | Small enough for a laptop. |
| Text to speech | Piper LJSpeech | about 65 MB | Makes speech quickly. |

I can swap three of them in the `.env` file.

| Setting | Model | Trade |
| --- | --- | --- |
| `MYBOT_ASR_ENGINE=nemotron` | Nemotron Speech Streaming 0.6B | Newer and adds punctuation, but slower to finish. |
| `MYBOT_LLM_SIZE=0.8b` | Qwen 3.5 0.8B | Faster, but weaker answers. |
| `MYBOT_TTS_VOICE=kokoro` | Kokoro 82M | More natural voice, but much slower on a processor. |

Silero is MIT licensed. Zipformer, Qwen and Kokoro are Apache 2.0. Nemotron uses the NVIDIA Open Model License. The Piper voice data is public domain, and the Piper and eSpeak tools have their own terms.

## Tech stack

| Area | Tools |
| --- | --- |
| Screen | Next.js 16.5.0, React 19.3.1, TypeScript 7.0.2, Tailwind CSS 4.3.5 |
| Backend | Python 3.12, FastAPI 0.165.1, Uvicorn 0.55.0, WebSocket |
| Model runners | llama-cpp-python 0.3.38, sherpa-onnx 1.13.8, onnxruntime 1.32.0 |
| Storage | SQLite |
| Tests | pytest 9.2.0 |

## How to run it

I need Python 3.12, Node.js 22 or newer, a microphone, about 5 GB of free space and 8 GB of memory or more.

### One command setup

```bash
python3.12 scripts/setup.py
```

It makes a private Python space, installs the packages, builds the screen and downloads the models. If a download stops, running it again continues it.

### Start

```bash
.venv/bin/python run.py
```

Then I open `http://127.0.0.1:8000`, press **Start talking** and allow the microphone.

On Windows the commands are `py -3.12 scripts/setup.py` and `.venv\Scripts\python run.py`.

### While changing the screen

I keep the backend running, and start the screen in a second terminal. Then I open `http://localhost:3000`.

```bash
cd frontend
npm run dev
```

### If something goes wrong

| Problem | Fix |
| --- | --- |
| Setup fails on `llama-cpp-python` | On a Mac run `xcode-select --install`. On Linux install `build-essential` and `cmake`. On Windows install the C++ Build Tools. |
| Screen stays on "Loading models" | Open the Models page and read the progress or error. |
| Microphone does not start | Use `localhost` or `127.0.0.1` and allow the microphone. |
| The bot answers small noises | Wear headphones and see the speed and noise settings below. |

## How I test it

### Automatic tests

```bash
source .venv/bin/activate
pytest -v
```

The tests cover turn detection, interrupt, memory, cache, download, server safety and the real models. Tests that need a model are skipped until it is downloaded.

### Test by speaking

| I say | I expect |
| --- | --- |
| "What time is it?" | The time, answered by `skill`. |
| "My name is Vijay." then "What is my name?" | It answers Vijay. |
| "Why does the sky look blue?" | A short answer, answered by `llm`. |
| The same question again | Answered by `cache`. |

### Speed test

With the server running, in a second terminal:

```bash
source .venv/bin/activate
python scripts/benchmark.py
```

Full testing notes are in [docs/TESTING.md](docs/TESTING.md).

## Speed: what I got and how to reach 500 ms

### What I measured on my Mac

These are single readings from my screens, not an average.

| Case | Time | Under 500 ms? |
| --- | --- | --- |
| Voice, quick job | 475 ms | Yes |
| Voice, language model | 769 ms | No |
| Typed, first word from the model | 217 ms | Yes |

| Model live test | Time |
| --- | --- |
| Voice detection | 5 ms |
| Speech to text | 99 ms |
| Language model, first word | 87 ms |
| Text to speech | 99 ms |

Voice time is counted inside the server, from the end of my speech to the first sound sent. The browser and speaker add a little more.

### Why one voice reply took 769 ms

```mermaid
flowchart LR
    A[I stop speaking] -- 520 ms --> B[Turn confirmed]
    B -- 219 ms --> C[First word from model]
    C -- the rest --> D[First sound at 769 ms]
```

The panel for that reply had no "Speech to text" line. In this code, that happens when the early answer was not used. So the model started only after the turn was confirmed, and the two waits added up.

### What to change

I add these lines to `.env` (or edit them), then restart the server.

```text
MYBOT_ENDPOINT_MS=320
MYBOT_VAD_THRESHOLD=0.65
MYBOT_BARGE_IN_MS=400
```

| Change | What it should do | The cost |
| --- | --- | --- |
| `MYBOT_ENDPOINT_MS=320` | Waits 80 ms less before answering. | It may cut me off if I pause. |
| `MYBOT_VAD_THRESHOLD=0.65` | Ignores more quiet noise. | A soft voice may be missed. |
| `MYBOT_BARGE_IN_MS=400` | A short noise no longer stops the bot. | Interrupting takes a little longer. |
| Headphones | The bot does not hear itself. | None. |
| `MYBOT_LLM_SIZE=0.8b` | The model may start sooner. | Weaker answers. |

I have not measured these settings yet. I change one at a time and run the speed test after each.

## Problems and fixes

### Fixed

| Problem | Cause | Fix |
| --- | --- | --- |
| The first word of a sentence was lost | The recogniser needs a little sound before speech. | Add 0.3 seconds of silence at the start of each stream. |
| The last word was sometimes missing from the early answer | The word arrived after the early guess. | Compare the final text with the guess, and restart if they differ. |
| Voices did not load with sherpa-onnx 2.0.3 | The new version did not work with these voice files. | Stay on 1.13.8. |
| The voice live test showed 0 ms | It was reading from the cache. | The test now makes new audio every time. |
| The speed test crashed on long audio | The message was over the size limit of the test client. | Remove that limit in the test client. |
| A separate model program was needed | The first version used Ollama. | Load the model inside the app with llama-cpp-python. |

### Found while using it, still open

| Problem | What I saw | Next step |
| --- | --- | --- |
| Noise becomes words | "Oh", "Ay", "He", "Well" got full replies. | Try the settings above, then skip very short fragments. |
| Wrong words | "Daniel duets me missen lining". | Compare Zipformer and Nemotron with my own recordings. |
| Too careful answers | It said it cannot explain machine learning. | Change the instruction that tells the model how to behave. |
| Odd wording | It said "help Vijay" while talking to me. | Tell the model to say "you". |

## What is still not good

* English only.
* Built for one user on one computer, with no login.
* Voice replies from the language model are not yet under 500 ms in my reading.
* Memory understands only simple sentences such as "my name is".
* A 2B model can be wrong, so important answers need checking.

## What I will do next

1. Record 20 of my own sentences and measure how many words each recogniser gets wrong.
2. Ignore noise fragments before they reach the model.
3. Improve the model instruction and compare answers before and after.
4. Measure the median of many voice replies, not single readings.
5. Add a smarter way to know when I have finished speaking.

## More notes

* [Architecture](docs/ARCHITECTURE.md)
* [Testing](docs/TESTING.md)
* [How the code is arranged](docs/CODE_GUIDE.md)

I used an AI coding assistant while building this project.
