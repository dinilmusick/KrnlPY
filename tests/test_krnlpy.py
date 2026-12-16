import pytest
from gutpy import GutError
from krnlpy import LifecycleState, OrchestrationStep, ServiceDescriptor, ServiceRuntime

def test_krnl_runtime():
    rt = ServiceRuntime()
    events = []
    rt.event_bus.on("lifecycle.changed", lambda s: events.append(s))
    rt.start()
    assert rt.lifecycle.state == LifecycleState.RUNNING and events == ["initializing", "running"]
    desc = ServiceDescriptor(id="auth", version="1.0.0", protocol="mem", capabilities=("oauth",))
    rt.registry.register(desc)
    assert len(rt.registry.discover("oauth")) == 1
    rt.state_store.set("ready", True)
    assert rt.state_store.snapshot() == {"ready": True}
    rt.transport.bind("ping", lambda m: {"pong": m})
    assert rt.transport.send("ping", 42) == [{"pong": 42}]
    rt.protocols.register("mem", lambda d, p: f"{d.id}:{p}")
    assert rt.protocols.resolve("mem")(desc, "ok") == "auth:ok"
    with pytest.raises(GutError): rt.protocols.resolve("missing")
    out = rt.orchestrator.run([OrchestrationStep("a", lambda c: 2), OrchestrationStep("b", lambda c: c["a"] * 3)])
    assert out["b"] == 6
    rt.stop()
    assert rt.lifecycle.state == LifecycleState.STOPPED
