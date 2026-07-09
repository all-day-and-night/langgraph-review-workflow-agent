#!/usr/bin/env python3
"""Load creatives_sample.jsonl into the creatives table (idempotent upsert by creative_id)."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.services.creative_service import seed_creatives_from_jsonl


async def run(jsonl_path: Path) -> None:
    n = await seed_creatives_from_jsonl(jsonl_path.resolve())
    print(f"Seeded {n} creatives from {jsonl_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed creatives from JSONL")
    parser.add_argument(
        "--file",
        type=Path,
        default=_ROOT / "data" / "dataset" / "creatives_sample.jsonl",
        help="Path to creatives_sample.jsonl",
    )
    args = parser.parse_args()
    try:
        asyncio.run(run(args.file.resolve()))
    except FileNotFoundError as e:
        raise SystemExit(f"File not found: {e}") from e


if __name__ == "__main__":
    main()
