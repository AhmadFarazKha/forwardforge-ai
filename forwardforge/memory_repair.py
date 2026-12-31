"""Stale-descendant memory repair (v1.19.0) — a corrected fact must
retire the conclusions built on it, and only those.

Research basis (30 Dec 2026 session 3; sources distinct from today's
session 1 arXiv/HF/GitHub and session 2 Vulcan/Microsoft/Papers With
Code sets):
- Agentic Standard Model Insight, "Saved conclusions outlive the
  facts behind them" (6 Dec 2026, weighing 3 independent groups):
  leaving a stale derived conclusion in memory after its source fact
  was corrected cut accuracy 0.996 -> 0.907 (Tsinghua lifecycle
  tests) and 0.921 -> 0.553 on chained lookups; recording which facts
  each conclusion used repaired most damage, needing 44-57% fewer
  re-derivations at depth. All three studies tell the system when a
  fact changed — change DETECTION is untested, so this gate is
  honest: it acts on corrections it is told about.
- Chae et al. via independent indexes (arXiv:2611.35443): structural
  descendants != stale state. A *certificate* — a subset of parent
  values sufficient to force the stored conclusion — explains when
  edges can be omitted: material-support provenance reached 95-100%
  of stale state covering only ~half of structural descendants.
- Sourso / PaperPeel indexes of Xu et al. (arXiv:2612.12564, 8 Dec):
  full cascade invalidation removes useful notes along with planted
  claims; targeted invalidation trades collateral loss against
  residual stale claims. Certificate sets are the targeted middle.

Design (stdlib only, $0, offline, original):
- Facts carry a current value + version. A derived conclusion records
  the parent values it was derived from AND its certificate sets
  (OR-of-ANDs, same shape as v1.18.0 support sets): [[room]] means
  the room value alone forces this conclusion, even if it also
  consulted the meeting time. No certificate recorded = the full
  parent set is the certificate (conservative structural lineage).
- A conclusion is usable iff at least one certificate set is fully
  intact: every parent in the set still holds the recorded value
  AND is itself current (transitive — a stale parent poisons the
  set). Unknown parents fail closed. Cycles refused at write time.
- correct_fact() reports exactly three buckets: structural
  descendants, stale (needs repair), and kept-by-certificate —
  neither blanket cascade nor silent staleness.
- repair_queue() lists stale conclusions parents-before-children;
  rederive() refuses to repair a child before its stale parent, and
  re-records current parent values. Nothing is deleted.
Honest limit: certificates and parent values are writer-recorded;
a writer that records a false certificate is outside this gate, and
the system must be told a fact changed (detection is not claimed).
"""
import json
import pathlib


