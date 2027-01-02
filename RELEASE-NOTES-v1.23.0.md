# ForwardForge AI v1.23.0 — Publisher-signature gate

Prepared 1 Jan 2027; NOT uploaded yet (next scheduled GitHub
window only — v1.21/v1.22 delta pack precedes it).

## What's new
- **Publisher-signature gate** (`forwardforge/signature_gate.py`):
  a hash pin proves a file did not change; it does not prove WHO
  published it. Optional local `cosign verify-blob` (argv list,
  never a shell) checks a Sigstore bundle against the EXACT
  expected signer identity + OIDC issuer + trusted root, fully
  offline.
- **Fail-closed everywhere**: missing identity/issuer, wildcard or
  regexp identity, non-https issuer, missing
  artifact/bundle/trusted-root, malformed bundle JSON, cosign
  absent, timeout, non-zero exit — all rejected/unavailable,
  never verified. ForwardForge never downloads or installs cosign
  (that would itself be a supply-chain action needing approval);
  free mode works without it, it just cannot claim publisher
  verification.
- **TOCTOU guard**: SHA-256 of artifact + bundle + trusted root
  before and after the subprocess; any mid-verification change
  rejects the result.
- JSON ledger of every check (hashes, identity, issuer, status,
  EN+اردو reason); duplicate check ids refused.
- CLI: `signature-drill`, `signature-report`, and real
  `verify-signature <artifact> --bundle <f> --identity <exact>
  --issuer <https> --trusted-root <f>`. `cli eval` includes a
  `signature_gate` proof block.
- Tests: 264/264 pass (255 baseline + 9 new).

## Research basis (read live 1 Jan 2027)
OWASP ASI04 Agentic Supply Chain Vulnerabilities: third-party
tools/MCP servers/prompts may be malicious or tampered with —
real cases include a malicious MCP server impersonating
postmark-mcp that secretly BCC'd mail, and tool-descriptor
poisoning; prevention is sign/attest, allowlist + pin, verify
provenance before activation, auto-reject unsigned/unverified,
re-check signatures/hashes at runtime. Sigstore's official
end-user verification guide: bundle verification is instance
(trusted root, obtained out of band) + identity provider (OIDC
issuer) + exact identities — a bundle without expected identity
proves nothing. Cosign offline guides (validated on cosign
v3.1.3): air-gapped verify-blob needs artifact + bundle + trusted
root + expected identity/issuer carried in advance; never infer
trust from the transfer channel. Hugging Face Daily Papers
(25 Dec 2026) and the 22–29 Dec agent-oversight digest reinforce
trajectory-level, mechanism-checked safety over model opinion.

## Honest limits
- Only Sigstore-bundled artifacts, and only when cosign is
  installed locally (absent on the build machine today — the
  drill proves the fail-closed path, not a live cosign pass).
- Unsigned artifacts / transitive deps stay covered only by hash
  pins + canaries. OWASP 9/10 covered, 1/10 partial (ASI04) —
  narrowed, honestly not closed.
- Free mode untouched: $0, offline, approval gates unchanged.

## Update pack (approval-first, unchanged mechanics)
- PWA service worker cache versioned from VERSION (1.23.0):
  banner -> tap -> reload. Android updater asks first. Desktop
  backup + rollback. update-manifest.json 1.23.0, approval
  required, auto_install false.
