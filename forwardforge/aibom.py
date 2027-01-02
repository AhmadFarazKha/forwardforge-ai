"""AI bill of materials (AI-BOM) export + reconciliation (v1.25.0).

Research basis (1 Jan 2027 session 3; sites different from sessions
1-2 today — CycloneDX ML-BOM guides, Linux Foundation / SPDX,
GitHub Docs, NIST AI RMF inventory guidance):
- CycloneDX ML-BOM (since 1.5, current 1.7 / ECMA-424): a model is
  a ``machine-learning-model`` component with a modelCard, datasets
  are ``data`` components, runtime tools/MCP servers sit under
  ``services``, libraries stay ordinary SBOM components, and
  ``dependencies`` carries the graph. Almost every field is
  optional, so a schema-valid BOM can say almost nothing — a BOM is
  evidence a disclosure was made, not that it is complete or true.
- SPDX 3.0 AI + Dataset profiles (Linux Foundation): AIPackage /
  DatasetPackage record model type, training information, safety
  risk, licensing and dataset provenance as a machine-readable
  inventory of the whole AI system, not only its packages.
- GitHub Docs SBOM export: dependency-graph SBOMs inventory
  versions, package identifiers, licences and transitive paths —
  but only what manifests declare; undeclared runtime components
  (models, prompts, MCP tools) never appear.
- NIST AI RMF GOVERN 1.6 / MAP 4.1: inventory the AI systems you
  run AND the third-party material inside them (foundation models,
  open-source software, data), so the inventory feeds later risk
  decisions instead of sitting as a static record.

Design (stdlib only, $0, offline, original):
- ``build_aibom()`` emits a CycloneDX-1.5-style JSON document
  (honest subset: bomFormat/specVersion/metadata/components/
  services/dependencies) from a declared inventory of models,
  datasets, prompts, tools/MCP servers and libraries. Unknown
  kinds, duplicate bom-refs and secret-looking fields are refused
  (fail-closed; an inventory must never become a secret leak).
- Completeness is scored, not assumed: components missing a
  version, licence, supplier or SHA-256 hash are listed as gaps
  EN+Urdu, because the research shows optional fields let an
  empty BOM look valid.
- ``reconcile()`` compares the declared inventory against approved
  pins (name -> version/digest): undeclared components, missing
  components, version drift and hash drift are each reported
  separately; only an exact match is ``reconciled``.
Honest limit: this exports and reconciles what the host declares;
it does not discover components by scanning, does not validate
against the official CycloneDX JSON schema (no network, no extra
dependency), and a reconciled BOM proves disclosure matched pins,
not that the declared facts are true.
"""
import hashlib
import json
import pathlib
import re

KINDS = {"model", "dataset", "prompt", "tool", "library",
         "framework"}
_CDX_TYPE = {"model": "machine-learning-model", "dataset": "data",
             "prompt": "data", "library": "library",
             "framework": "framework"}
_SECRET_KEYS = {"api_key", "apikey", "password", "secret", "token",
                "credential", "private_key", "access_key"}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _ref(item):
    return "ff:%s:%s" % (item["kind"], item["name"])


def _validate(items):
    if not isinstance(items, list) or not items:
        return "inventory must be a non-empty list"
    seen = set()
    for it in items:
        if not isinstance(it, dict) or not it.get("name") \
                or it.get("kind") not in KINDS:
            return "each item needs a name and a known kind"
        if _ref(it) in seen:
            return "duplicate bom-ref: " + _ref(it)
        seen.add(_ref(it))
        for key in it:
            if key.lower() in _SECRET_KEYS:
                return "secret-looking field refused: " + key
        digest = it.get("sha256")
        if digest is not None and not _SHA256.match(str(digest)):
            return "sha256 must be 64 lowercase hex: " + it["name"]
        for dep in it.get("depends_on", []):
            if not isinstance(dep, str) or not dep:
                return "depends_on entries must be names"
    names = {it["name"] for it in items}
    for it in items:
        for dep in it.get("depends_on", []):
            if dep not in names:
                return "unknown dependency %s of %s" % (dep,
                                                        it["name"])
    return None


