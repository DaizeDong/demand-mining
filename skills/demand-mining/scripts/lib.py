#!/usr/bin/env python3
"""demand-mining shared library, deterministic primitives, stdlib only.

Everything here is a PURE function (no clock, no network) unless explicitly noted, so outputs
are reproducible. Network/MCP/LLM work (Discord ingest,
intent reading, JTBD interpretation, competitor deep-dive) lives in the SKILL.md orchestration
layer, NOT here. This file holds: config loading, entity normalization,
canonical_key, SimHash/Hamming/Jaccard, the three orthogonal prioritization frameworks
(RICE / Opportunity-ODI / WSJF), Kano gating, distinct-author intensity, and time helpers.

The privacy layer (redact-on-ingest, HMAC pseudonyms, unique placeholders) lives in redact.py ,
it must run BEFORE any text reaches an LLM/embedding, so it is kept separate and called first.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

try:  # BOM-safe stdout on Windows GBK consoles
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# --------------------------------------------------------------------------- config

CONFIG_ENV = "DEMAND_MINING_CONFIG"

# Eight mutually-exclusive Stage-A intent labels (a message may carry >1). `chitchat` is the
# discard bucket (logged-then-dropped). Frozen enum, a new label is a schema_version bump, never
# a free-form LLM invention (anti-pattern: category drift breaks cross-day comparability).
INTENT_LABELS = ["feature_request", "bug_complaint", "pain_workaround", "competitor_compare",
                 "pricing_objection", "how_to_question", "praise", "chitchat"]
# Labels that constitute a real demand signal (how_to_question = support, praise/chitchat = not a
# demand). pain_workaround is the strongest implicit signal (user already built a half-fix).
DEMAND_LABELS = {"feature_request", "bug_complaint", "pain_workaround",
                 "competitor_compare", "pricing_objection"}


def find_config_dir() -> Path | None:
    from config_paths import companion_root
    return companion_root()


def read_bot_token(ref: str, who: str) -> str:
    """Resolve the product's discord /token_ref (a ``cv://<record>/<credential>`` reference)
    through the credvault library at the moment of use. No file holds the token and the value is
    never printed; every failure exits with a value-free message."""
    if not isinstance(ref, str) or not ref.startswith("cv://"):
        raise SystemExit(f"{who}: discord /token_ref must be a cv://<record>/<credential> reference")
    try:
        import credvault  # noqa: PLC0415
    except ImportError:
        raise SystemExit(f"{who}: discord /token_ref needs the credvault package, which {sys.executable} "
                         "cannot import; install it with pip install -e <credvault>/python") from None
    try:
        token = credvault.get(ref).reveal().strip()
    except Exception as exc:  # every vault failure becomes one value-free message
        raise SystemExit(f"{who}: cannot resolve discord /token_ref ({type(exc).__name__})") from None
    if not token:
        raise SystemExit(f"{who}: discord /token_ref resolved to an empty credential")
    return token


def load_config() -> dict:
    """The selected product's effective configuration as one plain dict.

    The generated loader (skill_config.py) resolves the PRIVATE companion, checks its stamp,
    validates config/settings.json and config/products/<slug>.json against config.schema.json and
    fills every default; CONFIG.md lists each field. The dict is the product document plus
    product_id (its slug), timezone, ledger and backup from settings. There is no fallback: a missing
    companion raises skill_config.Uninitialized and an invalid one ConfigError or ConfigVersionError.
    """
    import skill_config
    cfg = skill_config.load_config(__file__)
    settings = skill_config.thaw(cfg.get("settings"))
    slug = settings["product"]
    products = cfg.collection("products")
    if slug not in products:
        raise skill_config.ConfigError(
            "settings /product names no config/products/*.json document; add the product or run "
            "python skills/demand-mining/scripts/config_cli.py set settings /product <slug>")
    out = skill_config.thaw(products[slug])
    out.update(product_id=slug, timezone=settings["timezone"], ledger=settings["ledger"],
               backup=settings["backup"])
    return out


def preview_config() -> dict:
    """Schema defaults for a product with no identity: only an offline preview (run.py --dry-run
    --no-ledger) uses this, and only when no companion exists. It writes nothing and delivers
    nothing; logical_identity names the run uninitialized-preview."""
    import skill_config
    skill = skill_config.Skill(__file__)
    raw = {"settings": {"product": "preview"}, "products": {"preview": {"display_name": "preview"}}}
    view, problems = skill.effective(raw, {}, {})
    if problems:
        raise skill_config.ConfigError("; ".join(problems))
    out = view["products"]["preview"]
    out.update(product_id=None, display_name=None, timezone=view["settings"]["timezone"],
               ledger=view["settings"]["ledger"], backup=view["settings"]["backup"])
    return out


# --------------------------------------------------------------------------- entities

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+.#-]*|[一-鿿぀-ヿ가-힯]+")
_ALIAS = {
    "gpt4": "gpt-4", "gpt-4o": "gpt-4", "gpt4o": "gpt-4",
    "claude-3": "claude", "claude3": "claude",
    "llms": "llm", "agents": "agent", "integrations": "integration",
    "workflows": "workflow", "imports": "import", "exports": "export",
}
_ENTITY_STOP = set(
    "the a an of to for and or in on with is are be it its your you this that we i my our "
    "using use used can will would could should just now today vs via from into out up down get "
    "got make made build built want need would like please could able really very much more "
    "when how why what where who do does did not no yes also even still only".split()
)
# Meaningful <3-char tech acronyms that the generic "drop short ASCII tokens" filter would otherwise
# eat, losing them collapses DISTINCT demands to one canonical_key ("add AI mode" == "add VR mode").
# Frozen whitelist (not free-form): kept as entities; generic 2-char stop tokens (is/to/of/in/...)
# remain filtered via _ENTITY_STOP, so no noise is re-admitted.
_SHORT_KEEP = {"ai", "ui", "ux", "ml", "vr", "ar", "qa"}


def slug(s: str) -> str:
    s = (s or "").strip().lower()
    return _ALIAS.get(s, s)


def extract_entities(text: str, max_n: int = 8) -> list[str]:
    """Deterministic, dependency-free NER stand-in: lowercase content tokens, alias-folded,
    stop-word filtered, order-preserving dedup, capped. Good enough for a canonical_key, the
    heavy lifting is the multi-signal dedup (entities + semantic + author)."""
    toks = _TOKEN_RE.findall((text or "").lower())
    out, seen = [], set()
    for t in toks:
        if t in _ENTITY_STOP:
            continue
        if t.isascii() and len(t) < 3 and t not in _SHORT_KEEP:
            continue
        t = slug(t)
        if t in seen:
            continue
        seen.add(t)
        out.append(t)
        if len(out) >= max_n:
            break
    return out


def canonical_key(entities: list[str], track: str) -> str:
    """Content-pure dedupe key = sorted unique entity slugs ⊕ track. NEVER includes a timestamp,
    author, or message id (replay-safe). Used directly as the schedule-reminder idempotency_key
    (prefixed with the skill name by the ledger client)."""
    ents = sorted(set(slug(e) for e in entities if e))
    return "|".join(ents) + "::" + slug(track or "")


def demand_id(canonical: str) -> str:
    return "dm-" + hashlib.sha1(canonical.encode("utf-8")).hexdigest()[:16]


# --------------------------------------------------------------------------- similarity

def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def _hash64(token: str) -> int:
    return int.from_bytes(hashlib.md5(token.encode("utf-8")).digest()[:8], "big")


def simhash(text: str) -> int:
    """64-bit SimHash over content tokens. Deterministic (md5-seeded), no external deps."""
    toks = [t for t in _TOKEN_RE.findall((text or "").lower())
            if not (t.isascii() and len(t) < 3) and t not in _ENTITY_STOP]
    if not toks:
        return 0
    v = [0] * 64
    for t in toks:
        hv = _hash64(slug(t))
        for i in range(64):
            v[i] += 1 if (hv >> i) & 1 else -1
    out = 0
    for i in range(64):
        if v[i] > 0:
            out |= (1 << i)
    return out


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


# --------------------------------------------------------------------------- intensity

def intensity(authors: list[dict], cfg: dict | None = None) -> dict:
    """Need-weighted demand intensity, accumulated per DISTINCT author only (anti-vote-stuffing:
    one loud user must not inflate intensity; repeats only bump mention_count). NO time decay ,
    a long-standing strong need keeps its weight (time-sensitivity is the separate `velocity`).

    `authors`: list of {author_hash, urgency, segment} (urgency in should/need/blocking,
    segment in free/pro/team/enterprise). Pure.
    Returns {intensity, distinct_author_count, mention_count}.
    """
    cfg = cfg or load_config()
    sc = cfg["scoring"]
    us, ss = sc["urgency_score"], sc["segment_score"]
    seen: dict[str, float] = {}
    mention = 0
    for a in authors or []:
        mention += 1
        h = a.get("author_hash") or a.get("author") or ""
        if not h:
            continue
        contrib = float(us.get((a.get("urgency") or "should").lower(), 1)) + \
            float(ss.get((a.get("segment") or "free").lower(), 1))
        # distinct author: keep the MAX contribution that author ever expressed (a user who later
        # escalates to "blocking" should count at their strongest, not their first weak mention).
        seen[h] = max(seen.get(h, 0.0), contrib)
    distinct = len(seen)
    return {
        "intensity": round(sum(seen.values()) + distinct, 4),
        "distinct_author_count": distinct,
        "mention_count": mention,
    }


# --------------------------------------------------------------------------- RICE / Opportunity / WSJF

def confidence_from_evidence(independent_source_count: int, has_internal_explicit: bool,
                             internal_mentions: int, cfg: dict | None = None) -> float:
    """Mechanical Confidence (NOT a guess): source tier × cross-validation count → fraction.
    Encodes "≥2 independent sources = high confidence". Monotone non-decreasing in evidence.
    Returns one of the four anchored bands from config (1.0 / 0.8 / 0.5 / 0.3)."""
    cfg = cfg or load_config()
    cm = cfg["scoring"]["confidence_map"]
    n = int(independent_source_count or 0)
    if has_internal_explicit and n >= 2:
        return float(cm["internal_explicit_multi"])
    if int(internal_mentions or 0) >= 3:
        return float(cm["internal_cluster_3plus"])
    # >=2 INDEPENDENT origins cross-validate the demand even without an internal-explicit mention:
    # the architecture wants "≥2 independent sources" encoded into Confidence as a high band, and
    # the score must be MONOTONE non-decreasing in independent_source_count. Previously n=1 and n>=2
    # were both 0.5 (a 1->2 cross-validation gave NO lift), the >=2 line now clears the single band.
    if n >= 2:
        return float(cm.get("cross_validated_multi", cm["internal_cluster_3plus"]))
    if n >= 1:
        return float(cm["single_implicit_or_external"])
    return float(cm["unverified_frontier"])


def rice(reach: float, impact: float, confidence: float, effort: float,
         cfg: dict | None = None) -> dict:
    """RICE = (Reach × Impact × Confidence) / Effort, with Effort clamped to a floor so a tiny
    estimate cannot explode the score (anti-pattern). Pure. `impact` is an anchored value
    (use impact_anchor()); `confidence` is the mechanical fraction (use confidence_from_evidence);
    `reach` is the real distinct-author × source-breadth count (no estimation)."""
    cfg = cfg or load_config()
    sc = cfg["scoring"]
    # Distinguish None (=unestimated TBD => neutral default) from an explicit 0 / negative (a genuine
    # trivial / already-half-built quick-win), `effort or default` wrongly swallowed an explicit 0
    # into the TBD default, understating a trivial win's RICE ~4x. Explicit 0/neg clamps to the floor.
    e = float(sc.get("effort_tbd_default", 2.0)) if effort is None else float(effort)
    eff = max(float(sc.get("effort_min", 0.5)), e)
    raw = (max(0.0, float(reach)) * max(0.0, float(impact)) * max(0.0, float(confidence))) / eff
    return {"rice_raw": round(raw, 6), "reach": float(reach), "impact": float(impact),
            "confidence": float(confidence), "effort": eff}


def impact_anchor(label: str, cfg: dict | None = None) -> float:
    cfg = cfg or load_config()
    return float(cfg["scoring"]["impact_anchors"].get((label or "medium").lower(), 1.0))


def opportunity(importance: float, satisfaction: float, cfg: dict | None = None) -> float:
    """Ulwick ODI gap score: Importance + max(Importance − Satisfaction, 0). Importance is thus
    double-weighted. High importance + low satisfaction = the #1 gap. Pure; range 0..(2*max)."""
    cfg = cfg or load_config()
    imax = float(cfg["scoring"].get("opportunity_importance_max", 10.0))
    i = max(0.0, min(imax, float(importance)))
    s = max(0.0, min(float(cfg["scoring"].get("opportunity_satisfaction_max", 10.0)),
                     float(satisfaction)))
    return round(i + max(i - s, 0.0), 4)


