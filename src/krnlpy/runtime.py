from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable
from gutpy import GutError, generate_id
from .kernel import LifecycleState, ServiceDescriptor, ServiceEventBus, ServiceRegistry, ServiceStateStore

class MemoryTransport:
    def __init__(self) -> None: self._channels: dict[str, list[Callable[[Any], Any]]] = {}
    def bind(self, channel: str, handler: Callable[[Any], Any]) -> None: self._channels.setdefault(channel, []).append(handler)
    def send(self, channel: str, message: Any) -> list[Any]: return [h(message) for h in self._channels.get(channel, [])]

class ProtocolResolver:
    def __init__(self) -> None: self._handlers: dict[str, Callable[[ServiceDescriptor, Any], Any]] = {}
    def register(self, protocol: str, handler: Callable[[ServiceDescriptor, Any], Any]) -> None: self._handlers[protocol] = handler
    def resolve(self, protocol: str) -> Callable[[ServiceDescriptor, Any], Any]:
        if protocol not in self._handlers: raise GutError("UNKNOWN_PROTOCOL", f"Protocol {protocol} not registered")
        return self._handlers[protocol]

class LifecycleManager:
    def __init__(self, bus: ServiceEventBus | None = None) -> None:
        self._state = LifecycleState.CREATED; self._bus = bus or ServiceEventBus()
    @property
    def state(self) -> LifecycleState: return self._state
    def transition(self, next_state: LifecycleState) -> LifecycleState:
        self._state = next_state; self._bus.emit("lifecycle.changed", next_state.value); return self._state

@dataclass
class OrchestrationStep:
    id: str; action: Callable[[dict[str, Any]], Any]

class Orchestrator:
    def run(self, steps: list[OrchestrationStep], initial: dict[str, Any] | None = None) -> dict[str, Any]:
        ctx = dict(initial or {})
        for s in steps: ctx[s.id] = s.action(ctx)
        return ctx

class ServiceRuntime:
    def __init__(self) -> None:
        self.id = generate_id("krnl")
        self.registry = ServiceRegistry(); self.state_store = ServiceStateStore()
        self.event_bus = ServiceEventBus(); self.transport = MemoryTransport()
        self.protocols = ProtocolResolver(); self.lifecycle = LifecycleManager(self.event_bus)
        self.orchestrator = Orchestrator()
    def start(self) -> None:
        self.lifecycle.transition(LifecycleState.INITIALIZING); self.lifecycle.transition(LifecycleState.RUNNING)
    def stop(self) -> None:
        self.lifecycle.transition(LifecycleState.STOPPING); self.lifecycle.transition(LifecycleState.STOPPED)
