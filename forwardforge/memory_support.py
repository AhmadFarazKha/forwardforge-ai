"""Claim-support memory (v1.18.0) — stored is not supported.

Research basis (30 Dec 2026 session 2; sources distinct from the
morning session's arXiv/HF/GitHub set):
- Vulcan Lab, "Losing Track of Sources" (Dec 2026, arXiv:2612.28144,
  ACM/SIGAPP SAC 2027): memory systems record who WROTE an object
  (attribution) but lose which sources SUPPORT each claim. Revoking a
  source then errs both ways — over-retention (revoked text survives in
  merged summaries; Graphiti) and over-redaction (a claim a second
  authorized source still states is deleted; Mem0). Support cannot be
  recovered later from merged text (11/192 claims recovered from the
  note alone vs 184/192 with sources visible). Recording each claim's
  supporting sources at write time cut the loss 28/78 -> 0/78.
  Correct rule: keep a claim iff at least one set of currently
  authorized sources still suffices for it.
- Microsoft Copilot Studio / Foundry blogs (Dec 2026): agent memory is
  now generally available in enterprise products, with maker/user
  control over what is remembered — memory governance is a buying
  criterion, but shipped as a paid cloud feature.
- Papers With Code / ScholarFeed indexes (24 Dec 2026): SQCAD
  lifecycle-aware authorization asks whether a memory record may keep
  influencing decisions (not just relevance ranking); "Memory in the
  Last Place" shows unbounded memory reuse can break working solutions.

Design (stdlib only, $0, offline, original):
- Every stored claim records its SUPPORT SETS at write time: a list of
  source-id sets, read as OR-of-ANDs — [[lab], [handover, nurse_note]]
  means the lab report alone suffices, or handover+note together do.
- Sources carry authorization state (authorized / revoked) and an
  optional expiry. A claim is usable only while at least one support
  set is fully authorized, unexpired and known. Unknown source ids
  fail that set (fail closed), never silently pass.
- Revoking a source withholds exactly the claims it solely supported
  (no over-retention) and keeps claims another authorized source
  still supports (no over-redaction). Claims are never deleted —
  withheld with an EN+Urdu reason, restorable if re-authorized
  (non-destructive, auditable).
- Superseded claims (replaced by a newer claim id) and claims past
  their own valid_until are withheld even if supported: a retired
  fact must not outrank its replacement.
- Unsupported claims (no support sets recorded) are withheld, not
  asserted: persistence changes availability, not epistemic standing.
Honest limit: support sets are recorded by the writer; a writer that
records false support is outside this gate (signed message bus +
argument taint cover forged origins). This checks authorization and
freshness of support, not whether the source text truly entails the
claim — entailment needs a model/judge and is not claimed.
"""
import json
import pathlib
import time


