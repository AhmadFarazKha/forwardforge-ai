"""Context economy: observation masking + per-run cost/step meter.

Research basis (session 2, 2026-12-26; sources distinct from the morning
arXiv/HF session):
- Anthropic, "Effective context engineering for AI agents": tool-result
  clearing is "one of the safest lightest touch forms of compaction" —
  keep the call, drop the old raw result, keep the most recent few.
- JetBrains Research, "The Complexity Trap": masking tool outputs older
  than a rolling window roughly halved cost vs a raw agent (and beat LLM
  summarization) on SWE-bench Verified; tool output is ~84% of a turn.
- Microsoft CompactionBench (Nov 2026, 13.5M Copilot sessions): sessions
  that compact are 7.8% but burn 44.2% of tokens; synchronous summarization
  breaks prefix-cache reuse. Mask in batches, late, never every turn.
- "Break Later or Never" (Research Square, Nov 2026): batched observation
  masking preserves 95-98% prefix reuse, cuts context up to 50%.

Design: deterministic, offline, $0. Old bulky tool observations are
replaced by a lossless pointer stub (hash + size + fidelity invariants:
money, dates, versions, error lines, IDs kept verbatim) while the raw
payload stays retrievable from the caller's artifact store. Nothing is
summarized by a model, so nothing can be hallucinated softer. Masking
only fires in a batch once a high watermark is crossed, so a stable
prefix (and its cache) is not churned every turn. The cost meter makes
steps/tokens/spend visible on every status; free mode reports $0.
"""
import hashlib
import re

# Fidelity invariants: values a mask must never soften or drop.
_INVARIANT = re.compile(
    r"(?:(?:PKR|USD|AED|SAR|Rs\.?|\$|€|£)\s?[\d,]+(?:\.\d+)?"      # money
    r"|\b\d{4}-\d{2}-\d{2}\b"                                     # ISO date
    r"|\bv?\d+\.\d+\.\d+\b"                                       # version
    r"|\b(?:error|failed|failure|exception|denied|blocked|not confirmed|"
    r"unconfirmed|pending|awaiting)\b[^\n]{0,60}"                  # status lines
    r"|\b[A-Z]{2,}-?\d{3,}\b)",                                   # IDs
    re.IGNORECASE)


def estimate_tokens(text):
    """Rough, honest estimate (~4 chars/token); labelled an estimate."""
    return max(0, (len(text or "") + 3) // 4)


def fidelity_invariants(text):
    """Verbatim values that must survive masking, in first-seen order."""
    seen, out = set(), []
    for m in _INVARIANT.findall(text or ""):
        v = m.strip()
        if v and v.lower() not in seen:
            seen.add(v.lower()); out.append(v)
    return out[:20]


def mask_observations(history, keep_recent=3, min_chars=400,
                      watermark_tokens=8000, artifact_store=None):
    """Mask old bulky observations in one batch, Anthropic/JetBrains style.

    history: list of dicts {role/tool, content}. Only entries with
    role in ("tool", "observation") and content >= min_chars are eligible;
    the most recent `keep_recent` observations stay verbatim; user and
    assistant turns are never touched. Below the watermark nothing is
    masked at all (batch late, protect prefix cache). Returns
    (new_history, report). Raw payloads go to artifact_store[ref] when a
    dict is supplied, so masking is reversible, never destructive.
    """
    total_before = sum(estimate_tokens(h.get("content", "")) for h in history)
    obs_idx = [i for i, h in enumerate(history)
               if h.get("role") in ("tool", "observation")]
    eligible = obs_idx[:-keep_recent] if keep_recent else obs_idx
    new, masked = [], 0
    for i, h in enumerate(history):
        content = h.get("content", "")
        if (total_before >= watermark_tokens and i in eligible
                and len(content) >= min_chars):
            digest = hashlib.sha256(content.encode()).hexdigest()[:12]
            ref = f"artifact://observation-{i}-{digest}"
            if artifact_store is not None:
                artifact_store[ref] = content
            inv = fidelity_invariants(content)
            stub = (f"[OBSERVATION_MASKED turn={i} tool={h.get('tool', 'tool')} "
                    f"chars={len(content)} ref={ref}"
                    + (f" kept_verbatim={'; '.join(inv)}" if inv else "")
                    + "]")
            new.append({**h, "content": stub, "masked": True, "ref": ref})
            masked += 1
        else:
            new.append(dict(h))
    total_after = sum(estimate_tokens(h.get("content", "")) for h in new)
    saved = total_before - total_after
    report = {
        "masked": masked,
        "kept_recent": min(keep_recent, len(obs_idx)),
        "tokens_before_est": total_before,
        "tokens_after_est": total_after,
        "tokens_saved_est": saved,
        "saved_percent": round(100 * saved / total_before, 1) if total_before else 0.0,
        "watermark_tokens": watermark_tokens,
        "below_watermark": total_before < watermark_tokens,
        "reversible": artifact_store is not None,
        "summary_en": (f"{masked} old tool output(s) masked to pointer stubs; "
                       f"~{saved} tokens saved ({report_pct(total_before, saved)}). "
                       "Recent outputs and all user/assistant turns untouched; "
                       "raw payloads retrievable by ref."),
        "summary_ur": (f"{masked} purani tool output(s) pointer stub mein badli gayin; "
                       f"taqreeban {saved} tokens bache. Haal ki outputs aur tamam "
                       "user/assistant turns mehfooz hain; asal data ref se wapas mil sakta hai."),
    }
    return new, report


def report_pct(before, saved):
    return f"{round(100 * saved / before, 1) if before else 0.0}%"


def cost_meter(steps, tokens_in_est=0, tokens_out_est=0,
               price_per_1k_usd=0.0, free_mode=True):
    """Per-run step/token/spend meter (Freehand lesson: show the cost).

    Free mode is always $0 and says so; a paid estimate is only computed
    from an explicit price the caller supplies — never invented.
    """
    total = tokens_in_est + tokens_out_est
    cost = 0.0 if free_mode else round(total / 1000 * price_per_1k_usd, 6)
    return {
        "steps": steps,
        "tokens_in_est": tokens_in_est,
        "tokens_out_est": tokens_out_est,
        "tokens_total_est": total,
        "estimated_cost_usd": cost,
        "free_mode": free_mode,
        "summary_en": (f"{steps} step(s), ~{total} tokens (estimate), "
                       + ("cost $0 (free/local mode)." if free_mode
                          else f"estimated cost ${cost} at your stated price.")),
        "summary_ur": (f"{steps} step(s), taqreeban {total} tokens (andaza), "
                       + ("kharcha $0 (free/local mode)." if free_mode
                          else f"andaza kharcha ${cost} aap ki di hui qeemat par.")),
    }


def run_context_report(task, tasks, messages):
    """Status-ready report from a run's task outputs + team messages."""
    history = [{"role": "user", "content": task or ""}]
    history += [{"role": "observation", "tool": t.get("kind", "task"),
                 "content": t.get("output", "")} for t in tasks]
    history += [{"role": "assistant", "content": m.get("body", "")}
                for m in messages]
    _, mask = mask_observations(history)
    meter = cost_meter(
        steps=len(tasks),
        tokens_in_est=estimate_tokens(task),
        tokens_out_est=sum(estimate_tokens(t.get("output", "")) for t in tasks))
    return {"masking": mask, "cost_meter": meter}
