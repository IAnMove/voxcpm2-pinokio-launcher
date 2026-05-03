import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT / "app"
sys.path.insert(0, str(APP_DIR))

from app import run_demo  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default="openbmb/VoxCPM-0.5B")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--server-name", default="127.0.0.1")
    args = parser.parse_args()

    run_demo(
        server_name=args.server_name,
        server_port=args.port,
        model_id=args.model_id,
    )


if __name__ == "__main__":
    main()
