import json
import logging
import re
from urllib.parse import urlsplit

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from mybot.pipeline.timers import TimerBox
from mybot.pipeline.voice_session import VoiceSession
from mybot.server.channel import Channel


router = APIRouter()

log = logging.getLogger("mybot")

SESSION_ID = re.compile(r"^[a-f0-9]{32}$")

MAX_AUDIO_BYTES = 64000

MAX_TEXT_CHARS = 2000


def same_origin(websocket):

    origin = websocket.headers.get("origin")

    if origin is None or origin in websocket.app.state.services.settings.dev_origins:

        return True

    return urlsplit(origin).netloc == websocket.headers.get("host")


async def handle_control(session, message):

    kind = message.get("type")

    if kind == "text":

        text = str(message.get("text", "")).strip()[:MAX_TEXT_CHARS]

        if text:

            await session.handle_text(text, bool(message.get("speak")))

    elif kind == "playback":

        session.playing = bool(message.get("active"))

    elif kind == "wake":

        session.wake_required = bool(message.get("enabled"))

    elif kind == "stop":

        await session.interrupt()

    elif kind == "mic_off":

        await session.reset_listening()


@router.websocket("/ws")
async def voice_socket(websocket: WebSocket):

    if not same_origin(websocket):

        await websocket.close(code=1008)

        return

    services = websocket.app.state.services

    if not services.ready:

        await websocket.accept()

        await websocket.close(code=1013)

        return

    requested = websocket.query_params.get("session", "")

    session_id = requested if SESSION_ID.match(requested) else services.store.new_session_id()

    await websocket.accept()

    channel = Channel(websocket)

    session = VoiceSession(session_id, services, channel, TimerBox())

    await channel.send_json({"type": "ready", "session": session_id})

    try:

        while True:

            packet = await websocket.receive()

            if packet["type"] == "websocket.disconnect":

                break

            if packet.get("bytes") is not None:

                if len(packet["bytes"]) <= MAX_AUDIO_BYTES:

                    await session.feed_audio(packet["bytes"])

            elif packet.get("text"):

                try:

                    message = json.loads(packet["text"])

                except json.JSONDecodeError:

                    continue

                if isinstance(message, dict):

                    await handle_control(session, message)

    except WebSocketDisconnect:

        pass

    except Exception:

        log.exception("Voice session failed")

    finally:

        await session.close()
