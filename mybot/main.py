import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

from mybot import __version__
from mybot.config import load_settings
from mybot.llm.echo import EchoModel
from mybot.models_hub.manager import ModelManager
from mybot.pipeline.services import Services, SpeechService
from mybot.server import http_routes, ws_routes


log = logging.getLogger("mybot")


def setup_logging():

    if not log.handlers:

        handler = logging.StreamHandler()

        handler.setFormatter(logging.Formatter("My-bot: %(message)s"))

        log.addHandler(handler)

    log.setLevel(logging.INFO)


async def load_models(services, manager):

    if not await asyncio.to_thread(manager.prepare):

        log.error("Some models are not ready. See the Models page or the messages above.")

        return

    loaded = manager.loaded

    speech = SpeechService(loaded["vad"], loaded["asr"], loaded["tts"])

    model = loaded.get("llm") or EchoModel()

    await model.warm_up()

    await speech.speak("Hello, I am ready.")

    services.attach(speech, model)

    log.info("Everything is ready")


def create_app(settings=None, services=None, manager=None):

    settings = settings or load_settings()

    setup_logging()

    @asynccontextmanager
    async def lifespan(app):

        app.state.services = services or Services(settings)

        app.state.manager = manager or ModelManager(settings)

        loader = None

        if not app.state.services.ready:

            loader = asyncio.create_task(load_models(app.state.services, app.state.manager))

        yield

        app.state.manager.stop()

        if loader:

            await asyncio.gather(loader, return_exceptions=True)

        if app.state.services.ready:

            await app.state.services.model.close()

            app.state.services.speech.close()

    app = FastAPI(title="My-bot", version=__version__, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.dev_origins),
        allow_methods=["GET", "POST", "DELETE"],
    )

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["127.0.0.1", "localhost", "testserver", settings.host],
    )

    app.include_router(http_routes.router)

    app.include_router(ws_routes.router)

    if settings.web_dir.exists():

        app.mount("/", StaticFiles(directory=settings.web_dir, html=True), name="web")

    else:

        @app.get("/")
        def missing_screen():

            return PlainTextResponse(
                "The screen is not built yet. Run: npm run build inside the frontend folder."
            )

    return app
