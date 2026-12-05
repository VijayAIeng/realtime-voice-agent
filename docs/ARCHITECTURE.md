# Architecture

## The big picture

Think of My-bot as a team in a restaurant. One person listens to your order, one writes it down, one cooks, and one serves. They do not wait for each other to finish everything. The server brings the first plate while the cook is still making the second.

```mermaid
flowchart LR
    subgraph Next[Next.js screen]
        Mic[Microphone] --> Worklet[Resample to 16 kHz]
        Player[Audio player]
        Screen[Assistant, Models, Pipeline pages]
    end
    subgraph Server
        VAD[Silero VAD] --> End[Endpointer]
        End --> ASR[Streaming speech to text]
        ASR --> Route{Responder}
        Route --> Skills
        Route --> Cache[Response cache]
        Route --> Context[Context builder] --> LLM[Qwen in llama.cpp]
        Skills --> Chunk[Sentence chunker]
        Cache --> Chunk
        LLM --> Chunk --> TTS[Text to speech]
        Context <--> DB[(SQLite memory)]
    end
    Worklet -- WebSocket audio --> VAD
    TTS -- WebSocket audio --> Player
    Route -- words --> Screen
```

## Startup: automatic download and loading

```mermaid
flowchart LR
    Run[python run.py] --> Check{Model on disk?}
    Check -- no --> Get[Download, continue if broken]
    Check -- yes --> Load[Load into memory]
    Get --> Load --> Warm[Warm up] --> Ready[Chat opens]
```

The web page works while this happens, so you can watch the progress. Chat opens only when every model is ready.

## Frontend and backend

Next.js builds the screen into plain files. FastAPI serves those files and also answers the API and WebSocket, so one command runs the whole app. In developer mode, Next.js runs on port 3000 and talks to FastAPI on port 8000.

| Address | What it gives |
| --- | --- |
| `GET /api/health` | Whether the models are ready. |
| `GET /api/models` | Each model, its purpose, progress and load time. |
| `POST /api/models/{role}/test` | A live test of one model. |
| `GET /api/stats` | Speed and cache numbers. |
| `GET, DELETE /api/sessions` | Chat history. |
| `GET, DELETE /api/facts` | Remembered facts. |
| `WS /ws` | Live audio and messages. |

## Why llama.cpp inside the app

It loads a squeezed model file (GGUF) directly in Python, so no separate model program is needed. Generation runs in its own worker thread, and a stop signal is checked between words, so interruption works.

## One turn, step by step

1. The browser records your voice and sends a small piece every 32 ms.
2. Silero VAD gives each piece a score for "how likely is this speech".
3. When there is enough speech, the endpointer says **start**. It also keeps the last 640 ms, so the beginning of your first word is not lost.
4. The recogniser turns audio into text while you are still talking.
5. After a short silence (96 ms), My-bot makes a **guess** that you are finished. It starts preparing the answer, but keeps it hidden.
6. If you speak again, the hidden answer is thrown away. Nothing was saved or played.
7. If silence reaches 400 ms, the guess is confirmed. The hidden answer is released at once.
8. The language model sends words one by one. The chunker cuts them into short sentences, and each sentence is spoken as soon as it is ready.

```mermaid
sequenceDiagram
    participant You
    participant Bot
    participant Model
    You->>Bot: speech
    Bot->>Bot: write words while you talk
    You-->>Bot: 96 ms of silence
    Bot->>Model: start a hidden answer
    Model-->>Bot: first words
    Bot->>Bot: make first audio, hold it
    You-->>Bot: 400 ms of silence
    Bot->>You: play held audio
    You->>Bot: talk over the bot
    Bot->>You: stop audio and listen
```

## The states

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Listening: speech starts
    Listening --> Thinking: enough silence
    Thinking --> Speaking: first audio
    Speaking --> Idle: audio ends
    Speaking --> Listening: you interrupt
    Thinking --> Listening: you interrupt
```

## Design choices and why

**WebSocket, not normal web requests.** A normal request is like sending a letter and waiting for a reply. A WebSocket is like a phone line that stays open, so audio can travel both ways all the time. WebRTC would be better over the internet, and is a good next improvement.

**Voice detection on the server.** The browser stays simple, and every rule about turns lives in one place where it can be tested.

**Speculative answers.** Waiting for silence is the slowest part of a voice assistant. Using that waiting time to prepare the answer hides much of the delay. The price is that some work is wasted when you pause and continue.

**Streaming everywhere.** If each step waited for the step before it to finish completely, the delays would add up. Streaming lets the steps overlap.

**Separate worker threads for speech.** Speech models do heavy maths. If they ran on the main loop, the server could not listen while it was busy. Each has its own single worker, which also keeps the audio in the right order.

**SQLite for memory.** It is one file, needs no setup, and is enough for one person.

**Careful caching.** "What is a black hole" can be reused. "Tell me more about it" cannot, because "it" changes with the conversation. The cache refuses questions with words like that.

**Safety check on the WebSocket.** The server rejects connections that come from another website, so a random web page cannot quietly talk to your local assistant.

## How memory and context work

Before the language model answers, the context builder packs a small bag for it:

1. A rule card that says "you are a voice assistant, answer in short sentences".
2. Facts you told it, such as your name.
3. The last few messages of this chat, trimmed if they are too long.
4. When you say "remember" or "last time", a few matching lines from older chats.

## What would change for many users

* Add login, and give every user their own memory.
* Move the speech and language models to separate servers with graphics chips, and use a server such as vLLM that handles many users together.
* Replace SQLite with PostgreSQL, and the in memory cache with Redis.
* Use WebRTC for audio over the internet.
* Add a smart turn detection model, which listens to the meaning and tone instead of only silence.
