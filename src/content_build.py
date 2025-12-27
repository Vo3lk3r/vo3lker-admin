import argparse
import logging
from pathlib import Path
from src.queue_processor import process_queue

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Build content artifacts from content_queue (wrapper over queue_processor)")
    parser.add_argument("--ssot-root", required=True)
    parser.add_argument("--id")  # legacy, ignored
    parser.add_argument("--next", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--out", default="output")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()

    # Legacy mapping: --next means process the next item (limit 1 if not provided)
    limit = args.limit
    if args.next and not limit:
        limit = 1

    res = process_queue(
        ssot_root=Path(args.ssot_root),
        out_dir=Path(args.out),
        limit=limit,
        rebuild=args.rebuild,
    )
    logger.info("%s", res)


if __name__ == "__main__":
    main()
