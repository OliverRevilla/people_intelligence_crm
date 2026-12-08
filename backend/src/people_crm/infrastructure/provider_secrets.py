"""Provider secret storage ports and the development-only local implementation."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from threading import Lock
from typing import Protocol

_ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ProviderSecretStore(Protocol):
    """Port used by provider settings and verification services."""

    def get(self, env_name: str) -> str | None: ...
    def set_many(self, values: dict[str, str]) -> None: ...
    def configured(self, env_names: tuple[str, ...]) -> tuple[str, ...]: ...


class LocalEnvSecretStore:
    """Development secret store backed by an ignored ``.env.local`` file."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or Path(__file__).resolve().parents[3] / ".env.local"
        self._lock = Lock()

    def get(self, env_name: str) -> str | None:
        values = self._read_file()
        value = values.get(env_name)
        if value:
            return value
        value = os.getenv(env_name)
        return value or None

    def set_many(self, values: dict[str, str]) -> None:
        if any(not _ENV_NAME.fullmatch(name) for name in values):
            raise ValueError("Invalid environment variable name")
        if any(not value.strip() for value in values.values()):
            raise ValueError("Secret values cannot be empty")

        with self._lock:
            current = self._read_file()
            current.update(values)
            self._write_file(current)

    def configured(self, env_names: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(name for name in env_names if self.get(name))

    def _read_file(self) -> dict[str, str]:
        if not self.path.exists():
            return {}
        values: dict[str, str] = {}
        for raw_line in self.path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            name, separator, raw_value = line.partition("=")
            name = name.strip()
            if not separator or not _ENV_NAME.fullmatch(name):
                continue
            raw_value = raw_value.strip()
            if len(raw_value) >= 2 and raw_value[0] == raw_value[-1] == '"':
                try:
                    raw_value = json.loads(raw_value)
                except json.JSONDecodeError:
                    pass
            elif len(raw_value) >= 2 and raw_value[0] == raw_value[-1] == "'":
                raw_value = raw_value[1:-1].replace("\\'", "'")
            values[name] = raw_value
        return values

    def _write_file(self, values: dict[str, str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(prefix=".env.local.", dir=self.path.parent)
        temporary_path = Path(temporary_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(
                    "# Local provider credentials. Never commit this file.\n"
                    + "".join(f"{name}={json.dumps(value)}\n" for name, value in sorted(values.items()))
                )
            try:
                os.chmod(temporary_path, 0o600)
            except OSError:
                pass
            os.replace(temporary_path, self.path)
        finally:
            if temporary_path.exists():
                temporary_path.unlink()
