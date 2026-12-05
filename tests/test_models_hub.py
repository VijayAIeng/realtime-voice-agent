import tarfile
import threading
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from mybot.config import Settings
from mybot.models_hub.catalog import ModelSpec, selected
from mybot.models_hub.downloader import DownloadStopped, ensure_model
from mybot.models_hub.manager import ModelManager


PAYLOAD = bytes(range(256)) * 9000


class Files(BaseHTTPRequestHandler):

    def __init__(self, files, *args):

        self.files = files

        super().__init__(*args)

    def do_GET(self):

        body = self.files[self.path[1:]]

        start = 0

        if "Range" in self.headers:

            start = int(self.headers["Range"].split("=")[1].rstrip("-"))

        self.send_response(206 if start else 200)

        self.send_header("Content-Length", str(len(body) - start))

        self.end_headers()

        self.wfile.write(body[start:])

    def log_message(self, *args):

        pass


@pytest.fixture
def web(monkeypatch, tmp_path):

    monkeypatch.setenv("no_proxy", "127.0.0.1")

    folder = tmp_path / "source" / "voice"

    folder.mkdir(parents=True)

    (folder / "tokens.txt").write_text("a b c")

    archive = tmp_path / "voice.tar.bz2"

    with tarfile.open(archive, "w:bz2") as handle:

        handle.add(folder, arcname="voice")

    files = {"model.bin": PAYLOAD, "voice.tar.bz2": archive.read_bytes()}

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Files, files))

    threading.Thread(target=server.serve_forever, daemon=True).start()

    yield f"http://127.0.0.1:{server.server_port}"

    server.shutdown()

    server.server_close()


def spec(url, target):

    return ModelSpec("x", "llm", "Test", target, url, 1, "none", "job", "why")


def test_download_continues_after_a_break(web, tmp_path):

    models = tmp_path / "models"

    models.mkdir()

    (models / "model.bin.part").write_bytes(PAYLOAD[:5000])

    path = ensure_model(spec(f"{web}/model.bin", "model.bin"), models)

    assert path.read_bytes() == PAYLOAD


def test_archives_are_unpacked(web, tmp_path):

    path = ensure_model(spec(f"{web}/voice.tar.bz2", "voice"), tmp_path / "models")

    assert (path / "tokens.txt").read_text() == "a b c"


def test_a_stopped_download_is_not_marked_complete(web, tmp_path):

    models = tmp_path / "models"

    with pytest.raises(DownloadStopped):

        ensure_model(spec(f"{web}/model.bin", "model.bin"), models, stop=lambda: True)

    assert not (models / "model.bin").exists()


def test_manager_loads_every_role():

    loaders = {role: lambda path, settings: path.name for role in ("vad", "asr", "llm", "tts")}

    manager = ModelManager(Settings(), loaders, fetch=lambda s, d, p, stop: d / s.target)

    assert manager.prepare() is True

    assert manager.loaded["llm"] == "Qwen3.5-2B-Q4_K_M.gguf"

    assert sum(row["active"] for row in manager.describe()) == 4


def test_manager_reports_errors():

    def fail(spec, folder, progress, stop):

        raise OSError("no internet")

    manager = ModelManager(Settings(), fetch=fail)

    assert manager.prepare() is False

    assert manager.status["vad"]["error"] == "no internet"


def test_unknown_model_name_is_refused():

    with pytest.raises(ValueError):

        selected(Settings(llm_size="900b"))
