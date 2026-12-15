"""Active local server instance discovery file (``data/instance.json``).

Allows ``yearwheel mcp`` to verify it is speaking to the genuine running
Yearwheel dashboard on loopback before presenting its scoped ``agent-token``.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

INSTANCE_FILE = "instance.json"


@dataclass(frozen=True)
class InstanceInfo:
    host: str
    port: int
    instance_id: str
    pid: int


def write_instance(data_dir: Path, *, host: str, port: int) -> InstanceInfo:
    data_dir.mkdir(parents=True, exist_ok=True)
    info = InstanceInfo(
        host=host,
        port=port,
        instance_id=uuid.uuid4().hex,
        pid=os.getpid(),
    )
    target = data_dir / INSTANCE_FILE
    target.write_text(json.dumps(asdict(info), indent=2) + "\n", encoding="utf-8")
    return info


def read_instance(data_dir: Path) -> InstanceInfo | None:
    target = data_dir / INSTANCE_FILE
    if not target.is_file():
        return None
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        return InstanceInfo(
            host=str(raw["host"]),
            port=int(raw["port"]),
            instance_id=str(raw["instance_id"]),
            pid=int(raw["pid"]),
        )
    except (OSError, ValueError, KeyError, TypeError):
        return None


def clear_instance(data_dir: Path, instance_id: str | None = None) -> None:
    target = data_dir / INSTANCE_FILE
    if not target.is_file():
        return
    if instance_id is not None:
        current = read_instance(data_dir)
        if current is not None and current.instance_id != instance_id:
            return
    try:
        target.unlink()
    except OSError:
        return
