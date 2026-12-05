import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mybot.config import load_settings
from mybot.models_hub.catalog import CATALOG, selected
from mybot.models_hub.downloader import ensure_model


def show(done, total):

    if total:

        print(f"\r  {done * 100 // total:3d}%  of {total // 1_000_000} MB", end="", flush=True)


def main():

    parser = argparse.ArgumentParser(description="Download My-bot models")

    parser.add_argument("--all", action="store_true", help="Also get the optional models")

    options = parser.parse_args()

    settings = load_settings()

    chosen = selected(settings)

    if settings.llm_provider == "echo":

        del chosen["llm"]

    wanted = CATALOG if options.all else chosen.values()

    for spec in wanted:

        print(f"{spec.name}")

        try:

            ensure_model(spec, settings.models_dir, show)

        except OSError as error:

            sys.exit(f"\n  Download failed: {error}\n  Check your internet and run this again.")

        print("\r  ready" + " " * 30)

    print("All models are ready.")


if __name__ == "__main__":

    main()
