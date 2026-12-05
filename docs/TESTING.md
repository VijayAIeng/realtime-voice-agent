# Testing lesson

## Why we test

Imagine you build a toy car. Before you race it, you check each wheel, then you check that the wheels turn together, and then you drive it. Software testing is the same three steps.

## Level 1: test one small part

This is called a **unit test**. It checks one block alone. Run all tests with this command.

```bash
source .venv/bin/activate
pytest -v
```

Each line says `PASSED`, `FAILED` or `SKIPPED`. A skipped test is waiting for a model that you have not downloaded.

| Test file | What it checks |
| --- | --- |
| `test_endpointing.py` | Finding the start and end of speech. |
| `test_text_pieces.py` | Cutting sentences, cache rules, facts and wake word. |
| `test_memory_and_skills.py` | Saving, recalling and quick skills. |
| `test_local_llm.py` | Streaming and stopping the language model, using a pretend engine. |
| `test_models_hub.py` | Downloading, continuing a broken download, and loading. |
| `test_voice_session.py` | A whole voice turn, interruption and the early guess. |
| `test_server.py` | The web addresses, the WebSocket and safety checks. |
| `test_real_models.py` | The real downloaded models. |

### Read one test

A test has three parts: **get ready**, **do one thing**, and **check the answer**.

```python
def test_wake_word():

    words = ("hey bot",)

    heard = strip_wake_word("Hey bot, what time is it", words)

    assert heard == "What time is it"
```

`assert` means "this must be true". If it is not true, the test fails and shows you both values.

### Run just one test

```bash
pytest tests/test_text_pieces.py -v
pytest -k wake_word -v
```

### Practise: break it on purpose

Open `mybot/cache/policy.py` and change `len(words) < 3` to `len(words) < 30`. Run `pytest`. A test fails. Read the message, undo your change, and run it again. Now you know the test protects that rule.

### Why use pretend models

Real models are big and slow, and their answers change. A pretend model (called a **fake**) always behaves the same, so a failure means your code is wrong. Look at `tests/fakes.py`.

## Level 2: test the real models

After the models are downloaded, run this.

```bash
pytest tests/test_real_models.py -v
```

One test makes a spoken sentence, finds the speech in it and writes it down again. The other asks the real language model for the capital of France. You can also open the Models page and press **Run a live test** on each card.

## Level 3: test by hand

Start `python run.py` and open the page. Fill in the last column yourself.

| Step | Expected result | Pass or fail |
| --- | --- | --- |
| Open the Models page | Four models say Ready | |
| Say "What time is it?" | Spoken time, answered by `skill` | |
| Type "My name is Arun", then "What is my name?" | It answers Arun | |
| Say "Set a timer for ten seconds" | It speaks again after ten seconds | |
| Ask "What is a black hole?" twice | Second answer comes from `cache` | |
| Ask for a long story and talk over it | It stops and listens | |
| Tick wake word and speak without "Hey bot" | Nothing happens | |
| Click an old chat | Old messages return | |
| Turn off the internet and ask a question | It still answers | |

## Level 4: test the speed

Restart the server, so old cached answers do not make the numbers look better. Then run this in a second terminal.

```bash
python scripts/benchmark.py
```

Read each part of one result.

| Name | Meaning |
| --- | --- |
| `total_ms` | From the end of your speech to the first sound, measured in the server. |
| `endpoint_ms` | Time spent being sure you had finished. |
| `asr_final_ms` | Time to finish the written words. |
| `llm_first_token_ms` | Time until the brain wrote its first piece. |
| `tts_first_ms` | Time to make the first sound. Zero means it came from the cache. |
| `source` | Who answered: `llm`, `cache` or `skill`. |

These steps overlap, so do not add them together. The **median** is the middle result. The **worst** result matters too, because users remember slow moments.

To use your own voice, record mono 16 bit WAV files.

```bash
python scripts/benchmark.py --wav question1.wav question2.wav
```

## Check the screen code

TypeScript can find mistakes before you run the page.

```bash
cd frontend
npm run typecheck
npm run build
```

In developer mode you may see a "WebSocket is closed before the connection is established" message in the browser console. React starts the page twice in developer mode, so the first connection is closed on purpose.

## When something fails

1. Read the **last** lines of the error first.
2. Find the first file name that belongs to My-bot.
3. Run only that test.
4. Change one thing, then run it again.
