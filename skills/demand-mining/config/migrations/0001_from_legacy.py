"""Schema 0 -> 1: the registry and per-product files become config/settings.json and config/products/<slug>.json.

Legacy layouts:
- per-product: registry.json (products[] with slug, display_name and the discord_* wiring) and
  products/<slug>/{priority,taxonomy,product,competitors}.json;
- flat: one product's priority.json (or watchlist.json), taxonomy.json and competitors.json at the root.

Every legacy value with a schema field moves there; only values that differ from the schema
default are written, so the documents hold overrides only. Fields no code reads (product context,
delegation, tracking.json, unread scoring knobs) are retired and listed in migrations.json. The first
registered product becomes settings /product, which is what the old loader selected without
DEMAND_MINING_PRODUCT. The module is pure: it maps a tree of parsed files to a new tree.
"""
import json
import re
from pathlib import Path

SCHEMA = json.loads((Path(__file__).resolve().parents[4] / "config.schema.json").read_text(encoding="utf-8"))
PLACEHOLDER = "@DEFERRED"


def node(ref):
    target = SCHEMA
    for part in ref[2:].split("/"):
        target = target[part]
    return target


def resolve(n):
    while isinstance(n, dict) and "$ref" in n:
        n = dict(node(n["$ref"]), **{k: v for k, v in n.items() if k != "$ref"})
    return n


def sparse(value, schema_node):
    """Keep only declared keys whose value differs from the default; groups recurse."""
    schema_node = resolve(schema_node)
    if not isinstance(value, dict) or "properties" not in schema_node:
        return value
    out = {}
    for key, sub in schema_node["properties"].items():
        if key not in value:
            continue
        sub = resolve(sub)
        if sub.get("type") == "object" and "properties" in sub:
            inner = sparse(value[key], sub)
            if inner or sub.get("x-optional"):
                out[key] = inner
        elif "default" not in sub or value[key] != sub["default"]:
            out[key] = value[key]
    return out


def placeholder(value):
    return isinstance(value, str) and value.startswith(PLACEHOLDER)


def discord_of(entry, context):
    """The discord group from a registry entry, else from product.json; None when not wired."""
    pick = lambda key: entry.get(key) if entry.get(key) not in (None, "") else context.get(key)  # noqa: E731
    guild, channels, ref = pick("discord_guild"), pick("discord_channels"), pick("discord_token_ref")
    if not (guild and channels and ref):
        return None
    group = {"guild": str(guild),
             "channels": [{"id": str(c["id"]), "name": c.get("name") or str(c["id"])} for c in channels],
             "token_ref": ref}
    display = pick("demand_display_channel")
    if display:
        group["display_channel"] = str(display)
    return group


def competitors_of(doc):
    rows = []
    for c in (doc or {}).get("competitors", []) or []:
        if not isinstance(c, dict) or not c.get("name") or placeholder(c["name"]):
            continue
        row = {"name": c["name"]}
        for key in ("url", "how_competes"):
            if c.get(key) and not placeholder(c[key]):
                row[key] = c[key]
        rows.append(row)
    return rows


def product_doc(slug, entry, priority, taxonomy, context, competitors):
    raw = {"display_name": entry.get("display_name") or context.get("display_name") or slug}
    wiring = discord_of(entry, context)
    if wiring:
        raw["discord"] = wiring
    for key in ("scoring", "push", "privacy", "live"):
        if isinstance(priority.get(key), dict):
            raw[key] = priority[key]
    live = raw.get("live")
    if isinstance(live, dict) and "summary_hour_utc" in live and "summary_hour" not in live:
        raise ValueError("products/%s: live.summary_hour_utc has no counterpart; convert it to a local "
                         "live.summary_hour in the companion, commit, and rerun" % "*")
    tracks = (taxonomy or {}).get("taxonomy", priority.get("taxonomy"))
    if isinstance(tracks, list):
        raw["taxonomy"] = tracks
    rows = competitors_of(competitors)
    if rows:
        raw["competitors"] = rows
    return sparse(raw, SCHEMA["$defs"]["product"])


def migrate(tree, ctx):
    out = {k: v for k, v in tree.items() if not k.startswith("config/")}
    for k in [k for k in out if k in ("registry.json", "priority.json", "watchlist.json", "taxonomy.json",
                                     "competitors.json", "tracking.json") or k.startswith("products/")]:
        del out[k]
    registry = tree.get("registry.json")
    products, first = {}, None
    if isinstance(registry, dict) and registry.get("products"):
        for entry in registry["products"]:
            slug = entry.get("slug")
            if not isinstance(slug, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", slug):
                raise ValueError("registry.json: a product slug is invalid")
            base = "products/%s/" % slug
            priority = tree.get(base + "priority.json") or tree.get(base + "watchlist.json") or {}
            products[slug] = (entry, priority, tree.get(base + "taxonomy.json"), tree.get(base + "product.json") or {},
                              tree.get(base + "competitors.json"))
            first = first or slug
    else:
        priority = tree.get("priority.json") or tree.get("watchlist.json") or {}
        slug = priority.get("product_id") or priority.get("slug")
        if not isinstance(slug, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", slug):
            raise ValueError("flat layout without product_id: add product_id to priority.json in the "
                             "companion, commit, and rerun")
        products[slug] = ({}, priority, tree.get("taxonomy.json"), {}, tree.get("competitors.json"))
        first = slug
    for slug, parts in products.items():
        out["config/products/%s.json" % slug] = product_doc(slug, *parts)
    selected_priority = products[first][1]
    settings = {"product": first}
    if selected_priority.get("timezone"):
        settings["timezone"] = selected_priority["timezone"]
    for key in ("ledger", "backup"):
        if isinstance(selected_priority.get(key), dict):
            settings[key] = selected_priority[key]
    out["config/settings.json"] = sparse(settings, SCHEMA["$defs"]["settings"])
    return out
