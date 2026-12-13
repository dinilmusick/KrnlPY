"""ULTRST-Armada semantic backend kernel for Python."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional

from gutpy import IdGenerator, Result


@dataclass
class ServiceContext:
    """Execution context passed to registered backend kernel services."""

    request_id: str = field(default_factory=lambda: IdGenerator.generate("req"))
    metadata: Dict[str, Any] = field(default_factory=dict)


class KernelRegistry:
    """Registry and executor for semantic backend services."""

    def __init__(self) -> None:
        self._services: Dict[str, Callable[[ServiceContext, Dict[str, Any]], Any]] = {}

    def register(
        self,
        name: str,
        handler: Callable[[ServiceContext, Dict[str, Any]], Any],
    ) -> None:
        self._services[name] = handler

    def has(self, name: str) -> bool:
        return name in self._services

    def execute(
        self,
        name: str,
        payload: Optional[Dict[str, Any]] = None,
        context: Optional[ServiceContext] = None,
    ) -> Result[Any]:
        if name not in self._services:
            return Result.failure(f"Service '{name}' is not registered")
        ctx = context or ServiceContext()
        try:
            output = self._services[name](ctx, payload or {})
            return Result.success(output)
        except Exception as exc:  # noqa: BLE001
            return Result.failure(str(exc))


__all__ = ["KernelRegistry", "ServiceContext"]
