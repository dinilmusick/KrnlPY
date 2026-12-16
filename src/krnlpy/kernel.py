from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable
from gutpy import GutError, Semver

class LifecycleState(str, Enum):
    CREATED = "created"
    INITIALIZING = "initializing"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"

@dataclass
class ServiceDescriptor:
    id: str
    version: str
    protocol: str = "in-memory"
    capabilities: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

class ServiceRegistry:
    def __init__(self) -> None: self._services: dict[str, ServiceDescriptor] = {}
    def register(self, desc: ServiceDescriptor) -> None:
        Semver.parse(desc.version)
        self._services[desc.id] = desc
    def get(self, service_id: str) -> ServiceDescriptor | None: return self._services.get(service_id)
    def discover(self, capability: str | None = None) -> list[ServiceDescriptor]:
        items = list(self._services.values())
        return items if capability is None else [s for s in items if capability in s.capabilities]
    def unregister(self, service_id: str) -> bool: return self._services.pop(service_id, None) is not None

class ServiceStateStore:
    def __init__(self) -> None: self._state: dict[str, Any] = {}
    def set(self, key: str, value: Any) -> None: self._state[key] = value
    def get(self, key: str, default: Any = None) -> Any: return self._state.get(key, default)
    def delete(self, key: str) -> bool: return self._state.pop(key, None) is not None
    def snapshot(self) -> dict[str, Any]: return dict(self._state)

class ServiceEventBus:
    def __init__(self) -> None: self._handlers: dict[str, list[Callable[[Any], None]]] = {}
    def on(self, topic: str, handler: Callable[[Any], None]) -> Callable[[], None]:
        self._handlers.setdefault(topic, []).append(handler)
        return lambda: self._handlers[topic].remove(handler) if handler in self._handlers.get(topic, []) else None
    def emit(self, topic: str, payload: Any = None) -> int:
        hs = list(self._handlers.get(topic, []))
        for h in hs: h(payload)
        return len(hs)
