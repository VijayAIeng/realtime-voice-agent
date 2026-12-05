# Resume and interview guide

Say only what you have run and understood. Interviewers often ask "show me" and "why". Before you add the project to your resume, run it, read the code, change something, and measure the speed on your own computer.

## Resume entry

Replace the part in square brackets with your own measured number and machine.

**My-bot: Real Time Voice to Voice Assistant** (Python, FastAPI, WebSocket, llama.cpp, Qwen 3.5, sherpa-onnx, Silero VAD, SQLite, Next.js, TypeScript, Tailwind CSS)

* Built a streaming voice pipeline (VAD, ASR, LLM, TTS) with open models, measuring [median] ms from end of speech to first audio on [your computer].
* Added speculative response generation during end of turn silence, with safe cancellation when the speaker continues.
* Implemented barge in, conversation memory, response and audio caching, and a live latency dashboard.
* Ran all models locally with automatic, resumable download and loading, and a Next.js page showing each model's status and live tests.
* Covered the pipeline with automated tests using fake models.

If your median is above 500 ms, write the real number. A true number that you can explain is stronger than "sub 500 ms" that falls apart in a demo.

## A 60 second explanation

"My-bot is a voice assistant that runs on my own computer. The browser streams microphone audio over a WebSocket. The server detects speech, transcribes it while the person is still talking, and streams the language model output into text to speech one sentence at a time. The biggest delay was waiting to be sure the person had finished, so I start preparing the answer early and throw it away if they continue. I measure every stage, so I know where the time goes."

## Questions you may be asked

**Why not wait for the full answer before speaking?**
The person would sit in silence for several seconds. Speaking the first short piece while the rest is still being written makes the wait feel much shorter.

**How do you know when the user has stopped?**
A voice detection model scores every 32 ms of audio. After 400 ms of low scores, the turn ends. A shorter wait is faster but cuts people off, so it is a trade between speed and politeness.

**What happens if your early guess is wrong?**
The hidden task is cancelled. It has not saved a message, changed memory or played sound, so the user never notices. The cost is some wasted computing.

**How does interruption work?**
While the bot is busy, the server needs 250 ms of speech before it reacts, to avoid reacting to a cough. Then it cancels the turn and tells the browser to stop the audio. The browser also uses echo cancellation.

**Why can some questions not be cached?**
Words like "it", "my" or "today" mean different things at different times. Reusing an old answer would give wrong replies.

**What was hard?**
Talk about problems you really saw. Two found while this code was being built: the recogniser dropped first words until a short silence was added in front of each stream, and a last word could arrive after the early guess, so the final text is compared with the guess before it is used. Run the code and learn these two well.

**How would you scale it?**
Separate the model servers, use vLLM for batching on graphics chips, give each user their own memory, move to PostgreSQL and Redis, and use WebRTC for audio.

**How do you measure quality, not only speed?**
Record your own test sentences and compare the transcript with the true words (word error rate). For answers, keep a list of questions and review the replies after each model change. This is a good next feature to build yourself.

**Why run the model with llama.cpp instead of a hosted service?**
The data stays on the computer, there is no cost per question, and it works without internet after setup. The price is that a small model is less clever, and speed depends on your hardware.

## Demo plan for two minutes

1. Open the Models page, explain the four models and run one live test.
2. Ask a question by voice and point at the speed panel.
3. Interrupt a long answer.
4. Tell it your name, start a new chat, and ask for your name.
5. Set a ten second timer.
6. Open `voice_session.py` and explain the early guess.

Practise the demo with headphones, and keep a screen recording ready in case the microphone fails.