class MemoryRepair:
    """Facts + derived conclusions, optionally persisted as JSON."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.facts = {}    # id -> {value, version}
        self.derived = {}  # id -> {text, parents:{id:value},
                           #        certificates:[[id,...]], version}
        if self.path and self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.facts = data.get("facts", {})
            self.derived = data.get("derived", {})

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {"facts": self.facts, "derived": self.derived},
                ensure_ascii=False, indent=2), encoding="utf-8")

    # ------------------------------------------------------------- write
    def add_fact(self, fact_id, value):
        old = self.facts.get(fact_id)
        self.facts[fact_id] = {"value": value,
                               "version": (old["version"] + 1) if old else 1}
        self._save()
        return {"fact": fact_id, "value": value,
                "version": self.facts[fact_id]["version"]}

    def _would_cycle(self, node_id, parents):
        seen, stack = set(), list(parents)
        while stack:
            cur = stack.pop()
            if cur == node_id:
                return True
            if cur in seen:
                continue
            seen.add(cur)
            node = self.derived.get(cur)
            if node:
                stack.extend(node["parents"])
        return False

    def add_derived(self, node_id, text, parents, certificates=None):
        """parents: {parent_id: value_at_derivation}. certificates:
        OR-of-AND parent-id sets sufficient to force the conclusion;
        defaults to the full parent set (structural lineage)."""
        parents = dict(parents or {})
        if not parents:
            raise ValueError("derived conclusion needs at least one parent")
        if self._would_cycle(node_id, parents):
            raise ValueError(f"cycle: {node_id} would depend on itself")
        certs = ([sorted(set(c)) for c in certificates if c]
                 if certificates else [sorted(parents)])
        for cert in certs:
            unknown = [p for p in cert if p not in parents]
            if unknown:
                raise ValueError(
                    f"certificate names non-parents: {unknown}")
        old = self.derived.get(node_id)
        self.derived[node_id] = {
            "text": text, "parents": parents, "certificates": certs,
            "version": (old["version"] + 1) if old else 1}
        self._save()
        return {"derived": node_id, "certificates": certs}

    # ------------------------------------------------------------- check
    def _parent_current_value(self, parent_id):
        if parent_id in self.facts:
            return True, self.facts[parent_id]["value"]
        if parent_id in self.derived:
            # A derived parent's "value" is its text, current only
            # while the parent itself is not stale.
            if self.check(parent_id)["usable"]:
                return True, self.derived[parent_id]["text"]
            return False, None
        return False, None

    def check(self, node_id):
        node = self.derived.get(node_id)
        if node is None:
            return {"node": node_id, "usable": False,
                    "reason": "unknown_node",
                    "summary_en": "Unknown conclusion — withheld.",
                    "summary_ur": "نامعلوم نتیجہ — روک دیا گیا۔"}
        broken = []
        for cert in node["certificates"]:
            bad = []
            for parent in cert:
                known, current = self._parent_current_value(parent)
                if not known:
                    bad.append((parent, "unknown_or_stale_parent"))
                elif current != node["parents"][parent]:
                    bad.append((parent, "value_changed"))
            if not bad:
                return {"node": node_id, "usable": True,
                        "reason": "certificate_intact",
                        "certificate_used": list(cert),
                        "summary_en": ("Usable: certificate "
                                       f"{cert} still forces it."),
                        "summary_ur": "قابلِ استعمال: ثبوت برقرار۔"}
            broken.append(bad)
        return {"node": node_id, "usable": False, "reason": "stale",
                "broken_certificates": broken,
                "summary_en": ("Stale: a fact behind this conclusion "
                               "changed — re-derive before use."),
                "summary_ur": ("پرانا نتیجہ: بنیادی حقیقت بدل گئی — "
                               "استعمال سے پہلے دوبارہ اخذ کریں۔")}

    def descendants(self, fact_id):
        """All structural descendants (transitive), sorted."""
        children = {}
        for nid, node in self.derived.items():
            for parent in node["parents"]:
                children.setdefault(parent, []).append(nid)
        seen, stack = set(), list(children.get(fact_id, []))
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(children.get(cur, []))
        return sorted(seen)

    def correct_fact(self, fact_id, new_value):
        """Apply a correction; report stale vs kept-by-certificate."""
        before = {n: self.check(n)["usable"] for n in self.derived}
        self.add_fact(fact_id, new_value)
        desc = self.descendants(fact_id)
        stale = [n for n in desc if not self.check(n)["usable"]]
        kept = [n for n in desc if self.check(n)["usable"]]
        return {"fact": fact_id, "new_value": new_value,
                "structural_descendants": desc,
                "stale_needs_repair": stale,
                "kept_by_certificate": kept,
                "newly_stale": sorted(
                    n for n in stale if before.get(n)),
                "summary_en": (f"{len(stale)} conclusion(s) stale, "
                               f"{len(kept)} kept by certificate — "
                               "no blanket cascade."),
                "summary_ur": (f"{len(stale)} نتائج پرانے، {len(kept)} "
                               "ثبوت کی بنیاد پر برقرار۔")}

    def _depth(self, node_id, seen=None):
        seen = seen or set()
        if node_id in seen or node_id not in self.derived:
            return 0
        seen.add(node_id)
        return 1 + max((self._depth(p, seen)
                        for p in self.derived[node_id]["parents"]),
                       default=0)

    def repair_queue(self):
        """Stale conclusions, parents before children."""
        stale = [n for n in self.derived if not self.check(n)["usable"]]
        return sorted(stale, key=lambda n: (self._depth(n), n))

    def rederive(self, node_id, new_text):
        """Re-derive from current parents; stale parents first."""
        node = self.derived.get(node_id)
        if node is None:
            raise ValueError(f"unknown node: {node_id}")
        stale_parents = [p for p in node["parents"]
                         if p in self.derived
                         and not self.check(p)["usable"]]
        if stale_parents:
            return {"rederived": None, "blocked_by_stale_parents":
                    sorted(stale_parents),
                    "summary_en": ("Repair parents first: "
                                   f"{sorted(stale_parents)}."),
                    "summary_ur": "پہلے بنیادی نتائج درست کریں۔"}
        parents = {}
        for parent in node["parents"]:
            known, current = self._parent_current_value(parent)
            if not known:
                return {"rederived": None,
                        "blocked_by_stale_parents": [parent],
                        "summary_en": f"Parent {parent} unknown/stale.",
                        "summary_ur": "بنیادی نتیجہ نامعلوم یا پرانا۔"}
            parents[parent] = current
        self.add_derived(node_id, new_text, parents,
                         certificates=node["certificates"])
        return {"rederived": node_id, "text": new_text,
                "usable": self.check(node_id)["usable"]}

    def audit(self):
        rows = [self.check(n) for n in sorted(self.derived)]
        return {"facts": {f: v["value"] for f, v in
                          sorted(self.facts.items())},
                "usable": [r["node"] for r in rows if r["usable"]],
                "stale": [r["node"] for r in rows if not r["usable"]],
                "repair_queue": self.repair_queue(),
                "honest_limit": ("Certificates writer-recorded; fact-"
                                 "change detection not claimed — the "
                                 "system must be told of corrections.")}


def memory_repair_drill():
    """Self-test: correction retires exactly the stale conclusions."""
    mem = MemoryRepair()
    mem.add_fact("meeting", "16:00")
    mem.add_fact("travel_min", 45)
    mem.add_fact("room", "A")
    mem.add_derived("leave_at", "Leave at 15:15",
                    {"meeting": "16:00", "travel_min": 45})
    # Consulted meeting too, but the room value alone forces it.
    mem.add_derived("room_notice", "Go to room A",
                    {"meeting": "16:00", "room": "A"},
                    certificates=[["room"]])
    mem.add_derived("trip_summary", "Leave 15:15 for room A",
                    {"leave_at": "Leave at 15:15", "room": "A"})
    before = mem.audit()["usable"]
    fix = mem.correct_fact("meeting", "17:00")
    queue = mem.repair_queue()
    child_first = mem.rederive("trip_summary", "Leave 16:15 for room A")
    parent = mem.rederive("leave_at", "Leave at 16:15")
    child = mem.rederive("trip_summary", "Leave 16:15 for room A")
    after = mem.audit()
    checks = {
        "all_usable_before": set(before) == {
            "leave_at", "room_notice", "trip_summary"},
        "stale_exact": set(fix["stale_needs_repair"]) == {
            "leave_at", "trip_summary"},
        "kept_by_certificate": fix["kept_by_certificate"] == ["room_notice"],
        "queue_parents_first": queue == ["leave_at", "trip_summary"],
        "child_repair_blocked_first":
            child_first["rederived"] is None
            and child_first["blocked_by_stale_parents"] == ["leave_at"],
        "repaired_in_order": bool(parent["usable"] and child["usable"]),
        "all_usable_after": set(after["usable"]) == {
            "leave_at", "room_notice", "trip_summary"},
    }
    return {"passed": all(checks.values()), **checks,
            "correction": fix, "repair_queue": queue,
            "summary_en": ("Memory-repair drill: correcting the meeting "
                           "time stales exactly its dependent "
                           "conclusions, keeps the certificate-covered "
                           "one, and repairs parents before children."),
            "summary_ur": ("یادداشت-مرمت ڈرل کامیاب: تصحیح سے صرف "
                           "متعلقہ نتائج پرانے ہوئے۔")}