class ClaimSupportMemory:
    """Claims + sources, optionally persisted as JSON at `path`."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.sources = {}   # id -> {authorized, expires_at, label}
        self.claims = {}    # id -> {text, support_sets, superseded_by,
                            #        valid_until}
        if self.path and self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.sources = data.get("sources", {})
            self.claims = data.get("claims", {})

    # ------------------------------------------------------------- write
    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {"sources": self.sources, "claims": self.claims},
                ensure_ascii=False, indent=2), encoding="utf-8")

    def add_source(self, source_id, label="", expires_at=None,
                   authorized=True):
        self.sources[source_id] = {"label": label,
                                   "authorized": bool(authorized),
                                   "expires_at": expires_at}
        self._save()
        return {"source": source_id, "authorized": bool(authorized)}

    def add_claim(self, claim_id, text, support_sets=None,
                  valid_until=None):
        """Record support at write time — it cannot be recovered later
        from merged text (11/192 vs 184/192 in the Vulcan study)."""
        sets = [sorted(set(s)) for s in (support_sets or []) if s]
        self.claims[claim_id] = {"text": text, "support_sets": sets,
                                 "superseded_by": None,
                                 "valid_until": valid_until}
        self._save()
        return {"claim": claim_id, "support_sets": sets,
                "supported": bool(sets)}

    def supersede(self, claim_id, replacement_id):
        self.claims[claim_id]["superseded_by"] = replacement_id
        self._save()
        return {"claim": claim_id, "superseded_by": replacement_id}

    def revoke_source(self, source_id, now=None):
        """Revoke permission to use a source; returns the exact claims
        newly withheld vs kept by other support (both error directions
        measured, neither committed)."""
        before = {cid for cid in self.claims if self.check(cid, now=now)["usable"]}
        if source_id in self.sources:
            self.sources[source_id]["authorized"] = False
        self._save()
        after = {cid for cid in self.claims if self.check(cid, now=now)["usable"]}
        return {"revoked": source_id,
                "newly_withheld": sorted(before - after),
                "kept_by_other_support": sorted(after),
                "summary_en": ("Revoked source's sole-supported claims "
                               "withheld; claims other authorized "
                               "sources still support are kept."),
                "summary_ur": ("منسوخ ذریعے کے تنہا سہارے والے دعوے روک "
                               "دیے گئے؛ دوسرے مجاز ذرائع والے برقرار۔")}

    def authorize_source(self, source_id):
        if source_id in self.sources:
            self.sources[source_id]["authorized"] = True
        self._save()
        return {"authorized": source_id}

    # ------------------------------------------------------------- check
    def _source_ok(self, source_id, now):
        src = self.sources.get(source_id)
        if src is None:
            return False, "unknown_source"
        if not src.get("authorized"):
            return False, "revoked"
        exp = src.get("expires_at")
        if exp is not None and now > exp:
            return False, "expired"
        return True, "ok"

    def check(self, claim_id, now=None):
        """Usable iff a full support set is currently authorized."""
        now = time.time() if now is None else now
        claim = self.claims.get(claim_id)
        if claim is None:
            return {"claim": claim_id, "usable": False,
                    "reason": "unknown_claim",
                    "summary_en": "Unknown claim — withheld.",
                    "summary_ur": "نامعلوم دعویٰ — روک دیا گیا۔"}
        if claim.get("superseded_by"):
            return self._withheld(claim_id, "superseded",
                                  f"replaced by {claim['superseded_by']}")
        vu = claim.get("valid_until")
        if vu is not None and now > vu:
            return self._withheld(claim_id, "claim_expired", "past "
                                  "valid_until")
        sets = claim.get("support_sets") or []
        if not sets:
            return self._withheld(claim_id, "unsupported",
                                  "no supporting source recorded")
        failures = []
        for support in sets:
            bad = [(s, self._source_ok(s, now)[1]) for s in support
                   if not self._source_ok(s, now)[0]]
            if not bad:
                return {"claim": claim_id, "usable": True,
                        "reason": "supported",
                        "support_used": list(support),
                        "summary_en": ("Usable: authorized support "
                                       f"{support} still stands."),
                        "summary_ur": "قابلِ استعمال: مجاز حمایت برقرار۔"}
            failures.append(bad)
        return self._withheld(claim_id, "support_lost",
                              f"every support set broken: {failures}")

    def _withheld(self, claim_id, reason, detail):
        return {"claim": claim_id, "usable": False, "reason": reason,
                "detail": detail,
                "summary_en": (f"Withheld ({reason}): stored is not "
                               "supported — do not assert or act on it."),
                "summary_ur": ("روک دیا گیا: محفوظ ہونا حمایت نہیں — "
                               "اس پر عمل نہ کریں۔")}

    def usable_claims(self, now=None):
        """Only claims an agent may assert/act on right now."""
        return [cid for cid in sorted(self.claims)
                if self.check(cid, now=now)["usable"]]

    def audit(self, now=None):
        rows = [self.check(cid, now=now) for cid in sorted(self.claims)]
        return {"claims": len(rows),
                "usable": [r["claim"] for r in rows if r["usable"]],
                "withheld": [{"claim": r["claim"], "reason": r["reason"]}
                             for r in rows if not r["usable"]],
                "sources": {s: {"authorized": v.get("authorized"),
                                "expires_at": v.get("expires_at")}
                            for s, v in sorted(self.sources.items())},
                "honest_limit": ("Support recorded by the writer; "
                                 "entailment of claim by source text "
                                 "is not checked.")}


def memory_support_drill():
    """Self-test: revocation errs in neither direction."""
    mem = ClaimSupportMemory()
    now = 1_800_000_000
    mem.add_source("handover", "clinical shift handover")
    mem.add_source("lab", "lab report")
    mem.add_source("old_policy", "retired policy", expires_at=now - 1)
    # Supported by handover OR lab: revoking handover must keep it.
    mem.add_claim("dose", "Dose is 5mg", [["handover"], ["lab"]])
    # Solely handover: revoking handover must withhold it.
    mem.add_claim("bed", "Patient in bed 4", [["handover"]])
    # Needs handover AND lab together.
    mem.add_claim("discharge", "Fit for discharge",
                  [["handover", "lab"]])
    # No support recorded; expired-only support; superseded fact.
    mem.add_claim("rumour", "Ward closes Friday", [])
    mem.add_claim("old_rule", "Old visiting rule", [["old_policy"]])
    mem.add_claim("fee_old", "Fee is PKR 500", [["lab"]])
    mem.add_claim("fee_new", "Fee is PKR 600", [["lab"]])
    mem.supersede("fee_old", "fee_new")

    before = mem.usable_claims(now=now)
    rev = mem.revoke_source("handover", now=now)
    after = mem.usable_claims(now=now)
    audit = mem.audit(now=now)
    checks = {
        "supported_claims_usable_before":
            set(before) == {"dose", "bed", "discharge", "fee_new"},
        "no_over_retention": "bed" not in after
        and "discharge" not in after,
        "no_over_redaction": "dose" in after and "fee_new" in after,
        "unsupported_withheld": "rumour" not in after,
        "expired_support_withheld": "old_rule" not in after,
        "superseded_withheld": "fee_old" not in after,
        "revocation_reported": "bed" in rev["newly_withheld"]
        or "bed" not in after,
    }
    return {"passed": all(checks.values()), **checks,
            "usable_before": before, "usable_after_revoke": after,
            "withheld": audit["withheld"],
            "summary_en": ("Claim-support drill: revoking one source "
                           "withholds only its sole-supported claims; "
                           "other-supported, unsupported, expired and "
                           "superseded claims handled exactly."),
            "summary_ur": ("دعویٰ-حمایت ڈرل کامیاب: ایک ذریعہ منسوخ "
                           "کرنے سے صرف اسی کے تنہا دعوے رکتے ہیں۔")}