def completeness_gaps(items):
    gaps = []
    for it in items:
        missing = [f for f in ("version", "license", "supplier",
                               "sha256") if not it.get(f)]
        if missing:
            gaps.append({"name": it["name"], "kind": it["kind"],
                         "missing": missing})
    return gaps


def build_aibom(items, system_name="ForwardForge AI",
                system_version="1.25.0"):
    """Return {ok, document|error, gaps, summary_en/ur}."""
    err = _validate(items)
    if err:
        return {"ok": False, "error": err,
                "summary_en": "AI-BOM refused: " + err,
                "summary_ur": "AI-BOM مسترد: " + err}
    by_name = {it["name"]: it for it in items}
    components, services = [], []
    for it in items:
        if it["kind"] == "tool":
            services.append({
                "bom-ref": _ref(it), "name": it["name"],
                "version": it.get("version", ""),
                "provider": {"name": it.get("supplier", "")},
                "properties": [{"name": "forwardforge:kind",
                                "value": "tool"}]})
            continue
        comp = {"type": _CDX_TYPE[it["kind"]], "bom-ref": _ref(it),
                "name": it["name"],
                "version": it.get("version", ""),
                "supplier": {"name": it.get("supplier", "")},
                "properties": [{"name": "forwardforge:kind",
                                "value": it["kind"]}]}
        if it.get("license"):
            comp["licenses"] = [{"license": {"name":
                                             it["license"]}}]
        if it.get("sha256"):
            comp["hashes"] = [{"alg": "SHA-256",
                               "content": it["sha256"]}]
        if it["kind"] == "model":
            comp["modelCard"] = {"modelParameters": {
                "task": it.get("task", "unspecified")}}
        components.append(comp)
    dependencies = [{"ref": _ref(it),
                     "dependsOn": [_ref(by_name[d]) for d in
                                   it.get("depends_on", [])]}
                    for it in items]
    gaps = completeness_gaps(items)
    doc = {"bomFormat": "CycloneDX", "specVersion": "1.5",
           "version": 1,
           "metadata": {"component": {
               "type": "application", "name": system_name,
               "version": system_version,
               "bom-ref": "ff:system:" + system_name}},
           "components": components, "services": services,
           "dependencies": dependencies}
    return {"ok": True, "document": doc, "gaps": gaps,
            "component_count": len(components),
            "service_count": len(services),
            "complete": not gaps,
            "summary_en": ("AI-BOM exported: %d components, %d "
                           "services, %d completeness gap(s). A BOM "
                           "proves disclosure, not truth."
                           % (len(components), len(services),
                              len(gaps))),
            "summary_ur": ("AI-BOM تیار: %d اجزا، %d سروسز، %d "
                           "نامکمل خانے۔ BOM انکشاف کا ثبوت ہے، "
                           "سچائی کا نہیں۔"
                           % (len(components), len(services),
                              len(gaps)))}


def reconcile(items, approved_pins):
    """approved_pins: {name: {"version":..., "sha256":...}}."""
    err = _validate(items)
    if err or not isinstance(approved_pins, dict):
        return {"reconciled": False, "error": err or "bad pins",
                "summary_en": "Reconciliation refused.",
                "summary_ur": "مطابقت مسترد۔"}
    declared = {it["name"]: it for it in items}
    undeclared = sorted(set(declared) - set(approved_pins))
    missing = sorted(set(approved_pins) - set(declared))
    version_drift, hash_drift = [], []
    for name in sorted(set(declared) & set(approved_pins)):
        pin, it = approved_pins[name], declared[name]
        if pin.get("version") and it.get("version") != pin["version"]:
            version_drift.append(name)
        if pin.get("sha256") and it.get("sha256") != pin["sha256"]:
            hash_drift.append(name)
    ok = not (undeclared or missing or version_drift or hash_drift)
    return {"reconciled": ok, "undeclared": undeclared,
            "missing": missing, "version_drift": version_drift,
            "hash_drift": hash_drift,
            "summary_en": ("Inventory matches approved pins exactly."
                           if ok else
                           "Inventory does NOT match approved pins; "
                           "see undeclared/missing/drift lists."),
            "summary_ur": ("انوینٹری منظور شدہ پنز سے بالکل ملتی ہے۔"
                           if ok else
                           "انوینٹری منظور شدہ پنز سے نہیں ملتی؛ "
                           "فہرستیں دیکھیں۔")}


