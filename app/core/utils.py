from __future__ import annotations

import os
import uuid
from pathlib import Path


def get_uuid() -> str:
    return str(uuid.uuid4())


def get_project_root() -> str:
    return str(Path(os.getcwd()))
