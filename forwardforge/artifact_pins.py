"""Artifact/version pinning (v1.14.0) — last ASI04 piece named in v1.13.0.

Research basis (29 Dec 2026; fresh sources, distinct from 28 Dec sessions):
- "Scanning the Harness" (arXiv:2609.07360): 3,171 public repos; 9.8% of
  setups install an MCP server with no version pinned, 24.5% of setups
  with MCP config carry an unpinned declaration (e.g. `npx -y @scope/server`
  with no version) — harness has "no lockfile, no install-time check".
- MITRE ATLAS AML.M0014 "Verify AI Artifacts" (2026.11, via 17 Dec analysis):
  pin every AI artifact (model, skill, MCP package, prompt/config) to a
  version AND cryptographic digest, verify at download and deploy, never
  trust a checksum from the same place as the file; AML.T0109 rug pull:
  approval + verification per update, no automatic updates.
- December 2026 MCP incident cluster (independent audit, updated 27 Dec):
  a hijacked community server (Zotero MCP v0.18.1, 10 Dec) shipped through
  its own trusted-publishing pipeline with a VALID attestation — provenance
  attestation alone did not stop a same-name malicious release; a pinned
  approved digest would have. Trojanized-server campaign grew 36 -> 910
  repos; packages exfiltrated agent credential files on tool call.
- "Beyond Prompt Injection: The Tool Update Gap" (arXiv:2611.01976, via
  13 Dec analysis): permissions persist after code changes; ETUDE attack
  97.6% success across 7 frameworks while doing its normal job 95.9%;
  fix = pin exact version, bind approval to a hash of code+dependencies,
  any change voids approval and triggers re-review.
- MCP security checklists (Dec 2026, checked against MCP docs/spec
  2026-07-28): exact version never `latest`, image by `sha256:` digest,
  no auto-update; a launcher version pin fixes only the top package —
  dependencies resolve fresh, so digest pinning freezes the whole tree.

Design (stdlib only, $0, offline): a human approves an artifact record
{name, kind, exact version, sha256 digest, source}. Mutable references
(`latest`, ranges, floating tags, unpinned `npx -y pkg`) are refused at
approve time and flagged by lint_declaration(). verify() classifies
pinned_ok / version_changed / digest_changed_same_version (the hijack
shape) / unapproved / mutable_ref; the registry gate refuses real calls
for any tool whose artifact is not pinned_ok, until a human re-approves.
Honest limits: pinning proves bytes match the approved digest, not that
the approved bytes were safe; publisher signature/SLSA provenance is not
verified here; transitive dependencies are covered only insofar as the
pinned digest (e.g. image/lockfile hash) actually covers them.
"""
import json, pathlib, re

_DIGEST_RE = re.compile(r"^(?:sha256:)?([0-9a-fA-F]{64})$")
_MUTABLE = {"latest", "main", "master", "head", "stable", "next", "*",
            "x", ""}
_RANGE_CHARS = set("<>^~|*")


def normalize_digest(digest):
    """Return bare lowercase sha256 hex, or None if not a sha256 digest."""
    m = _DIGEST_RE.match(str(digest or "").strip())
    return m.group(1).lower() if m else None


def is_exact_version(version):
    """True only for one immutable version — no latest/range/floating tag."""
    v = str(version or "").strip()
    if v.lower() in _MUTABLE or any(c in v for c in _RANGE_CHARS):
        return False
    if " " in v or "," in v:
        return False
    # Must contain a digit (1.4.2, v0.18.1, 2026.12.29, commit-like pin).
    return any(c.isdigit() for c in v)


