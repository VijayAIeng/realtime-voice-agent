import platform
import shutil
import subprocess
import sys
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

WHEELS = "https://abetlen.github.io/llama-cpp-python/whl"


def run(*command, cwd=ROOT):

    print("\n>", " ".join(str(part) for part in command), flush=True)

    subprocess.run([str(part) for part in command], cwd=cwd, check=True)


def main():

    if not (3, 12) <= sys.version_info[:2] <= (3, 13):

        sys.exit("Please run this with Python 3.12 or 3.13. On Apple Silicon use 3.12.")

    environment = ROOT / ".venv"

    if not environment.exists():

        venv.create(environment, with_pip=True)

    windows = platform.system() == "Windows"

    python = environment / ("Scripts/python.exe" if windows else "bin/python")

    apple = platform.system() == "Darwin" and platform.machine() == "arm64"

    run(python, "-m", "pip", "install", "--upgrade", "pip")

    run(
        python, "-m", "pip", "install", "-r", "requirements-dev.txt",
        "--prefer-binary",
        "--extra-index-url", f"{WHEELS}/{'metal' if apple else 'cpu'}",
    )

    settings_file = ROOT / ".env"

    if not settings_file.exists():

        shutil.copy(ROOT / ".env.example", settings_file)

    npm = shutil.which("npm")

    if not npm:

        sys.exit("Node.js is missing. Install Node.js 22 or newer, then run this again.")

    run(npm, "install", cwd=ROOT / "frontend")

    run(npm, "run", "build", cwd=ROOT / "frontend")

    run(python, "scripts/download_models.py")

    print(f"\nSetup finished. Start My-bot with:  {python.relative_to(ROOT)} run.py")


if __name__ == "__main__":

    main()
