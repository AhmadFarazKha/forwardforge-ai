import sys, pathlib, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from forwardforge.bestspec import (MemoryStore, deep_research_brief,
                                   connector_gallery, vision_loop_demo)

class BestSpec(unittest.TestCase):
    def test_memory_rules_add_forget_context(self):
        with tempfile.TemporaryDirectory() as d:
            m = MemoryStore(d)
            m.add_rule("Never publish without approval")
            m.add_rule("Reply summary first")
            m.add_rule("Never publish without approval")  # dedup
            assert len(m.rules()) == 2
            assert "summary first" in m.planner_context()
            m.forget_rule("Reply summary first")
            assert m.rules() == ["Never publish without approval"]
            m2 = MemoryStore(d)  # persists on disk
            assert m2.rules() == ["Never publish without approval"]

    def test_memory_facts(self):
        with tempfile.TemporaryDirectory() as d:
            m = MemoryStore(d)
            m.add_fact("language", "Urdu/English")
            m.add_fact("language", "Urdu first")
            assert len(m.facts()) == 1 and m.facts()[0]["value"] == "Urdu first"

    def test_deep_research_brief(self):
        b = deep_research_brief("Best agent platforms", language="ur")
        assert b["mode"] == "deep-research" and len(b["steps"]) == 6
        assert "official documentation" in b["source_checklist"]
        assert "No fake citations" in b["free_mode_note"]

    def test_connector_gallery_honest_status(self):
        g = {c["name"]: c for c in connector_gallery()}
        assert g["GitHub"]["status"] == "real"
        assert "roadmap" in g["Browser accounts (LinkedIn/Fiverr/Upwork/TikTok)"]["status"]
        assert g["Muse (Meta)"]["status"] == "reserved slot"
        assert all(c["policy"] for c in g.values())

    def test_vision_loop_demo_detects_shift(self):
        r = vision_loop_demo()
        assert r["synthetic"] is True
        assert r["detected_before"]["button"] is not None
        assert r["layout_shift"]["shift_px"] == 32
        assert "re-verify" in r["verdict"]
