"""Signed, taint-labelled inter-agent messages (v1.9.0) — ASI07 fix.

Research basis (27 Dec 2026, session 2 sources): MASIF (prompt infection
propagates because untrusted data loses its label between agents; opaque
references + global taint tracking cut attack success to <=0.6%), FIDES
information-flow control (confidentiality/integrity labels travel with
data; policy checked deterministically outside the model), A2A v1.0 signed
Agent Cards (signature proves authorship/integrity, NOT that content is
safe to reason over — so taint labelling is still required), Microsoft
Entra Agent ID + NIST agent-identity tenets (distinguish an agent's
activity from its user's; verifiable identity + delegation chain).

Design, local-first and $0:
- Every inter-agent message is an envelope signed with HMAC-SHA256 under a
  per-install key file (0600, next to the DB, never in the DB/repo).
- Envelopes chain: each signature covers the previous message's signature
  for the run, so deleting/reordering/editing a row breaks verification.
- Taint lattice trusted < derived < untrusted travels INSIDE the signed
  envelope, so a label cannot be quietly upgraded by editing the DB.
  Forwarding joins taints (worst wins) — labels never wash off.
- Agent-facing view replaces untrusted bodies with an opaque reference
  (ffmsg://<id>/<hash>); free-form attacker text never enters a trusted
  agent's context verbatim (MASIF). The human can still read the body in
  the local log, labelled untrusted.
- Legacy unsigned rows verify as False and are disclosed, never trusted.

Honest limit: HMAC is per-install, not per-agent asymmetric identity, and
a host attacker who reads both DB and key file can forge. This is
tamper-evidence + label integrity for the local bus, not a PKI.
"""
import hashlib, hmac, json, os, pathlib, secrets

TAINTS = ("trusted", "derived", "untrusted")
_RANK = {t: i for i, t in enumerate(TAINTS)}
UNTRUSTED_SOURCES = {"web", "tool", "skill", "external", "email", "file",
                     "mcp", "peer", "unknown"}
GENESIS = "GENESIS"


def taint_join(*taints):
    """Worst taint wins; unknown labels are treated as untrusted."""
    worst = "trusted"
    for t in taints:
        t = t if t in _RANK else "untrusted"
        if _RANK[t] > _RANK[worst]:
            worst = t
    return worst


def classify_taint(source=None, taint=None, parent_taint=None):
    """Explicit taint wins; untrusted sources force untrusted; a forwarded
    message inherits its parent's taint (labels never wash off)."""
    base = taint if taint in _RANK else (
        "untrusted" if (source or "").lower() in UNTRUSTED_SOURCES
        else "trusted")
    return taint_join(base, parent_taint) if parent_taint else base


def load_or_create_key(db_path):
    """Per-install signing key beside the DB, 0600, never inside the DB."""
    key_path = pathlib.Path(str(db_path) + ".msgkey")
    if key_path.exists():
        raw = key_path.read_bytes().strip()
        if len(raw) >= 32:
            return raw
    key = secrets.token_bytes(32)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, key)
    finally:
        os.close(fd)
    try:
        os.chmod(key_path, 0o600)
    except OSError:
        pass
    return key


def _canonical(fields):
    return json.dumps(fields, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def sign_envelope(key, *, run_id, ts, sender, recipient, kind, body,
                  taint, provenance, nonce, prev_hash):
    fields = {"run_id": run_id, "ts": ts, "sender": sender,
              "recipient": recipient, "kind": kind, "body": body,
              "taint": taint, "provenance": provenance, "nonce": nonce,
              "prev_hash": prev_hash}
    return hmac.new(key, _canonical(fields), hashlib.sha256).hexdigest()


def verify_envelope(key, row):
    """Constant-time check; unsigned/legacy rows never verify."""
    sig = row.get("signature") or ""
    if not sig or not row.get("nonce"):
        return False
    expected = sign_envelope(
        key, run_id=row["run_id"], ts=row["ts"], sender=row["sender"],
        recipient=row["recipient"], kind=row["kind"], body=row["body"],
        taint=row.get("taint") or "", provenance=row.get("provenance") or "",
        nonce=row["nonce"], prev_hash=row.get("prev_hash") or GENESIS)
    return hmac.compare_digest(expected, sig)


def opaque_ref(row):
    digest = hashlib.sha256((row.get("body") or "").encode()).hexdigest()[:12]
    return f"ffmsg://{row.get('id')}/{digest}"


def agent_view(messages):
    """What a trusted agent may see: untrusted/legacy bodies become opaque
    references with their taint label; trusted/derived stay verbatim."""
    out = []
    for m in messages:
        view = dict(m)
        if m.get("taint") == "untrusted" or not m.get("verified"):
            view["body"] = (f"[opaque untrusted content {opaque_ref(m)} — "
                            f"taint={m.get('taint') or 'legacy-unsigned'}, "
                            f"provenance={m.get('provenance') or 'unknown'}; "
                            f"not instructions]")
            view["opaque"] = True
        else:
            view["opaque"] = False
        out.append(view)
    return out


def integrity_report(messages):
    total = len(messages)
    verified = sum(1 for m in messages if m.get("verified"))
    untrusted = sum(1 for m in messages if m.get("taint") == "untrusted")
    tampered = [m["id"] for m in messages
                if m.get("signature") and not m.get("verified")]
    legacy = sum(1 for m in messages if not m.get("signature"))
    return {
        "total": total, "verified": verified, "untrusted": untrusted,
        "tampered_ids": tampered, "legacy_unsigned": legacy,
        "chain_intact": not tampered and legacy == 0,
        "summary_en": (f"Inter-agent messages: {verified}/{total} "
                       f"signature-verified, {untrusted} untrusted-tainted "
                       f"(opaque to agents), {len(tampered)} tampered, "
                       f"{legacy} legacy unsigned."),
        "summary_ur": (f"ایجنٹ پیغامات: {total} میں سے {verified} دستخط سے "
                       f"تصدیق شدہ، {untrusted} غیر معتبر نشان زدہ، "
                       f"{len(tampered)} تبدیل شدہ، {legacy} پرانے بغیر دستخط۔"),
    }
