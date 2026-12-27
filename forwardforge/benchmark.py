"""Efficiency proof: free-mode local benchmark — time, memory, network.
Free mode must make ZERO network calls and cost $0."""
import os, resource, socket, tempfile, time, tracemalloc

def run_benchmark():
    os.environ.setdefault("FORWARDFORGE_FREE", "1")
    calls = {"network": 0}
    real_connect = socket.socket.connect
    def guarded(self, *a, **k):
        calls["network"] += 1
        raise OSError("network blocked in free-mode benchmark")
    socket.socket.connect = guarded
    try:
        from .orchestrator import ForwardForge
        tracemalloc.start(); t0 = time.perf_counter()
        with tempfile.TemporaryDirectory() as home:
            ff = ForwardForge(home)
            rid, _ = ff.submit("Build a clinic appointment reminder tool")
            status = ff.run(rid, approve_risky=True)
        elapsed = time.perf_counter() - t0
        _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    finally:
        socket.socket.connect = real_connect
    return {"mode": "free-local", "cost_usd": 0.0,
            "network_calls": calls["network"],
            "elapsed_s": round(elapsed, 2),
            "peak_memory_mb": round(peak / 1048576, 1),
            "rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
            "run_status": status["status"],
            "tasks_done": sum(1 for t in status["tasks"] if t["status"] == "done"),
            "tasks_total": len(status["tasks"])}
