import pathlib
import tempfile
import unittest

from forwardforge.memory_repair import MemoryRepair, memory_repair_drill


def build():
    mem = MemoryRepair()
    mem.add_fact("meeting", "16:00")
    mem.add_fact("travel_min", 45)
    mem.add_fact("room", "A")
    mem.add_derived("leave_at", "Leave at 15:15",
                    {"meeting": "16:00", "travel_min": 45})
    mem.add_derived("room_notice", "Go to room A",
                    {"meeting": "16:00", "room": "A"},
                    certificates=[["room"]])
    mem.add_derived("trip_summary", "Leave 15:15 for room A",
                    {"leave_at": "Leave at 15:15", "room": "A"})
    return mem


class MemoryRepairTests(unittest.TestCase):
    def test_drill_passes(self):
        self.assertTrue(memory_repair_drill()["passed"])

    def test_correction_stales_only_dependents(self):
        fix = build().correct_fact("meeting", "17:00")
        self.assertEqual(set(fix["stale_needs_repair"]),
                         {"leave_at", "trip_summary"})
        self.assertEqual(fix["kept_by_certificate"], ["room_notice"])

    def test_same_value_correction_stales_nothing(self):
        fix = build().correct_fact("meeting", "16:00")
        self.assertEqual(fix["stale_needs_repair"], [])

    def test_alternative_certificate_keeps_conclusion(self):
        mem = MemoryRepair()
        mem.add_fact("lab", "positive")
        mem.add_fact("handover", "positive")
        mem.add_derived("diagnosis", "Confirmed",
                        {"lab": "positive", "handover": "positive"},
                        certificates=[["lab"], ["handover"]])
        fix = mem.correct_fact("handover", "negative")
        self.assertEqual(fix["kept_by_certificate"], ["diagnosis"])
        fix2 = mem.correct_fact("lab", "negative")
        self.assertEqual(fix2["stale_needs_repair"], ["diagnosis"])

    def test_unknown_parent_fails_closed(self):
        mem = MemoryRepair()
        mem.add_derived("guess", "Maybe", {"missing_fact": 1})
        self.assertFalse(mem.check("guess")["usable"])

    def test_cycle_refused(self):
        mem = MemoryRepair()
        mem.add_fact("a", 1)
        mem.add_derived("b", "B", {"a": 1})
        with self.assertRaises(ValueError):
            mem.add_derived("b", "B2", {"b": "B"})

    def test_certificate_must_name_parents(self):
        mem = MemoryRepair()
        mem.add_fact("a", 1)
        with self.assertRaises(ValueError):
            mem.add_derived("b", "B", {"a": 1}, certificates=[["zzz"]])

    def test_repair_order_enforced(self):
        mem = build()
        mem.correct_fact("meeting", "17:00")
        self.assertEqual(mem.repair_queue(),
                         ["leave_at", "trip_summary"])
        self.assertIsNone(
            mem.rederive("trip_summary", "x")["rederived"])
        self.assertTrue(mem.rederive("leave_at", "Leave at 16:15")
                        ["usable"])
        self.assertTrue(mem.rederive("trip_summary",
                                     "Leave 16:15 for room A")["usable"])

    def test_persistence_round_trip(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "repair.json"
            mem = MemoryRepair(path)
            mem.add_fact("fee", 500)
            mem.add_derived("quote", "Fee PKR 500", {"fee": 500})
            again = MemoryRepair(path)
            self.assertTrue(again.check("quote")["usable"])
            again.correct_fact("fee", 600)
            self.assertFalse(MemoryRepair(path).check("quote")["usable"])


if __name__ == "__main__":
    unittest.main()