def default_inventory():
    """ForwardForge's own honest starter inventory (declared)."""
    digest = lambda s: hashlib.sha256(s.encode()).hexdigest()
    return [
        {"kind": "library", "name": "python-stdlib",
         "version": "3.x", "license": "PSF-2.0",
         "supplier": "Python Software Foundation"},
        {"kind": "prompt", "name": "forwardforge-planner-template",
         "version": "1.25.0", "license": "MIT",
         "supplier": "Ahmad Faraz Khan",
         "sha256": digest("forwardforge-planner-template-1.25.0")},
        {"kind": "tool", "name": "local-tools-registry",
         "version": "1.25.0", "license": "MIT",
         "supplier": "Ahmad Faraz Khan",
         "depends_on": ["python-stdlib"]},
    ]


def aibom_drill():
    digest = lambda s: hashlib.sha256(s.encode()).hexdigest()
    items = [
        {"kind": "model", "name": "demo-model", "version": "2.0",
         "license": "Apache-2.0", "supplier": "Example",
         "sha256": digest("demo-model-2.0"), "task": "chat",
         "depends_on": ["demo-lib"]},
        {"kind": "library", "name": "demo-lib", "version": "1.0",
         "license": "MIT", "supplier": "Example",
         "sha256": digest("demo-lib-1.0")},
        {"kind": "tool", "name": "demo-mcp", "version": "0.9",
         "supplier": "Example"},
        {"kind": "dataset", "name": "demo-data"},
    ]
    built = build_aibom(items)
    pins = {it["name"]: {"version": it.get("version"),
                         "sha256": it.get("sha256")}
            for it in items if it.get("version")}
    exact = reconcile(items[:3], {k: pins[k] for k in
                                  ("demo-model", "demo-lib",
                                   "demo-mcp")})
    drifted = reconcile(items[:3], {
        "demo-model": {"version": "9.9"},
        "demo-lib": {"version": "1.0",
                     "sha256": digest("tampered")},
        "ghost": {"version": "1.0"}})
    secret = build_aibom([{"kind": "model", "name": "x",
                           "api_key": "nope"}])
    dup = build_aibom(items[:1] * 2)
    bad_dep = build_aibom([{"kind": "model", "name": "x",
                            "depends_on": ["ghost"]}])
    doc = built["document"]
    checks = {
        "cyclonedx_shape": (doc["bomFormat"] == "CycloneDX"
                            and doc["specVersion"] == "1.5"
                            and built["component_count"] == 3
                            and built["service_count"] == 1),
        "model_is_ml_component": any(
            c["type"] == "machine-learning-model"
            and "modelCard" in c for c in doc["components"]),
        "gaps_named_not_hidden": (
            built["complete"] is False
            and any(g["name"] == "demo-data" for g in built["gaps"])
            and any(g["name"] == "demo-mcp"
                    and "license" in g["missing"]
                    for g in built["gaps"])),
        "exact_pins_reconcile": exact["reconciled"] is True,
        "drift_separated": (drifted["reconciled"] is False
                            and drifted["version_drift"]
                            == ["demo-model"]
                            and drifted["hash_drift"] == ["demo-lib"]
                            and drifted["undeclared"] == ["demo-mcp"]
                            and drifted["missing"] == ["ghost"]),
        "secret_field_refused": secret["ok"] is False,
        "duplicate_ref_refused": dup["ok"] is False,
        "unknown_dependency_refused": bad_dep["ok"] is False,
    }
    return {**checks, "passed": all(checks.values()),
            "summary_en": ("AI-BOM drill: CycloneDX-style export, "
                           "gaps named, pin drift separated, "
                           "secrets/duplicates refused."),
            "summary_ur": ("AI-BOM جانچ: CycloneDX طرز ایکسپورٹ، "
                           "خامیاں ظاہر، پن فرق الگ، راز/تکرار "
                           "مسترد۔")}
