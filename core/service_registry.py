from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass(slots=True)
class ServiceRegistry:
    """Simple dependency registry used by orchestrators and API layers."""

    _services: Dict[str, Any] = field(default_factory=dict)

    def register(self, name: str, service: Any) -> None:
        self._services[name] = service

    def get(self, name: str, default: Any = None) -> Any:
        return self._services.get(name, default)

    def require(self, name: str) -> Any:
        if name not in self._services:
            raise KeyError(f"Service '{name}' not registered.")
        return self._services[name]

    def snapshot(self) -> Dict[str, str]:
        return {name: service.__class__.__name__ for name, service in self._services.items()}
