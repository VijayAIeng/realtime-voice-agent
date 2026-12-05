# How to write this modular code

## What modular means

Imagine a box of building blocks. Each block has one shape and one job. You can swap a red block for a blue block without breaking the whole tower.

In code, a module is one file with one job. The file that turns text into speech does not know about the database. The database file does not know about microphones.

## The folders

```text
My-bot/
  run.py                    starts the server
  mybot/
    config.py               all settings in one place
    main.py                 builds the web app
    audio/                  sound bytes, voice detection, turn rules
    speech/                 speech to text, text to speech, sentence cutting
    llm/                    one common shape, local model and demo model
    models_hub/             model list, download and loading
    memory/                 database, facts, context building
    cache/                  what may be reused
    skills/                 quick jobs such as time and timers
    pipeline/               connects the parts into one conversation
    server/                 web and WebSocket routes
  frontend/                 the Next.js screen
    app/                    one folder for each page
    components/             small screen blocks
    hooks/                  screen logic
    lib/                    microphone, audio player, connection
  scripts/                  setup, download models, measure speed
  tests/                    checks for every part
```

## Write it in this order

Build the small blocks first, and join them later. After each step, run its test before moving on.

1. **`config.py`**: decide every setting early, so numbers are not hidden inside other files.
2. **`audio/pcm.py`**: turn bytes into numbers and back again.
3. **`audio/vad.py` and `audio/endpointing.py`**: find where speech starts and ends. The endpointer receives plain numbers, so you can test it without a microphone.
4. **`speech/asr.py`**: audio in, text out.
5. **`speech/tts.py`**: text in, audio out.
6. **`speech/chunker.py`**: cut a stream of words into sentences.
7. **`llm/base.py`**, then `llm/local.py`, then `models_hub/` to download and load everything.
8. **`memory/`**: save messages and facts, then build the context.
9. **`cache/` and `skills/`**: add the shortcuts.
10. **`pipeline/responder.py`**: decide who answers: a skill, the cache, or the model.
11. **`pipeline/turn.py`**: run one question and answer, and be able to cancel it.
12. **`pipeline/voice_session.py`**: handle the whole conversation for one browser.
13. **`server/`**: add the web and WebSocket addresses.
14. **`frontend/lib/`**, then `hooks/`, `components/` and `app/`: build the screen from the smallest piece upwards.

## Five habits to copy

**One job for each file.** If you need the word "and" to explain what a file does, think about splitting it.

**Pass helpers in from outside.** The session receives its speech and model objects instead of creating them. This is called dependency injection. It lets the tests give it pretend models.

**Agree on a shape.** Every language model has a `stream` method that gives words one at a time. The rest of the program does not care which model is behind it.

**Do not act before you are sure.** `Responder.prepare` only prepares. Saving facts and clearing memory happen in `commit`, after My-bot knows you finished speaking.

**Make everything cancellable.** A voice assistant is interrupted all the time. Each turn is one task that can be stopped cleanly.

## Style used in this project

* Names explain the code, so there are no comment lines. In team work, a short note that explains **why** something odd is done is still helpful.
* Blank lines separate each small idea.
* Settings come from the `.env` file, and no secret is written in the code.

## Practise: add your own skill

Open `mybot/skills/router.py`. Add a pattern for "tell me a joke", and return a `SkillResult` with your joke. Then add a test in `tests/test_memory_and_skills.py` and run `pytest`. If you can do this and explain it, you understand how the blocks fit together.
