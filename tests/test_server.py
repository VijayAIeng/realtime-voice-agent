import json

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from mybot.config import Settings
from mybot.main import create_app
from mybot.models_hub.manager import ModelManager
from mybot.pipeline.services import Services
from mybot.memory.store import MemoryStore
from tests.fakes import build_services


@pytest.fixture
def client():

    app = create_app(Settings(), build_services(), ModelManager(Settings()))

    with TestClient(app) as test_client:

        yield test_client


def read_until_done(socket):

    events = []

    while not events or events[-1].get("type") != "done":

        message = socket.receive()

        if message.get("text"):

            events.append(json.loads(message["text"]))

    return events


def test_text_chat_history_and_delete(client):

    with client.websocket_connect("/ws") as socket:

        session = socket.receive_json()["session"]

        socket.send_json({"type": "text", "text": "Hello there friend", "speak": True})

        kinds = [event["type"] for event in read_until_done(socket)]

    assert {"user", "token", "metrics", "done"} <= set(kinds)

    assert len(client.get(f"/api/sessions/{session}").json()) == 2

    client.delete(f"/api/sessions/{session}")

    assert client.get("/api/sessions").json() == []


def test_models_health_and_model_test(client):

    assert len(client.get("/api/models").json()["models"]) == 7

    assert client.get("/api/health").json()["ready"] is True

    assert "audio" in client.post("/api/models/tts/test").json()["output"]

    assert client.post("/api/models/nothing/test").status_code == 404


def test_other_websites_cannot_connect(client):

    with pytest.raises(WebSocketDisconnect):

        with client.websocket_connect("/ws", headers={"origin": "http://evil.example"}):

            pass


def test_unknown_host_names_are_refused(client):

    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400


def test_chat_waits_until_models_are_loaded():

    services = Services(Settings(), store=MemoryStore(":memory:"))

    manager = ModelManager(Settings(), fetch=lambda *args: (_ for _ in ()).throw(OSError("x")))

    with TestClient(create_app(Settings(), services, manager)) as client:

        assert client.post("/api/models/llm/test").status_code == 503

        with client.websocket_connect("/ws") as socket:

            with pytest.raises(WebSocketDisconnect) as closed:

                socket.receive_json()

    assert closed.value.code == 1013
