import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion.pipeline import run_ingestion_pipeline

def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest FinBase knowledge-base documents.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-process and re-index all documents even if unchanged.",
    )
    args = parser.parse_args()

    result = run_ingestion_pipeline(force=args.force)
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()