from fastapi import APIRouter, HTTPException, Request

from mybot.pipeline.metrics import now_ms


router = APIRouter(prefix="/api")

TEST_SENTENCE = "Hello, this is a short voice test."


def ready_services(request):

    services = request.app.state.services

    if not services.ready:

        raise HTTPException(503, "Models are still loading")

    return services


@router.get("/health")
def health(request: Request):

    services = request.app.state.services

    settings = services.settings

    return {
        "status": "ok",
        "ready": services.ready,
        "llm": services.model.name if services.ready else settings.llm_size,
        "asr": settings.asr_engine,
        "tts": settings.tts_voice,
    }


@router.get("/models")
def models(request: Request):

    return {
        "ready": request.app.state.services.ready,
        "models": request.app.state.manager.describe(),
    }


@router.post("/models/{role}/test")
async def test_model(role: str, request: Request):

    services = ready_services(request)

    speech = services.speech

    started = now_ms()

    if role == "llm":

        first_ms = None

        parts = []

        question = [{"role": "user", "content": "Say hello in one short sentence."}]

        async for token in services.model.stream(question):

            first_ms = first_ms or round(now_ms() - started)

            parts.append(token)

        detail = {"output": "".join(parts).strip(), "first_word_ms": first_ms}

    elif role == "tts":

        pcm, rate = await speech.synthesize_fresh(TEST_SENTENCE)

        detail = {"output": f"{len(pcm) / 2 / rate:.1f} seconds of audio made"}

    elif role in ("asr", "vad"):

        detail = await speech.self_test(role, TEST_SENTENCE)

        started = now_ms() - detail.pop("elapsed_ms")

    else:

        raise HTTPException(404, "Unknown model role")

    return {"role": role, "total_ms": round(now_ms() - started), **detail}


@router.get("/stats")
def stats(request: Request):

    services = request.app.state.services

    return {
        "latency": services.latency.summary(),
        "response_cache": services.response_cache.stats(),
        "audio_cache": services.speech.audio_cache.stats() if services.ready else None,
    }


@router.get("/sessions")
def list_sessions(request: Request):

    return request.app.state.services.store.sessions()


@router.get("/sessions/{session_id}")
def read_session(session_id: str, request: Request):

    return request.app.state.services.store.session_messages(session_id)


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str, request: Request):

    request.app.state.services.store.delete_session(session_id)

    return {"deleted": session_id}


@router.get("/facts")
def read_facts(request: Request):

    return request.app.state.services.store.facts()


@router.delete("/facts")
def delete_facts(request: Request):

    services = request.app.state.services

    services.store.clear_facts()

    services.response_cache.clear()

    return {"cleared": True}