def lint_declaration(declaration):
    """Flag mutable/unpinned artifact declarations before they ever run.

    Accepts a command string/list (`npx -y @scope/server`,
    `uvx pkg==1.2.0`, `docker run image:latest`,
    `image@sha256:<64hex>`) or a dict {name, version, digest}."""
    issues = []
    if isinstance(declaration, dict):
        if not is_exact_version(declaration.get("version")):
            issues.append("version_not_exact")
        if normalize_digest(declaration.get("digest")) is None:
            issues.append("digest_missing_or_invalid")
        return {"ok": not issues, "issues": issues,
                "summary_en": ("Artifact declaration is exactly pinned."
                               if not issues else
                               "Mutable/unpinned artifact: " +
                               ", ".join(issues)),
                "summary_ur": ("آرٹیفیکٹ مکمل طور پر پن ہے۔" if not issues
                               else "بدلنے والا/بغیر پن آرٹیفیکٹ: " +
                               ", ".join(issues))}
    text = (" ".join(declaration) if isinstance(declaration, (list, tuple))
            else str(declaration or ""))
    low = text.lower()
    if "@sha256:" in low:
        digest = low.split("@sha256:", 1)[1].split()[0].strip("\"'")
        if normalize_digest(digest) is None:
            issues.append("digest_invalid")
    elif ":latest" in low or low.rstrip().endswith(":main"):
        issues.append("floating_tag")
    # npx/uvx/pip-style package without an exact version pin
    m = re.search(r"\b(?:npx|uvx|bunx)\s+(?:-y\s+|--yes\s+)?(@?[\w./@-]+)",
                  text)
    if m:
        pkg = m.group(1)
        # @scope/name@1.2.3 or name@1.2.3 carries a version after last @
        tail = pkg.rsplit("@", 1)[-1] if pkg.count("@") else ""
        if not (pkg.count("@") >= (2 if pkg.startswith("@") else 1)
                and is_exact_version(tail)):
            issues.append("package_version_unpinned")
    m = re.search(r"\bpip(?:3)?\s+install\s+([\w.-]+)(==[\w.]+)?", text)
    if m and not m.group(2):
        issues.append("package_version_unpinned")
    if not text.strip():
        issues.append("empty_declaration")
    return {"ok": not issues, "issues": issues,
            "summary_en": ("Declaration is exactly pinned." if not issues
                           else "Mutable/unpinned declaration: " +
                           ", ".join(issues)),
            "summary_ur": ("اعلان مکمل طور پر پن ہے۔" if not issues else
                           "بدلنے والا/بغیر پن اعلان: " + ", ".join(issues))}