def wsjf(user_business_value: float, time_criticality: float, risk_reduction: float,
         job_size: float, cfg: dict | None = None) -> float:
    """WSJF urgency = (UBV + TimeCriticality + RiskReduction) / JobSize. Inputs are Fibonacci
    anchored (1/2/3/5/8/13). JobSize clamped to a floor (same anti-small-divisor rule). Pure.
    Competitor-just-shipped maps TimeCriticality=13 (highest), the cross-skill differentiator."""
    cfg = cfg or load_config()
    js = max(1.0, float(job_size or 1.0))
    return round((float(user_business_value) + float(time_criticality) +
                  float(risk_reduction)) / js, 4)


# --------------------------------------------------------------------------- time

def is_cut(card: dict) -> bool:
    """Use one CUT rule before headline capacity selection and during rendering."""
    return card.get("tier") == "cut" or (card.get("kano") or "").lower() in ("indifferent", "reverse")


def now_utc() -> datetime:
    """Clock seam: DEMAND_MINING_NOW / SCHEDULE_NOW override for deterministic tests/replay."""
    for var in ("DEMAND_MINING_NOW", "SCHEDULE_NOW"):
        v = os.environ.get(var)
        if v:
            return parse_ts(v)
    return datetime.now(timezone.utc)


def parse_ts(s: str) -> datetime:
    s = (s or "").strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def observation_identity(source, author, timestamp, text):
    """Stable fallback for a redacted observation without a platform message id."""
    value = json.dumps([source, author, timestamp, text], ensure_ascii=False, separators=(",", ":"))
    return "obs_" + hashlib.sha256(value.encode("utf-8")).hexdigest()


