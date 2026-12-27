"""Multi-provider collaboration tests — mocked HTTP, no real keys/network."""
import json, pathlib, tempfile, unittest
from forwardforge.providers import (get_provider, provider_status, chat_with_fallback)
from forwardforge.registry import AgentRegistry, AgentSpec, default_tools
from forwardforge.planner import plan, validate_plan
from forwardforge.orchestrator import ForwardForge

def fake_openai(url, payload, headers=None):
    assert headers["Authorization"] == "Bearer test-key"
    return {"choices": [{"message": {"content": "openai reply"}}]}
def fake_gemini(url, payload, headers=None):
    assert "key=" not in url  # key must travel in a header, never the URL
    assert headers["x-goog-api-key"] == "test-key"
    return {"candidates": [{"content": {"parts": [{"text": "gemini reply"}]}}]}
def fake_anthropic(url, payload, headers=None):
    assert headers["x-api-key"] == "test-key"
    return {"content": [{"text": "anthropic reply"}]}
def fake_ollama(url, payload, headers=None):
    return {"message": {"content": "ollama reply"}}
def boom(url, payload, headers=None):
    raise OSError("network down")

class TestProviders(unittest.TestCase):
    def test_adapter_selection_and_mocked_chat(self):
        cases = [("openai", {"OPENAI_API_KEY": "test-key", "FORWARDFORGE_FREE": "0"}, fake_openai, "openai reply"),
                 ("gemini", {"GEMINI_API_KEY": "test-key", "FORWARDFORGE_FREE": "0"}, fake_gemini, "gemini reply"),
                 ("google", {"GOOGLE_API_KEY": "test-key", "FORWARDFORGE_FREE": "0"}, fake_gemini, "gemini reply"),
                 ("anthropic", {"ANTHROPIC_API_KEY": "test-key", "FORWARDFORGE_FREE": "0"}, fake_anthropic, "anthropic reply"),
                 ("ollama", {}, fake_ollama, "ollama reply")]
        for name, env, fake, expect in cases:
            r = chat_with_fallback("hi", provider=name, env=env, http_post=fake)
            self.assertEqual(r.text, expect); self.assertFalse(r.fallback)
    def test_fallback_no_key(self):
        r = chat_with_fallback("hi", provider="openai", env={"FORWARDFORGE_FREE": "0"}, http_post=boom)
        self.assertTrue(r.fallback); self.assertEqual(r.provider, "local")
        self.assertIn("not configured", r.note)
    def test_fallback_network_down(self):
        r = chat_with_fallback("hi", provider="ollama", env={}, http_post=boom)
        self.assertTrue(r.fallback); self.assertIn("unavailable", r.note)
    def test_muse_reserved_slot_falls_back_honestly(self):
        self.assertFalse(get_provider("muse").available())
        r = chat_with_fallback("hi", provider="muse", env={})
        self.assertTrue(r.fallback)
    def test_provider_status_honest(self):
        st = {p["provider"]: p for p in provider_status(env={})}
        self.assertTrue(st["local"]["available"])
        self.assertFalse(st["openai"]["available"])
        self.assertFalse(st["muse"]["available"])
        self.assertIn("reserved", st["muse"]["note"])

class TestRegistry(unittest.TestCase):
    def test_register_and_assign_custom_agent(self):
        reg = AgentRegistry()
        reg.register(AgentSpec("GPT-Coder", "Coder", "openai",
                               tools=["filesystem"], capabilities=["code", "chat"]))
        nodes = plan("Build a clinic appointment reminder tool")
        assignments = reg.assign(nodes)
        self.assertEqual(assignments["core"], "GPT-Coder")
        self.assertEqual(assignments["ui"], "GPT-Coder")
        self.assertTrue(validate_plan(nodes, allowed_agents=set(reg.agents))["valid"])
    def test_config_file_agents(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = pathlib.Path(d) / "agents.json"
            cfg.write_text(json.dumps({"agents": [
                {"name": "Gemini-Researcher", "role": "Researcher", "provider": "gemini",
                 "tools": ["web_search"], "capabilities": ["research", "chat"]}]}))
            reg = AgentRegistry.from_config(cfg)
            nodes = plan("Build a tool"); reg.assign(nodes)
            self.assertEqual(nodes[0].agent, "Gemini-Researcher")
    def test_tools_registry_mcp_ready_stub(self):
        tools = default_tools()
        names = [t["name"] for t in tools.list_tools()]
        self.assertIn("vision_diff", names)
        self.assertEqual(tools.call("vision_diff")["status"], "stub")
        tools.register("echo", "Echo", handler=lambda text="": text)
        self.assertEqual(tools.call("echo", text="salam")["result"], "salam")

class TestMessageBus(unittest.TestCase):
    def test_agents_exchange_messages_during_run(self):
        with tempfile.TemporaryDirectory() as d:
            ff = ForwardForge(pathlib.Path(d) / "home")
            ff.registry.register(AgentSpec("GPT-Coder", "Coder", "openai",
                                           capabilities=["code", "chat"]))
            rid, _ = ff.submit("Build a clinic appointment reminder tool")
            st = ff.run(rid, approve_risky=True)
            self.assertEqual(st["status"], "completed")
            msgs = st["messages"]
            kinds = [m["kind"] for m in msgs]
            self.assertIn("plan", kinds); self.assertIn("started", kinds)
            self.assertIn("handoff", kinds)
            self.assertTrue(any(m["sender"] == "GPT-Coder" for m in msgs))
            self.assertTrue(any("via openai" in m["body"] for m in msgs))

if __name__ == "__main__":
    unittest.main()
