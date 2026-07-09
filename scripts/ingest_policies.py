#!/usr/bin/env python3
"""Index all Markdown policy files under data/policy_docs (or --dir)."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.core.database import AsyncSessionLocal
from app.services.ingest_service import ingest_policy_file


async def run(directory: Path) -> None:
    if not directory.is_dir():
        raise SystemExit(f"Not a directory: {directory}")
    md_files = sorted(directory.glob("*.md"))
    if not md_files:
        raise SystemExit(f"No *.md files under {directory}")

    async with AsyncSessionLocal() as session:
        for path in md_files:
            await ingest_policy_file(session, path)
            await session.commit()
            print(f"Indexed: {path.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Markdown policies into pgvector")
    parser.add_argument(
        "--dir",
        type=Path,
        default=_ROOT / "data" / "policy_docs",
        help="Directory containing *.md policy files",
    )
    args = parser.parse_args()
    asyncio.run(run(args.dir.resolve()))


if __name__ == "__main__":
    main()
