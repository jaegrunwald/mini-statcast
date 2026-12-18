"""Project tasks that work the same on Windows, macOS and Linux (standard library only).

    python tasks.py setup   create .venv and install the app with its dev tools
    python tasks.py seed    load the real game (pitches, then batter names) into statcast.db
    python tasks.py test    run the test suite
    python tasks.py run     serve the API and viewer at http://127.0.0.1:8000
    python tasks.py all     setup, seed, test, then run
"""
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
# Every task runs the venv's Python, so it doesn't matter which Python ran this file.
VENV_PYTHON = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def run(*args: str) -> None:
    print("$", "python", *args, flush=True)
    subprocess.run([str(VENV_PYTHON), *args], cwd=ROOT, check=True)


def require_venv() -> None:
    if not VENV_PYTHON.exists():
        sys.exit("No .venv yet: run `python tasks.py setup` first.")


def setup() -> None:
    if sys.version_info < (3, 11):
        sys.exit(f"Python 3.11+ is required; this is {sys.version.split()[0]}.")
    if not VENV_PYTHON.exists():
        print(f"Creating {VENV}", flush=True)
        venv.create(VENV, with_pip=True)
    run("-m", "pip", "install", "--quiet", "-e", ".[dev]")


def seed() -> None:
    require_venv()
    # Idempotent: running it again changes nothing.
    run("ingest.py")  # the pitcher search: every pitch, with pitcher names
    # The batter search has the same pitches with batter names in player_name,
    # so this run only fills in names (295 unchanged).
    run("ingest.py", "data/savant_batter.csv", "--names-from", "batter")


def test() -> None:
    require_venv()
    run("-m", "pytest")


def serve() -> None:
    require_venv()
    print("Viewer: http://127.0.0.1:8000   API docs: http://127.0.0.1:8000/docs   Stop: Ctrl+C")
    run("-m", "uvicorn", "app.main:app")


def all_tasks() -> None:
    setup()
    seed()
    test()
    serve()


TASKS = {"setup": setup, "seed": seed, "test": test, "run": serve, "all": all_tasks}


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in TASKS:
        sys.exit(__doc__)
    try:
        TASKS[sys.argv[1]]()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)  # the failing command already printed why
    except KeyboardInterrupt:
        pass  # Ctrl+C is how `run` is meant to stop


if __name__ == "__main__":
    main()