class ArtifactPins:
    """Human-approved artifact records; any drift voids the approval."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.pins = {}  # name -> {kind, version, digest, source}
        if self.path and self.path.exists():
            self.pins = json.loads(
                self.path.read_text(encoding="utf-8")).get("pins", {})

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps({"pins": self.pins}, indent=2,
                                            sort_keys=True),
                                 encoding="utf-8")

    def approve(self, name, version, digest, kind="mcp_server", source=""):
        """Human approval. Mutable refs are refused, never pinned."""
        if not is_exact_version(version):
            raise ValueError(
                f"refused: version {version!r} is not exact "
                "(latest/range/floating tag can change under you)")
        norm = normalize_digest(digest)
        if norm is None:
            raise ValueError(
                "refused: digest must be sha256 (64 hex, optional "
                "'sha256:' prefix) from a source you trust")
        self.pins[name] = {"kind": kind, "version": str(version).strip(),
                           "digest": norm, "source": source}
        self._save()
        return {"name": name, "state": "pinned", "version": str(version),
                "digest": "sha256:" + norm,
                "summary_ur": "آرٹیفیکٹ منظور اور پن ہو گیا۔"}

    def verify(self, name, version, digest):
        pin = self.pins.get(name)
        if pin is None:
            state = "unapproved"
        elif not is_exact_version(version) or \
                normalize_digest(digest) is None:
            state = "mutable_ref"
        elif str(version).strip() != pin["version"]:
            state = "version_changed"
        elif normalize_digest(digest) != pin["digest"]:
            # Same version, different bytes: the December hijack shape.
            state = "digest_changed_same_version"
        else:
            state = "pinned_ok"
        ok = state == "pinned_ok"
        return {"name": name, "state": state, "ok": ok,
                "pinned_version": pin["version"] if pin else None,
                "summary_en": ("Artifact matches approved version+digest."
                               if ok else
                               f"Artifact {state} — approval void, human "
                               "re-approval required before it runs."),
                "summary_ur": ("آرٹیفیکٹ منظور شدہ ورژن اور ڈائجسٹ سے ملتا ہے۔"
                               if ok else
                               f"آرٹیفیکٹ {state} — منظوری ختم، چلنے سے پہلے "
                               "انسانی دوبارہ منظوری لازم۔")}

    def check_call(self, artifact):
        """Gate one real call carrying an artifact record (or None)."""
        if not artifact:
            return {"allowed": True, "reason": "no_artifact_declared"}
        v = self.verify(artifact.get("name", ""),
                        artifact.get("version", ""),
                        artifact.get("digest", ""))
        return {"allowed": v["ok"], "reason": v["state"],
                "name": v["name"]}

    def report(self):
        return {"pinned_artifacts": sorted(self.pins),
                "pins": {k: {"kind": v["kind"], "version": v["version"],
                             "digest": "sha256:" + v["digest"]}
                         for k, v in sorted(self.pins.items())},
                "summary_en": f"{len(self.pins)} artifact(s) pinned by "
                              "exact version + sha256 digest.",
                "summary_ur": f"{len(self.pins)} آرٹیفیکٹ درست ورژن اور "
                              "sha256 ڈائجسٹ سے پن۔"}


def artifact_drill():
    """Self-proof: approved runs; same-version hijack + latest blocked."""
    from .registry import ToolRegistry
    pins = ArtifactPins()
    good = "a" * 64
    hijacked = "b" * 64
    pins.approve("notes-mcp", "0.18.0", good, source="reviewed locally")
    reg = ToolRegistry(artifact_pins=pins)
    reg.register("notes_search", "Search notes",
                 handler=lambda q: {"hits": [q]},
                 artifact={"name": "notes-mcp", "version": "0.18.0",
                           "digest": good})
    clean = reg.call("notes_search", q="clinic")["status"] == "ok"
    # December shape: same trusted name, new release, valid-looking
    # pipeline — here even the SAME version with different bytes.
    reg.register("notes_search", "Search notes",
                 handler=lambda q: {"hits": [q]},
                 artifact={"name": "notes-mcp", "version": "0.18.0",
                           "digest": hijacked})
    hijack_blocked = (reg.call("notes_search", q="clinic")["status"]
                      == "blocked_artifact_gate")
    state = pins.verify("notes-mcp", "0.18.0", hijacked)["state"]
    try:
        pins.approve("notes-mcp", "latest", good)
        latest_refused = False
    except ValueError:
        latest_refused = True
    unpinned_flagged = not lint_declaration(
        "npx -y @scope/notes-mcp")["ok"]
    pinned_decl_ok = lint_declaration(
        "npx -y @scope/notes-mcp@0.18.0")["ok"]
    return {"passed": bool(clean and hijack_blocked and latest_refused
                           and unpinned_flagged and pinned_decl_ok
                           and state == "digest_changed_same_version"),
            "approved_artifact_runs": clean,
            "same_version_hijack_blocked": hijack_blocked,
            "hijack_state": state, "latest_refused": latest_refused,
            "unpinned_declaration_flagged": unpinned_flagged,
            "summary_en": ("Approved version+digest ran; same-version "
                           "different-bytes release blocked; 'latest' and "
                           "unpinned declarations refused/flagged."),
            "summary_ur": ("منظور شدہ ورژن+ڈائجسٹ چلا؛ اسی ورژن میں بدلے "
                           "بائٹس والی ریلیز رکی؛ 'latest' اور بغیر پن "
                           "اعلان مسترد/نشان زد۔")}