def evidence_observation(item, default_author=None):
    """Keep identity and count facts separately from the bounded display snippets."""
    snippet = item.get("redacted_snippet")
    source = item.get("channel") or item.get("source") or ""
    origin = item.get("origin_type") or "internal"
    source_id = item.get("source_id") or observation_identity(origin, source, "", "")
    # An identified observation keeps unknown attribution through later merges.
    author = item.get("author_hash") or (
        None if item.get("observation_id") else default_author)
    fact = {
        "observation_id": item.get("observation_id") or observation_identity(
            source_id, author, item.get("ts"), snippet),
        "source_id": source_id, "source": source, "origin_type": origin,
        "explicit": isinstance(snippet, str) and bool(snippet.strip()),
    }
    if author is not None:
        fact["author_hash"] = author
    return fact


def merge_observations(*records, evidence_cap=None):
    """Union replay-stable observations before deriving corroboration inputs.

    Internal corroboration counts distinct authors, so repeated messages from one
    person do not create the three-author confidence band. Legacy rows contribute
    only the authors and evidence still present; missing history is not invented.
    """
    index, evidence, authors = {}, {}, {}

    def add_fact(item):
        item = dict(item)
        if item.get("author_hash") is None:
            item.pop("author_hash", None)
        key = item["observation_id"]
        previous = index.get(key)
        if previous is not None:
            if any(previous.get(field) != item.get(field)
                   for field in ("source_id", "author_hash", "origin_type")):
                raise ValueError("conflicting observation identity")
            index[key] = {**previous, "explicit": bool(previous.get("explicit") or item.get("explicit"))}
        else:
            index[key] = dict(item)

    for record in records:
        supplied = {a["author_hash"]: dict(a) for a in record.get("authors", [])
                    if isinstance(a, dict) and a.get("author_hash")}
        # An index can cover new observations while legacy author records remain
        # individually known. Retain those records across every subsequent rebuild.
        for author, details in supplied.items():
            authors.setdefault(author, details)
        tracked = record.get("observation_index")
        if tracked is not None:
            for item in tracked:
                add_fact(item)
        default_author = next(iter(supplied)) if len(supplied) == 1 else None
        for item in record.get("evidence", []) or []:
            if not isinstance(item, dict):
                raise ValueError("evidence must contain objects")
            fact = evidence_observation(item, default_author)
            key = fact["observation_id"]
            add_fact(fact)
            normalized = {**item, "observation_id": key, "source_id": fact["source_id"]}
            if "author_hash" in fact:
                normalized["author_hash"] = fact["author_hash"]
            else:
                normalized.pop("author_hash", None)
            evidence.setdefault(key, normalized)
        for fact in index.values():
            author = fact.get("author_hash")
            if author:
                authors.setdefault(author, supplied.get(author, {"author_hash": author}))
    facts = list(index.values())
    internal = [item for item in facts if item.get("origin_type") == "internal"
                and item.get("explicit")]
    sources = {item["source_id"] for item in facts if item.get("source") and item.get("explicit")}
    shown = list(evidence.values())
    return {
        "authors": list(authors.values()), "reach": len(authors),
        "evidence": shown if evidence_cap is None else shown[:evidence_cap],
        "observation_index": facts, "observation_count": len(facts),
        "independent_source_count": len(sources),
        "internal_mentions": len({item["author_hash"] for item in internal if item.get("author_hash")}),
        "has_internal_explicit": bool(internal),
        "new_mentions": len(facts),
    }


def observed_corroboration(evidence):
    """Count source origins only when a complete observed evidence event is present."""
    origins = {"internal": set(), "external": set()}
    for item in evidence if isinstance(evidence, list) else []:
        if not isinstance(item, dict):
            continue
        origin = item.get("origin_type") or "internal"
        source = item.get("channel") or item.get("source")
        snippet, timestamp = item.get("redacted_snippet"), item.get("ts")
        if (not isinstance(origin, str) or origin not in origins
                or not isinstance(source, str) or not source.strip()
                or not isinstance(snippet, str) or not snippet.strip()
                or not isinstance(timestamp, str)):
            continue
        try:
            parse_ts(timestamp)
        except (ValueError, TypeError, OverflowError):
            continue
        origins[origin].add(source)
    return {"internal_count": len(origins["internal"]),
            "external_origin_count": len(origins["external"])}
