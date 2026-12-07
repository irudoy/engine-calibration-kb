#!/usr/bin/env python3
"""Zero-dependency CLI and graph compiler for engine-calibration-kb.

Requires Python 3.11+ standard library only (tomllib, sqlite3, json, argparse).
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import re
import sqlite3
import sys
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import calc as calc_mod
import refs as refs_mod
import telemetry as telemetry_mod

VALID_KINDS = frozenset(
    {
        "physics",
        "sensor",
        "actuator",
        "model",
        "control",
        "platform",
        "symptom",
        "procedure",
        "safety",
        "fuel",
    }
)

VALID_PROFILES = ("si", "diesel", "hev", "alt-fuel", "motorsport")
VALID_PROFILE_SET = frozenset(VALID_PROFILES)

VALID_ECU_FAMILIES = frozenset(
    {
        "standalone",
        "bosch_motronic",
        "bosch_edc",
        "siemens_ms4x",
        "hitachi_nissan",
        "denso_subaru",
        "gm_vve",
        "ford_hdfx",
        "saab_trionic",
        "hev_supervisor",
        "all",
    }
)

SEARCH_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "does",
        "for",
        "from",
        "how",
        "if",
        "in",
        "into",
        "is",
        "it",
        "my",
        "of",
        "on",
        "or",
        "should",
        "that",
        "the",
        "this",
        "to",
        "under",
        "vs",
        "what",
        "when",
        "where",
        "which",
        "why",
        "with",
    }
)

DOUBLE_NEGATIVE_ATDC_RE = re.compile(
    r"(?<![0-9])-\d+(?:\s*(?:to|->)\s*-\d+)?\s*deg\s*ATDC", re.IGNORECASE
)

VALID_EDGE_TYPES = frozenset(
    {
        "affects",
        "depends_on",
        "constrained_by",
        "causes_symptom",
        "implemented_by",
        "tradeoff_with",
        "related_to",
    }
)

EDGE_PPR_WEIGHTS: dict[str, float] = {
    "affects": 1.0,
    "causes_symptom": 1.0,
    "depends_on": 0.9,
    "constrained_by": 0.9,
    "tradeoff_with": 0.8,
    "implemented_by": 0.7,
    "related_to": 0.5,
}

BOOTSTRAP_SINGLE_BUDGET_BYTES = 24 * 1024
BOOTSTRAP_ALL_BUDGET_BYTES = 34 * 1024
SUMMARY_L0_MAX_CHARS = 220

CORE_BOOTSTRAP_FILES = (
    "00-core-invariants.md",
    "01-ecu-taxonomy.md",
    "02-formulas-quickref.md",
)


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    type: str
    note: str


@dataclass(frozen=True)
class Citation:
    source: str
    section: str
    fact: str


@dataclass
class Topic:
    id: str
    title: str
    domain: str
    kind: str
    profiles: list[str]
    ecu_families: list[str]
    keywords: list[str]
    sources: list[str]
    updated: str
    summary_l0: str
    edges: list[Edge]
    rel_path: str
    l1_body: str
    full_body: str
    headings: list[str] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)


def default_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def load_domains(root: Path) -> list[dict[str, Any]]:
    path = root / "domains.toml"
    with path.open("rb") as f:
        data = tomllib.load(f)
    domains = data.get("domains", [])
    if not isinstance(domains, list):
        raise ValueError("domains.toml must contain [[domains]] entries")
    return domains


def load_sources(root: Path) -> dict[str, dict[str, Any]]:
    path = root / "sources.toml"
    with path.open("rb") as f:
        data = tomllib.load(f)
    sources = data.get("sources", {})
    if not isinstance(sources, dict):
        raise ValueError("sources.toml must contain [sources.<id>] tables")
    return sources


def split_frontmatter(text: str, rel_path: str) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "+++":
        raise ValueError(f"{rel_path}: missing opening '+++' TOML frontmatter delimiter")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "+++":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError(f"{rel_path}: missing closing '+++' TOML frontmatter delimiter")
    fm_text = "\n".join(lines[1:end_idx])
    body = "\n".join(lines[end_idx + 1 :]).strip()
    try:
        meta = tomllib.loads(fm_text)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{rel_path}: invalid TOML frontmatter: {exc}") from exc
    return meta, body


def extract_l1_and_headings(body: str) -> tuple[str, list[str]]:
    headings: list[str] = []
    l1_lines: list[str] = []
    in_l1 = False
    for line in body.splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
            headings.append(heading)
            if heading.upper().startswith("L1:"):
                in_l1 = True
                l1_lines.append(line)
                continue
            if in_l1:
                in_l1 = False
        if in_l1:
            l1_lines.append(line)
    return "\n".join(l1_lines).strip(), headings


def parse_topic_file(path: Path, root: Path) -> Topic:
    rel_path = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8")
    meta, body = split_frontmatter(text, rel_path)
    l1_body, headings = extract_l1_and_headings(body)

    topic_id = str(meta.get("id", "")).strip()
    raw_edges = meta.get("edges", [])
    edges: list[Edge] = []
    if isinstance(raw_edges, list):
        for item in raw_edges:
            if isinstance(item, dict):
                edges.append(
                    Edge(
                        source=topic_id,
                        target=str(item.get("target", "")).strip(),
                        type=str(item.get("type", "")).strip(),
                        note=str(item.get("note", "")).strip(),
                    )
                )

    raw_citations = meta.get("citations", [])
    citations: list[Citation] = []
    if isinstance(raw_citations, list):
        for item in raw_citations:
            if isinstance(item, dict):
                citations.append(
                    Citation(
                        source=str(item.get("source", "")).strip(),
                        section=str(item.get("section", "")).strip(),
                        fact=str(item.get("fact", "")).strip(),
                    )
                )

    return Topic(
        id=topic_id,
        title=str(meta.get("title", "")).strip(),
        domain=str(meta.get("domain", "")).strip(),
        kind=str(meta.get("kind", "")).strip(),
        profiles=[str(x).strip() for x in meta.get("profiles", [])],
        ecu_families=[str(x).strip() for x in meta.get("ecu_families", [])],
        keywords=[str(x).strip() for x in meta.get("keywords", [])],
        sources=[str(x).strip() for x in meta.get("sources", [])],
        updated=str(meta.get("updated", "")).strip(),
        summary_l0=str(meta.get("summary_l0", "")).strip(),
        edges=edges,
        rel_path=rel_path,
        l1_body=l1_body,
        full_body=body,
        headings=headings,
        citations=citations,
    )


def load_topics(root: Path) -> list[Topic]:
    topics_dir = root / "topics"
    if not topics_dir.exists():
        return []
    paths = sorted(p for p in topics_dir.rglob("*.md") if p.is_file())
    return [parse_topic_file(p, root) for p in paths]


# ---------------------------------------------------------------------------
# Pure-stdlib graph analytics
# ---------------------------------------------------------------------------


def build_adjacency(
    topics: list[Topic],
) -> tuple[
    dict[str, list[Edge]],
    dict[str, list[Edge]],
    dict[str, dict[str, float]],
]:
    node_ids = [t.id for t in topics]
    outgoing: dict[str, list[Edge]] = {nid: [] for nid in node_ids}
    incoming: dict[str, list[Edge]] = {nid: [] for nid in node_ids}
    undirected: dict[str, dict[str, float]] = {nid: {} for nid in node_ids}

    id_set = set(node_ids)
    for topic in topics:
        for edge in topic.edges:
            if edge.target not in id_set:
                continue
            outgoing[edge.source].append(edge)
            incoming[edge.target].append(edge)
            w = EDGE_PPR_WEIGHTS.get(edge.type, 0.5)
            undirected[edge.source][edge.target] = max(
                undirected[edge.source].get(edge.target, 0.0), w
            )
            undirected[edge.target][edge.source] = max(
                undirected[edge.target].get(edge.source, 0.0), w
            )
    return outgoing, incoming, undirected


def compute_pagerank(
    undirected: dict[str, dict[str, float]],
    damping: float = 0.85,
    iterations: int = 50,
    personalization: dict[str, float] | None = None,
) -> dict[str, float]:
    nodes = sorted(undirected.keys())
    n = len(nodes)
    if n == 0:
        return {}
    if personalization:
        total_p = sum(max(0.0, personalization.get(u, 0.0)) for u in nodes)
        if total_p <= 0.0:
            pers = {u: 1.0 / n for u in nodes}
        else:
            pers = {u: max(0.0, personalization.get(u, 0.0)) / total_p for u in nodes}
    else:
        pers = {u: 1.0 / n for u in nodes}

    rank = dict(pers)
    weighted_deg = {u: sum(undirected[u].values()) for u in nodes}

    for _ in range(iterations):
        new_rank = {u: (1.0 - damping) * pers[u] for u in nodes}
        dangling_mass = sum(rank[u] for u in nodes if weighted_deg[u] == 0.0)
        if dangling_mass > 0.0:
            for u in nodes:
                new_rank[u] += damping * dangling_mass * pers[u]
        for u in nodes:
            deg = weighted_deg[u]
            if deg == 0.0:
                continue
            share = damping * rank[u] / deg
            for v, w in undirected[u].items():
                new_rank[v] += share * w
        rank = new_rank

    return {u: round(rank[u], 6) for u in nodes}


def compute_betweenness(undirected: dict[str, dict[str, float]]) -> dict[str, float]:
    """Brandes algorithm for unweighted undirected betweenness centrality."""
    nodes = sorted(undirected.keys())
    n = len(nodes)
    cb = {v: 0.0 for v in nodes}
    if n < 3:
        return cb

    for s in nodes:
        stack: list[str] = []
        pred: dict[str, list[str]] = {w: [] for w in nodes}
        sigma: dict[str, float] = {w: 0.0 for w in nodes}
        dist: dict[str, int] = {w: -1 for w in nodes}
        sigma[s] = 1.0
        dist[s] = 0
        queue: collections.deque[str] = collections.deque([s])

        while queue:
            v = queue.popleft()
            stack.append(v)
            for w in sorted(undirected[v].keys()):
                if dist[w] < 0:
                    queue.append(w)
                    dist[w] = dist[v] + 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)

        delta: dict[str, float] = {v: 0.0 for v in nodes}
        while stack:
            w = stack.pop()
            for v in pred[w]:
                if sigma[w] > 0:
                    delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                cb[w] += delta[w]

    scale = 1.0 / ((n - 1) * (n - 2))
    return {v: round((cb[v] / 2.0) * scale * 2.0, 6) for v in nodes}


def detect_communities(undirected: dict[str, dict[str, float]]) -> list[list[str]]:
    """Deterministic greedy modularity optimization (single-level Louvain pass)."""
    nodes = sorted(undirected.keys())
    if not nodes:
        return []

    k = {u: sum(undirected[u].values()) for u in nodes}
    two_m = sum(k.values())
    if two_m == 0.0:
        return [[u] for u in nodes]

    comm: dict[str, int] = {u: idx for idx, u in enumerate(nodes)}
    comm_tot: dict[int, float] = {idx: k[u] for idx, u in enumerate(nodes)}

    for _ in range(25):
        moved = False
        for u in nodes:
            if k[u] == 0.0:
                continue
            cur_c = comm[u]
            comm_tot[cur_c] -= k[u]

            neighbor_weights: dict[int, float] = collections.defaultdict(float)
            for v, w in undirected[u].items():
                neighbor_weights[comm[v]] += w

            best_c = cur_c
            best_gain = 0.0
            for cand_c in sorted(neighbor_weights.keys()):
                k_i_in = neighbor_weights[cand_c]
                gain = k_i_in - (k[u] * comm_tot[cand_c]) / two_m
                if gain > best_gain + 1e-12:
                    best_gain = gain
                    best_c = cand_c

            comm[u] = best_c
            comm_tot[best_c] += k[u]
            if best_c != cur_c:
                moved = True
        if not moved:
            break

    groups: dict[int, list[str]] = collections.defaultdict(list)
    for u in nodes:
        groups[comm[u]].append(u)
    result = [sorted(members) for members in groups.values()]
    result.sort(key=lambda m: (-len(m), m[0]))
    return result


def topological_depends_on(topics: list[Topic]) -> tuple[list[str], list[str]]:
    """Return (ordered_ids, cycle_nodes) where B precedes A whenever A depends_on B."""
    node_ids = sorted(t.id for t in topics)
    id_set = set(node_ids)
    # Prerequisite edge: prereq -> dependent
    adj: dict[str, list[str]] = {u: [] for u in node_ids}
    indeg: dict[str, int] = {u: 0 for u in node_ids}

    for topic in topics:
        seen_prereqs: set[str] = set()
        for edge in topic.edges:
            if edge.type == "depends_on" and edge.target in id_set and edge.target not in seen_prereqs:
                seen_prereqs.add(edge.target)
                adj[edge.target].append(topic.id)
                indeg[topic.id] += 1

    for u in adj:
        adj[u].sort()

    ready = sorted(u for u in node_ids if indeg[u] == 0)
    order: list[str] = []
    while ready:
        u = ready.pop(0)
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                ready.append(v)
                ready.sort()

    if len(order) == len(node_ids):
        return order, []

    cycle_nodes = sorted(u for u in node_ids if indeg[u] > 0)
    return order, cycle_nodes


# ---------------------------------------------------------------------------
# Artifact compilation (graph.json, GRAPH_REPORT.md, tree.json, index.sqlite)
# ---------------------------------------------------------------------------


def compile_graph_data(
    domains: list[dict[str, Any]],
    topics: list[Topic],
) -> tuple[dict[str, Any], str, dict[str, Any]]:
    topic_by_id = {t.id: t for t in topics}
    outgoing, incoming, undirected = build_adjacency(topics)
    pr = compute_pagerank(undirected)
    btw = compute_betweenness(undirected)
    communities = detect_communities(undirected)
    topo_order, cycle_nodes = topological_depends_on(topics)

    node_community: dict[str, int] = {}
    for c_idx, members in enumerate(communities, start=1):
        for m in members:
            node_community[m] = c_idx

    nodes_json: list[dict[str, Any]] = []
    for t in sorted(topics, key=lambda x: x.id):
        nodes_json.append(
            {
                "id": t.id,
                "title": t.title,
                "domain": t.domain,
                "kind": t.kind,
                "profiles": t.profiles,
                "ecu_families": t.ecu_families,
                "keywords": t.keywords,
                "sources": t.sources,
                "updated": t.updated,
                "summary_l0": t.summary_l0,
                "path": t.rel_path,
                "in_degree": len(incoming[t.id]),
                "out_degree": len(outgoing[t.id]),
                "pagerank": pr.get(t.id, 0.0),
                "betweenness": btw.get(t.id, 0.0),
                "community": node_community.get(t.id, 0),
            }
        )

    edges_json: list[dict[str, Any]] = []
    for t in sorted(topics, key=lambda x: x.id):
        for e in t.edges:
            if e.target in topic_by_id:
                edges_json.append(
                    {
                        "source": e.source,
                        "target": e.target,
                        "type": e.type,
                        "note": e.note,
                    }
                )

    cross_domain_bridges: list[dict[str, Any]] = []
    for t in sorted(topics, key=lambda x: (-btw.get(x.id, 0.0), -pr.get(x.id, 0.0), x.id)):
        neighbor_domains = {
            topic_by_id[nb].domain for nb in undirected[t.id].keys() if nb in topic_by_id
        }
        neighbor_domains.discard(t.domain)
        if neighbor_domains:
            cross_domain_bridges.append(
                {
                    "id": t.id,
                    "domain": t.domain,
                    "connected_domains": sorted(neighbor_domains),
                    "betweenness": btw.get(t.id, 0.0),
                    "pagerank": pr.get(t.id, 0.0),
                }
            )

    god_nodes = sorted(
        nodes_json,
        key=lambda n: (-n["pagerank"], -(n["in_degree"] + n["out_degree"]), n["id"]),
    )[:12]

    communities_json: list[dict[str, Any]] = []
    for idx, members in enumerate(communities, start=1):
        dom_counts = collections.Counter(topic_by_id[m].domain for m in members)
        communities_json.append(
            {
                "id": idx,
                "size": len(members),
                "primary_domains": [d for d, _ in dom_counts.most_common(3)],
                "members": members,
            }
        )

    graph_obj: dict[str, Any] = {
        "schema_version": 1,
        "stats": {
            "domains": len(domains),
            "topics": len(topics),
            "edges": len(edges_json),
            "communities": len(communities_json),
            "depends_on_acyclic": len(cycle_nodes) == 0,
        },
        "god_nodes": [n["id"] for n in god_nodes],
        "topological_calibration_order": topo_order,
        "cycle_nodes": cycle_nodes,
        "communities": communities_json,
        "cross_domain_bridges": cross_domain_bridges[:15],
        "nodes": nodes_json,
        "edges": edges_json,
    }

    # Build tree.json (PageIndex / OpenViking style L0 hierarchy)
    topics_by_domain: dict[str, list[Topic]] = collections.defaultdict(list)
    for t in topics:
        topics_by_domain[t.domain].append(t)

    tree_domains: list[dict[str, Any]] = []
    for dom in domains:
        d_id = dom["id"]
        d_topics = sorted(topics_by_domain.get(d_id, []), key=lambda x: x.id)
        tree_domains.append(
            {
                "id": d_id,
                "title": dom["title"],
                "profiles": dom["profiles"],
                "summary": dom["summary"],
                "topic_count": len(d_topics),
                "topics": [
                    {
                        "id": t.id,
                        "title": t.title,
                        "kind": t.kind,
                        "profiles": t.profiles,
                        "summary_l0": t.summary_l0,
                        "path": t.rel_path,
                        "sections": t.headings,
                    }
                    for t in d_topics
                ],
            }
        )

    tree_obj: dict[str, Any] = {
        "schema_version": 1,
        "domains": tree_domains,
    }

    report_md = render_graph_report(domains, topics, graph_obj, topics_by_domain)
    return graph_obj, report_md, tree_obj


def render_graph_report(
    domains: list[dict[str, Any]],
    topics: list[Topic],
    graph_obj: dict[str, Any],
    topics_by_domain: dict[str, list[Topic]],
) -> str:
    topic_by_id = {t.id: t for t in topics}
    stats = graph_obj["stats"]
    lines: list[str] = [
        "# Knowledge Graph Report",
        "",
        "Generated deterministically by `python3 tools/kb.py build`. Do not edit by hand.",
        "",
        "## Overview",
        f"- Domains: {stats['domains']}",
        f"- Topics: {stats['topics']}",
        f"- Typed edges: {stats['edges']}",
        f"- Detected communities: {stats['communities']}",
        f"- `depends_on` DAG valid: {'yes' if stats['depends_on_acyclic'] else 'NO (cycle detected)'}",
        "",
        "## Domain Coverage",
        "| Domain | Profiles | Topics | Summary |",
        "|---|---|---|---|",
    ]
    for dom in domains:
        d_id = dom["id"]
        count = len(topics_by_domain.get(d_id, []))
        profs = ", ".join(dom["profiles"])
        lines.append(f"| `{d_id}` | {profs} | {count} | {dom['summary']} |")

    lines.extend(["", "## God Nodes (Central Hubs)"])
    if not graph_obj["god_nodes"]:
        lines.append("- None yet (populate `topics/` and run `python3 tools/kb.py build`).")
    else:
        node_map = {n["id"]: n for n in graph_obj["nodes"]}
        lines.append("| Topic ID | Domain | Kind | Degree (in/out) | PageRank | Summary |")
        lines.append("|---|---|---|---|---|---|")
        for nid in graph_obj["god_nodes"]:
            n = node_map[nid]
            lines.append(
                f"| `{nid}` | `{n['domain']}` | `{n['kind']}` | "
                f"{n['in_degree']}/{n['out_degree']} | {n['pagerank']:.4f} | {n['summary_l0']} |"
            )

    lines.extend(["", "## Cross-Domain Bridges"])
    bridges = graph_obj["cross_domain_bridges"]
    if not bridges:
        lines.append("- No cross-domain edges compiled yet.")
    else:
        for b in bridges[:10]:
            connected = ", ".join(f"`{d}`" for d in b["connected_domains"])
            lines.append(
                f"- `{b['id']}` (`{b['domain']}`) -> bridges to {connected} "
                f"(betweenness={b['betweenness']:.4f})"
            )

    lines.extend(["", "## Communities"])
    comms = graph_obj["communities"]
    if not comms:
        lines.append("- No topic communities compiled yet.")
    else:
        for c in comms:
            doms = ", ".join(f"`{d}`" for d in c["primary_domains"])
            members = ", ".join(f"`{m}`" for m in c["members"][:10])
            suffix = f" (+{len(c['members']) - 10} more)" if len(c["members"]) > 10 else ""
            lines.append(f"- **Community {c['id']}** (size {c['size']}, domains: {doms}): {members}{suffix}")

    lines.extend(["", "## Topological Calibration Order (`depends_on` DAG)"])
    topo = [nid for nid in graph_obj["topological_calibration_order"] if nid in topic_by_id]
    # Show nodes that actually participate in depends_on edges first
    dep_participants: set[str] = set()
    for e in graph_obj["edges"]:
        if e["type"] == "depends_on":
            dep_participants.add(e["source"])
            dep_participants.add(e["target"])
    ordered_deps = [nid for nid in topo if nid in dep_participants]
    if not ordered_deps:
        lines.append("- No `depends_on` chains compiled yet.")
    else:
        for idx, nid in enumerate(ordered_deps, start=1):
            lines.append(f"{idx}. `{nid}` -- {topic_by_id[nid].title}")

    lines.append("")
    return "\n".join(lines)


def build_sqlite_index(root: Path, topics: list[Topic]) -> Path:
    build_dir = root / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    db_path = build_dir / "index.sqlite"
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE VIRTUAL TABLE topics_fts USING fts5(
                id,
                title,
                domain,
                kind,
                profiles,
                ecu_families,
                keywords,
                summary_l0,
                l1_body,
                full_body,
                tokenize = 'porter unicode61'
            )
            """
        )
        for t in sorted(topics, key=lambda x: x.id):
            conn.execute(
                "INSERT INTO topics_fts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    t.id,
                    t.title,
                    t.domain,
                    t.kind,
                    " ".join(t.profiles),
                    " ".join(t.ecu_families),
                    " ".join(t.keywords),
                    t.summary_l0,
                    t.l1_body,
                    t.full_body,
                ),
            )
        conn.commit()
    finally:
        conn.close()
    return db_path


def write_compiled_artifacts(root: Path) -> dict[str, Any]:
    domains = load_domains(root)
    topics = load_topics(root)
    graph_obj, report_md, tree_obj = compile_graph_data(domains, topics)

    build_dir = root / "build"
    build_dir.mkdir(parents=True, exist_ok=True)

    (build_dir / "graph.json").write_text(
        json.dumps(graph_obj, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    (build_dir / "GRAPH_REPORT.md").write_text(report_md, encoding="utf-8")
    (build_dir / "tree.json").write_text(
        json.dumps(tree_obj, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    build_sqlite_index(root, topics)
    return graph_obj


# ---------------------------------------------------------------------------
# Bootstrap assembly
# ---------------------------------------------------------------------------


def assemble_bootstrap(root: Path, profile: str) -> str:
    if profile != "all" and profile not in VALID_PROFILE_SET:
        raise ValueError(f"Unknown profile '{profile}'. Valid: all, {', '.join(VALID_PROFILES)}")

    boot_dir = root / "bootstrap"
    parts: list[str] = [
        f"# Engine Calibration KB Bootstrap (profile: {profile})",
        "",
        "Use `python3 tools/kb.py search|show|impact|path|diagnose` to query deeper L1/L2 knowledge on demand.",
    ]

    for fname in CORE_BOOTSTRAP_FILES:
        fpath = boot_dir / fname
        if fpath.exists():
            parts.extend(["", "---", "", fpath.read_text(encoding="utf-8").strip()])

    selected_profiles = list(VALID_PROFILES) if profile == "all" else [profile]
    for prof in selected_profiles:
        pfile = boot_dir / "profiles" / f"{prof}.md"
        if pfile.exists():
            parts.extend(["", "---", "", pfile.read_text(encoding="utf-8").strip()])

    # Dynamic compact routing map (domains + top graph hubs for profile)
    domains = load_domains(root)
    topics = load_topics(root)
    filtered_domains = [
        d for d in domains if profile == "all" or profile in d.get("profiles", [])
    ]
    filtered_topics = [
        t for t in topics if profile == "all" or profile in t.profiles
    ]
    topics_by_domain: dict[str, list[Topic]] = collections.defaultdict(list)
    for t in filtered_topics:
        topics_by_domain[t.domain].append(t)

    routing_lines = [
        "",
        "---",
        "",
        "## Routing Map & CLI Quick Commands",
        "- `python3 tools/kb.py search \"<query>\"` -- FTS5 + graph PPR multi-hop search",
        "- `python3 tools/kb.py show <id> --level l1|l2` -- inspect topic invariants (L1) or full card (L2)",
        "- `python3 tools/kb.py impact <id>` -- trace physical & calibration blast radius",
        "- `python3 tools/kb.py path <from_id> <to_id>` -- trace causal chain between two topics",
        "- `python3 tools/kb.py diagnose \"<symptom>\"` -- reverse-trace root causes for log/drivability issues",
        "",
        "| Domain | Topics | Scope |",
        "|---|---|---|",
    ]
    for dom in filtered_domains:
        d_id = dom["id"]
        count = len(topics_by_domain.get(d_id, []))
        routing_lines.append(f"| `{d_id}` | {count} | {dom['summary']} |")

    if filtered_topics:
        _, _, undirected = build_adjacency(filtered_topics)
        pr = compute_pagerank(undirected)
        top_hubs = sorted(
            filtered_topics, key=lambda t: (-pr.get(t.id, 0.0), t.id)
        )[:8]
        routing_lines.extend(["", "### Top Graph Hubs (God Nodes)"])
        for hub in top_hubs:
            routing_lines.append(f"- `{hub.id}` (`{hub.domain}`): {hub.summary_l0}")

    parts.extend(routing_lines)
    parts.append("")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Search (FTS5 + Personalized PageRank), Impact, Path, Diagnose, Show
# ---------------------------------------------------------------------------


def extract_query_tokens(raw_query: str) -> list[str]:
    raw_tokens = re.findall(r"[A-Za-z0-9_]+", raw_query.lower())
    filtered = [tok for tok in raw_tokens if tok not in SEARCH_STOPWORDS and len(tok) >= 2]
    if filtered:
        return filtered
    return [tok for tok in raw_tokens if len(tok) >= 1]


def sanitize_fts_query(raw_query: str) -> str:
    tokens = extract_query_tokens(raw_query)
    if not tokens:
        return ""
    return " OR ".join(f'"{tok}"*' for tok in tokens)


def ensure_index(root: Path, topics: list[Topic]) -> Path:
    db_path = root / "build" / "index.sqlite"
    if not db_path.exists():
        build_sqlite_index(root, topics)
    return db_path


def search_kb(
    root: Path,
    query: str,
    profile: str = "all",
    limit: int = 8,
    expand_hops: int = 5,
) -> dict[str, Any]:
    topics = load_topics(root)
    if not topics:
        return {"query": query, "direct": [], "expanded": []}

    topic_by_id = {t.id: t for t in topics}
    allowed_ids = {
        t.id for t in topics if profile == "all" or profile in t.profiles
    }

    db_path = ensure_index(root, topics)
    q_tokens = extract_query_tokens(query)
    uniq_tokens = list(dict.fromkeys(q_tokens))
    fts_q = sanitize_fts_query(query)
    direct_hits: list[tuple[str, float]] = []

    if fts_q:
        conn = sqlite3.connect(db_path)
        try:
            rows = conn.execute(
                """
                SELECT id, bm25(topics_fts, 10.0, 8.0, 3.0, 2.0, 1.0, 4.0, 8.0, 5.0, 3.0, 1.0) AS score
                FROM topics_fts
                WHERE topics_fts MATCH ?
                ORDER BY score ASC
                LIMIT ?
                """,
                (fts_q, max(limit * 4, 25)),
            ).fetchall()
            for tid, score in rows:
                if tid in allowed_ids:
                    t = topic_by_id[tid]
                    base = float(-score)
                    if uniq_tokens:
                        head_hay = " ".join([t.id, t.title, " ".join(t.keywords)]).lower()
                        body_hay = " ".join([head_hay, t.summary_l0, t.l1_body]).lower()
                        head_hits = sum(
                            1 for tok in uniq_tokens if re.search(rf"\b{re.escape(tok)}", head_hay)
                        )
                        body_hits = sum(
                            1 for tok in uniq_tokens if re.search(rf"\b{re.escape(tok)}", body_hay)
                        )
                        coverage = body_hits / len(uniq_tokens)
                        head_cov = head_hits / len(uniq_tokens)
                        adjusted = base * (1.0 + 0.6 * coverage + 0.5 * head_cov)
                    else:
                        adjusted = base
                    direct_hits.append((tid, adjusted))
            direct_hits.sort(key=lambda x: (-x[1], x[0]))
        finally:
            conn.close()

    # Fallback substring scan if FTS returned nothing
    if not direct_hits:
        tokens = [tok for tok in uniq_tokens if len(tok) >= 2]
        for t in topics:
            if t.id not in allowed_ids:
                continue
            hay = " ".join(
                [t.id, t.title, t.summary_l0, " ".join(t.keywords), t.full_body]
            ).lower()
            matches = sum(1 for tok in tokens if tok in hay)
            if matches > 0:
                direct_hits.append((t.id, float(matches)))
        direct_hits.sort(key=lambda x: (-x[1], x[0]))

    direct_hits = direct_hits[:limit]
    direct_ids = {tid for tid, _ in direct_hits}

    # Graph expansion via Personalized PageRank (HippoRAG pattern)
    outgoing, incoming, undirected = build_adjacency(topics)
    expanded: list[dict[str, Any]] = []
    if direct_hits:
        # Convert BM25 magnitudes to positive personalization weights
        min_s = min(s for _, s in direct_hits)
        pers = {
            tid: (score - min_s + 1.0) for tid, score in direct_hits
        }
        ppr = compute_pagerank(undirected, damping=0.65, iterations=30, personalization=pers)
        candidates = [
            (tid, score)
            for tid, score in ppr.items()
            if tid not in direct_ids and tid in allowed_ids and score > 0.0
        ]
        candidates.sort(key=lambda x: (-x[1], x[0]))

        for tid, score in candidates[:expand_hops]:
            # Find an explanatory edge from/to any direct hit if 1-hop
            link_note = "multi-hop graph neighbor"
            for e in outgoing[tid]:
                if e.target in direct_ids:
                    link_note = f"{tid} --[{e.type}]--> {e.target}: {e.note}"
                    break
            else:
                for e in incoming[tid]:
                    if e.source in direct_ids:
                        link_note = f"{e.source} --[{e.type}]--> {tid}: {e.note}"
                        break
            t = topic_by_id[tid]
            expanded.append(
                {
                    "id": t.id,
                    "title": t.title,
                    "domain": t.domain,
                    "kind": t.kind,
                    "ppr_score": round(score, 5),
                    "summary_l0": t.summary_l0,
                    "via": link_note,
                }
            )

    return {
        "query": query,
        "direct": [
            {
                "id": tid,
                "title": topic_by_id[tid].title,
                "domain": topic_by_id[tid].domain,
                "kind": topic_by_id[tid].kind,
                "score": round(score, 4),
                "summary_l0": topic_by_id[tid].summary_l0,
            }
            for tid, score in direct_hits
        ],
        "expanded": expanded,
    }


def trace_impact(root: Path, node_id: str, max_depth: int = 3) -> dict[str, Any]:
    topics = load_topics(root)
    topic_by_id = {t.id: t for t in topics}
    if node_id not in topic_by_id:
        raise KeyError(f"Topic '{node_id}' not found")

    outgoing, incoming, _ = build_adjacency(topics)
    visited = {node_id}
    queue: collections.deque[tuple[str, int]] = collections.deque([(node_id, 0)])
    impacts: list[dict[str, Any]] = []

    while queue:
        cur, depth = queue.popleft()
        if depth >= max_depth:
            continue
        # Outgoing physical/symptom effects
        step_edges: list[tuple[str, str, str, str]] = []
        for e in outgoing[cur]:
            if e.type in ("affects", "causes_symptom", "tradeoff_with"):
                step_edges.append((e.target, e.type, "outgoing", e.note))
        # Incoming dependencies/constraints (if cur changes, dependents/constrained items are impacted)
        for e in incoming[cur]:
            if e.type in ("depends_on", "constrained_by", "implemented_by"):
                step_edges.append((e.source, f"inverse:{e.type}", "incoming", e.note))

        step_edges.sort(key=lambda x: (x[0], x[1]))
        for nxt, etype, direction, note in step_edges:
            if nxt in visited:
                continue
            visited.add(nxt)
            impacts.append(
                {
                    "depth": depth + 1,
                    "from": cur,
                    "id": nxt,
                    "title": topic_by_id[nxt].title,
                    "domain": topic_by_id[nxt].domain,
                    "kind": topic_by_id[nxt].kind,
                    "relation": etype,
                    "direction": direction,
                    "note": note,
                }
            )
            queue.append((nxt, depth + 1))

    return {
        "root": node_id,
        "title": topic_by_id[node_id].title,
        "max_depth": max_depth,
        "impacted": impacts,
    }


def find_path(root: Path, src: str, dst: str) -> dict[str, Any]:
    topics = load_topics(root)
    topic_by_id = {t.id: t for t in topics}
    for nid in (src, dst):
        if nid not in topic_by_id:
            raise KeyError(f"Topic '{nid}' not found")

    if src == dst:
        return {"from": src, "to": dst, "mode": "trivial", "steps": []}

    outgoing, incoming, _ = build_adjacency(topics)

    def bfs(causal_only: bool) -> list[dict[str, str]] | None:
        visited = {src}
        parent: dict[str, tuple[str, dict[str, str]]] = {}
        q: collections.deque[str] = collections.deque([src])
        while q:
            u = q.popleft()
            neighbors: list[tuple[str, dict[str, str]]] = []
            for e in sorted(outgoing[u], key=lambda x: (x.target, x.type)):
                if causal_only and e.type in ("depends_on", "constrained_by"):
                    continue
                neighbors.append(
                    (
                        e.target,
                        {
                            "from": u,
                            "to": e.target,
                            "arrow": f"--[{e.type}]-->",
                            "type": e.type,
                            "note": e.note,
                        },
                    )
                )
            for e in sorted(incoming[u], key=lambda x: (x.source, x.type)):
                if causal_only and e.type not in ("depends_on", "constrained_by"):
                    continue
                neighbors.append(
                    (
                        e.source,
                        {
                            "from": u,
                            "to": e.source,
                            "arrow": f"<--[{e.type}]--",
                            "type": e.type,
                            "note": e.note,
                        },
                    )
                )
            for v, step in neighbors:
                if v in visited:
                    continue
                visited.add(v)
                parent[v] = (u, step)
                if v == dst:
                    chain: list[dict[str, str]] = []
                    cur = dst
                    while cur != src:
                        prev, st = parent[cur]
                        chain.append(st)
                        cur = prev
                    chain.reverse()
                    return chain
                q.append(v)
        return None

    steps = bfs(causal_only=True)
    mode = "directed"
    if steps is None:
        steps = bfs(causal_only=False)
        mode = "undirected"
    return {
        "from": src,
        "to": dst,
        "mode": mode if steps is not None else "unreachable",
        "steps": steps or [],
    }


def diagnose_symptom(root: Path, query: str) -> dict[str, Any]:
    topics = load_topics(root)
    topic_by_id = {t.id: t for t in topics}
    outgoing, incoming, _ = build_adjacency(topics)

    symptoms = [t for t in topics if t.kind == "symptom"]
    q_low = query.lower().strip()

    matched_symptoms: list[Topic] = []
    if query in topic_by_id and topic_by_id[query].kind == "symptom":
        matched_symptoms = [topic_by_id[query]]
    else:
        tokens = list(dict.fromkeys(extract_query_tokens(q_low)))
        scored: list[tuple[int, Topic]] = []
        for s in symptoms:
            head = " ".join([s.id.replace("_", " "), s.title, " ".join(s.keywords)]).lower()
            l1 = " ".join([s.summary_l0, s.l1_body]).lower()
            full = s.full_body.lower()
            score = 0
            for tok in tokens:
                pat = rf"\b{re.escape(tok)}"
                if re.search(pat, head):
                    score += 4
                elif re.search(pat, l1):
                    score += 2
                elif re.search(pat, full):
                    score += 1
            if score > 0:
                scored.append((score, s))
        scored.sort(key=lambda x: (-x[0], x[1].id))
        matched_symptoms = [s for _, s in scored[:5]]

    results: list[dict[str, Any]] = []
    for sym in matched_symptoms:
        direct_causes: list[dict[str, Any]] = []
        for e in sorted(incoming[sym.id], key=lambda x: x.source):
            if e.type == "causes_symptom":
                cause_topic = topic_by_id[e.source]
                prereqs = [
                    {"id": pe.target, "note": pe.note}
                    for pe in outgoing[cause_topic.id]
                    if pe.type == "depends_on" and pe.target in topic_by_id
                ]
                direct_causes.append(
                    {
                        "id": cause_topic.id,
                        "title": cause_topic.title,
                        "domain": cause_topic.domain,
                        "mechanism": e.note,
                        "verify_first": prereqs,
                    }
                )
        results.append(
            {
                "symptom_id": sym.id,
                "title": sym.title,
                "summary_l0": sym.summary_l0,
                "causes": direct_causes,
            }
        )

    return {"query": query, "matches": results}


# ---------------------------------------------------------------------------
# Validation (`check`)
# ---------------------------------------------------------------------------


def check_kb(root: Path, require_fresh_build: bool = True) -> list[str]:
    errors: list[str] = []

    try:
        domains = load_domains(root)
    except Exception as exc:
        return [f"domains.toml: {exc}"]

    try:
        sources = load_sources(root)
    except Exception as exc:
        return [f"sources.toml: {exc}"]

    domain_ids = {d["id"] for d in domains}
    source_ids = set(sources.keys())

    # Validate bootstrap files exist
    boot_dir = root / "bootstrap"
    for fname in CORE_BOOTSTRAP_FILES:
        if not (boot_dir / fname).exists():
            errors.append(f"Missing core bootstrap file: bootstrap/{fname}")
    for prof in VALID_PROFILES:
        if not (boot_dir / "profiles" / f"{prof}.md").exists():
            errors.append(f"Missing profile bootstrap file: bootstrap/profiles/{prof}.md")

    # Parse and validate all topics
    topics: list[Topic] = []
    seen_ids: dict[str, str] = {}
    topics_dir = root / "topics"
    if topics_dir.exists():
        for path in sorted(p for p in topics_dir.rglob("*.md") if p.is_file()):
            rel_path = path.relative_to(root).as_posix()
            try:
                t = parse_topic_file(path, root)
            except Exception as exc:
                errors.append(str(exc))
                continue
            topics.append(t)

            if not t.id or not re.fullmatch(r"[a-z0-9_]+", t.id):
                errors.append(f"{rel_path}: invalid or missing snake_case id '{t.id}'")
            elif t.id in seen_ids:
                errors.append(f"{rel_path}: duplicate id '{t.id}' (already in {seen_ids[t.id]})")
            else:
                seen_ids[t.id] = rel_path

            if not t.title:
                errors.append(f"{rel_path}: missing title")
            if t.domain not in domain_ids:
                errors.append(f"{rel_path}: unknown domain '{t.domain}'")
            expected_parent = path.parent.name
            if t.domain != expected_parent:
                errors.append(
                    f"{rel_path}: domain '{t.domain}' does not match parent directory '{expected_parent}'"
                )
            if t.kind not in VALID_KINDS:
                errors.append(f"{rel_path}: invalid kind '{t.kind}'")
            if not t.profiles or any(p not in VALID_PROFILE_SET for p in t.profiles):
                errors.append(f"{rel_path}: invalid profiles {t.profiles}")
            if not t.ecu_families or any(f not in VALID_ECU_FAMILIES for f in t.ecu_families):
                errors.append(f"{rel_path}: invalid or empty ecu_families {t.ecu_families}")
            if not t.keywords:
                errors.append(f"{rel_path}: keywords must be non-empty")
            if not t.sources:
                errors.append(f"{rel_path}: sources must be non-empty")
            else:
                for sid in t.sources:
                    if sid not in source_ids:
                        errors.append(f"{rel_path}: unknown source id '{sid}'")
            for cit in t.citations:
                if cit.source not in source_ids:
                    errors.append(f"{rel_path}: citation references unknown source '{cit.source}'")
                elif cit.source not in t.sources:
                    errors.append(
                        f"{rel_path}: citation source '{cit.source}' is missing from topic sources list"
                    )
                if not cit.section or not cit.fact:
                    errors.append(f"{rel_path}: citation for '{cit.source}' must include section and fact")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", t.updated):
                errors.append(f"{rel_path}: updated must be YYYY-MM-DD (got '{t.updated}')")
            if not t.summary_l0:
                errors.append(f"{rel_path}: missing summary_l0")
            elif len(t.summary_l0) > SUMMARY_L0_MAX_CHARS:
                errors.append(
                    f"{rel_path}: summary_l0 exceeds {SUMMARY_L0_MAX_CHARS} chars ({len(t.summary_l0)})"
                )
            if not t.l1_body:
                errors.append(f"{rel_path}: missing '## L1: ...' section")

    # Validate ASCII cleanliness and spark ATDC sign convention across bootstrap + topics
    for scan_dir in (root / "bootstrap", root / "topics"):
        if not scan_dir.exists():
            continue
        for md_path in sorted(p for p in scan_dir.rglob("*.md") if p.is_file()):
            rel_p = md_path.relative_to(root).as_posix()
            raw_txt = md_path.read_text(encoding="utf-8")
            for lineno, line in enumerate(raw_txt.splitlines(), start=1):
                if any(ord(ch) > 127 for ch in line):
                    errors.append(f"{rel_p}:{lineno}: non-ASCII character detected")
                    break
            m_sign = DOUBLE_NEGATIVE_ATDC_RE.search(raw_txt)
            if m_sign:
                errors.append(
                    f"{rel_p}: double-negative ATDC angle '{m_sign.group(0)}' (use positive deg ATDC or negative deg BTDC)"
                )

    # Validate edges, duplicates, symptom/platform links & DAG acyclicity
    id_set = set(seen_ids.keys())
    seen_edge_keys: set[tuple[str, str, str]] = set()
    incoming_by_type: dict[str, set[str]] = collections.defaultdict(set)
    for t in topics:
        for e in t.edges:
            if e.type not in VALID_EDGE_TYPES:
                errors.append(f"{t.rel_path}: invalid edge type '{e.type}'")
            if not e.target or e.target not in id_set:
                errors.append(f"{t.rel_path}: dangling edge target '{e.target}'")
            if e.target == t.id:
                errors.append(f"{t.rel_path}: self-loop edge on '{t.id}'")
            if not e.note:
                errors.append(f"{t.rel_path}: edge to '{e.target}' missing note")
            ekey = (t.id, e.target, e.type)
            if ekey in seen_edge_keys:
                errors.append(f"{t.rel_path}: duplicate edge {t.id} --[{e.type}]--> {e.target}")
            seen_edge_keys.add(ekey)
            if e.target in id_set:
                incoming_by_type[e.target].add(e.type)

    for t in topics:
        if t.kind == "symptom" and "causes_symptom" not in incoming_by_type[t.id]:
            errors.append(f"{t.rel_path}: symptom '{t.id}' has no incoming 'causes_symptom' edges")
        if t.kind == "platform" and "implemented_by" not in incoming_by_type[t.id]:
            errors.append(f"{t.rel_path}: platform '{t.id}' has no incoming 'implemented_by' edges")

    _, cycle_nodes = topological_depends_on(topics)
    if cycle_nodes:
        errors.append(f"depends_on cycle detected involving: {', '.join(cycle_nodes)}")

    # Validate bootstrap size budgets
    for prof in ("all", *VALID_PROFILES):
        try:
            text = assemble_bootstrap(root, prof)
            size = len(text.encode("utf-8"))
            budget = BOOTSTRAP_ALL_BUDGET_BYTES if prof == "all" else BOOTSTRAP_SINGLE_BUDGET_BYTES
            if size > budget:
                errors.append(
                    f"Bootstrap profile '{prof}' exceeds budget: {size} bytes > {budget} bytes"
                )
        except Exception as exc:
            errors.append(f"Bootstrap profile '{prof}' failed: {exc}")

    # Validate compiled artifacts freshness
    if require_fresh_build and not errors:
        graph_obj, report_md, tree_obj = compile_graph_data(domains, topics)
        expected_files = {
            "graph.json": json.dumps(graph_obj, indent=2, ensure_ascii=True) + "\n",
            "GRAPH_REPORT.md": report_md,
            "tree.json": json.dumps(tree_obj, indent=2, ensure_ascii=True) + "\n",
        }
        build_dir = root / "build"
        for fname, expected in expected_files.items():
            fpath = build_dir / fname
            if not fpath.exists():
                errors.append(f"Missing compiled artifact: build/{fname} (run `python3 tools/kb.py build`)")
            elif fpath.read_text(encoding="utf-8") != expected:
                errors.append(f"Stale compiled artifact: build/{fname} (run `python3 tools/kb.py build`)")

    return errors


# ---------------------------------------------------------------------------
# CLI formatting and subcommands
# ---------------------------------------------------------------------------


def cmd_build(args: argparse.Namespace, root: Path) -> int:
    graph_obj = write_compiled_artifacts(root)
    stats = graph_obj["stats"]
    print(
        f"Built KB artifacts: {stats['domains']} domains, {stats['topics']} topics, "
        f"{stats['edges']} edges, {stats['communities']} communities -> build/"
    )
    return 0


def cmd_bootstrap(args: argparse.Namespace, root: Path) -> int:
    start_ns = time.time_ns()
    text = assemble_bootstrap(root, args.profile)
    print(text)
    telemetry_mod.record_event(
        root,
        tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["bootstrap"],
        channel="cli",
        start_ns=start_ns,
        attributes={
            "kb.profile": args.profile,
            "kb.response_bytes": len(text.encode("utf-8")),
        },
    )
    return 0


def cmd_search(args: argparse.Namespace, root: Path) -> int:
    start_ns = time.time_ns()
    res = search_kb(root, args.query, profile=args.profile, limit=args.limit, expand_hops=args.expand)
    if args.json:
        out = json.dumps(res, indent=2, ensure_ascii=True)
    else:
        lines: list[str] = [f"Query: {res['query']}", "", "## Direct Matches"]
        if not res["direct"]:
            lines.append("- No direct matches.")
        for item in res["direct"]:
            lines.append(
                f"- `{item['id']}` ({item['domain']} / {item['kind']}, score={item['score']}): "
                f"{item['title']} -- {item['summary_l0']}"
            )
        if res["expanded"]:
            lines.extend(["", "## Graph-Expanded Context (PPR 1-2 hops)"])
            for item in res["expanded"]:
                lines.append(
                    f"- `{item['id']}` ({item['domain']}, ppr={item['ppr_score']}): "
                    f"{item['title']}\n  via: {item['via']}"
                )
        out = "\n".join(lines)
    print(out)
    direct = res.get("direct", [])
    attrs: dict[str, Any] = {
        "kb.query": args.query,
        "kb.profile": args.profile,
        "kb.hit_count": len(direct),
        "kb.expanded_count": len(res.get("expanded", [])),
        "kb.response_bytes": len(out.encode("utf-8")),
    }
    if direct:
        attrs["kb.top_id"] = direct[0]["id"]
        attrs["kb.top_score"] = direct[0]["score"]
    telemetry_mod.record_event(
        root,
        tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["search"],
        channel="cli",
        start_ns=start_ns,
        attributes=attrs,
    )
    return 0


def cmd_show(args: argparse.Namespace, root: Path) -> int:
    start_ns = time.time_ns()
    topics = load_topics(root)
    sources = load_sources(root)
    topic_by_id = {t.id: t for t in topics}
    if args.topic_id not in topic_by_id:
        msg = f"topic '{args.topic_id}' not found."
        print(f"Error: {msg}", file=sys.stderr)
        telemetry_mod.record_event(
            root,
            tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["show"],
            channel="cli",
            start_ns=start_ns,
            is_error=True,
            error_type="KeyError",
            error_message=msg,
            attributes={"kb.topic_id": args.topic_id, "kb.level": args.level},
        )
        return 1
    t = topic_by_id[args.topic_id]
    outgoing, incoming, _ = build_adjacency(topics)

    if args.level == "l0":
        out = f"`{t.id}` [{t.domain} / {t.kind}]: {t.summary_l0}"
        print(out)
        telemetry_mod.record_event(
            root,
            tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["show"],
            channel="cli",
            start_ns=start_ns,
            attributes={
                "kb.topic_id": args.topic_id,
                "kb.level": args.level,
                "kb.response_bytes": len(out.encode("utf-8")),
            },
        )
        return 0

    lines: list[str] = [
        f"# {t.title} (`{t.id}`)",
        (
            f"Domain: `{t.domain}` | Kind: `{t.kind}` | Profiles: `{', '.join(t.profiles)}` | "
            f"Updated: `{t.updated}`"
        ),
        f"ECU Families: `{', '.join(t.ecu_families)}`",
        "",
        t.l1_body if args.level == "l1" else t.full_body,
    ]

    if outgoing[t.id] or incoming[t.id]:
        lines.append("\n## Graph Relations")
        for e in outgoing[t.id]:
            lines.append(f"- `--[{e.type}]-->` `{e.target}`: {e.note}")
        for e in incoming[t.id]:
            lines.append(f"- `<--[{e.type}]--` `{e.source}`: {e.note}")

    if t.citations:
        lines.append("\n## Pinpoint Citations")
        for cit in t.citations:
            lines.append(f"- `{cit.source}` ({cit.section}): {cit.fact}")

    lines.append("\n## Sources")
    for sid in t.sources:
        src = sources.get(sid)
        if src:
            lines.append(f"- `{sid}` ({src['access']}): {src['title']} -- {src['url']}")
        else:
            lines.append(f"- `{sid}`")

    out = "\n".join(lines)
    print(out)
    telemetry_mod.record_event(
        root,
        tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["show"],
        channel="cli",
        start_ns=start_ns,
        attributes={
            "kb.topic_id": args.topic_id,
            "kb.level": args.level,
            "kb.response_bytes": len(out.encode("utf-8")),
        },
    )
    return 0


def cmd_impact(args: argparse.Namespace, root: Path) -> int:
    start_ns = time.time_ns()
    try:
        res = trace_impact(root, args.topic_id, max_depth=args.depth)
    except KeyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        telemetry_mod.record_event(
            root,
            tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["impact"],
            channel="cli",
            start_ns=start_ns,
            is_error=True,
            error_type="KeyError",
            error_message=str(exc),
            attributes={"kb.topic_id": args.topic_id, "kb.depth": args.depth},
        )
        return 1
    if args.json:
        out = json.dumps(res, indent=2, ensure_ascii=True)
    else:
        lines = [f"# Impact Analysis for `{res['root']}` ({res['title']})"]
        if not res["impacted"]:
            lines.append("- No downstream impacts found.")
        for item in res["impacted"]:
            indent = "  " * (item["depth"] - 1)
            lines.append(
                f"{indent}- [hop {item['depth']}] `{item['id']}` ({item['domain']} / {item['kind']}) "
                f"via `{item['relation']}` from `{item['from']}`: {item['note']}"
            )
        out = "\n".join(lines)
    print(out)
    telemetry_mod.record_event(
        root,
        tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["impact"],
        channel="cli",
        start_ns=start_ns,
        attributes={
            "kb.topic_id": args.topic_id,
            "kb.depth": args.depth,
            "kb.hit_count": len(res.get("impacted", [])),
            "kb.response_bytes": len(out.encode("utf-8")),
        },
    )
    return 0


def cmd_path(args: argparse.Namespace, root: Path) -> int:
    start_ns = time.time_ns()
    try:
        res = find_path(root, args.from_id, args.to_id)
    except KeyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        telemetry_mod.record_event(
            root,
            tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["path"],
            channel="cli",
            start_ns=start_ns,
            is_error=True,
            error_type="KeyError",
            error_message=str(exc),
            attributes={"kb.from_id": args.from_id, "kb.to_id": args.to_id},
        )
        return 1
    if args.json:
        out = json.dumps(res, indent=2, ensure_ascii=True)
    else:
        lines = [f"# Path: `{res['from']}` -> `{res['to']}` (mode: {res['mode']})"]
        if res["mode"] == "unreachable":
            lines.append("- No path exists between these topics.")
        else:
            for idx, step in enumerate(res["steps"], start=1):
                lines.append(f"{idx}. `{step['from']}` {step['arrow']} `{step['to']}` -- {step['note']}")
        out = "\n".join(lines)
    print(out)
    telemetry_mod.record_event(
        root,
        tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["path"],
        channel="cli",
        start_ns=start_ns,
        attributes={
            "kb.from_id": args.from_id,
            "kb.to_id": args.to_id,
            "kb.path_mode": res.get("mode"),
            "kb.hop_count": len(res.get("steps", [])),
            "kb.response_bytes": len(out.encode("utf-8")),
        },
    )
    return 0


def cmd_diagnose(args: argparse.Namespace, root: Path) -> int:
    start_ns = time.time_ns()
    res = diagnose_symptom(root, args.symptom)
    if args.json:
        out = json.dumps(res, indent=2, ensure_ascii=True)
    else:
        lines = [f"# Symptom Diagnosis: {res['query']}"]
        if not res["matches"]:
            lines.append("- No matching symptom nodes found.")
        for m in res["matches"]:
            lines.append(f"\n## `{m['symptom_id']}` -- {m['title']}")
            lines.append(m["summary_l0"])
            if not m["causes"]:
                lines.append("- No linked root causes yet.")
            for c in m["causes"]:
                lines.append(f"- **Cause:** `{c['id']}` ({c['domain']}) -- {c['mechanism']}")
                if c["verify_first"]:
                    prereqs = ", ".join(f"`{p['id']}`" for p in c["verify_first"])
                    lines.append(f"  Verify prerequisites first: {prereqs}")
        out = "\n".join(lines)
    print(out)
    matches = res.get("matches", [])
    attrs: dict[str, Any] = {
        "kb.query": args.symptom,
        "kb.hit_count": len(matches),
        "kb.response_bytes": len(out.encode("utf-8")),
    }
    if matches:
        attrs["kb.top_id"] = matches[0]["symptom_id"]
    telemetry_mod.record_event(
        root,
        tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["diagnose"],
        channel="cli",
        start_ns=start_ns,
        attributes=attrs,
    )
    return 0


def cmd_list(args: argparse.Namespace, root: Path) -> int:
    start_ns = time.time_ns()
    domains = load_domains(root)
    topics = load_topics(root)
    by_dom: dict[str, list[Topic]] = collections.defaultdict(list)
    for t in topics:
        if args.profile == "all" or args.profile in t.profiles:
            by_dom[t.domain].append(t)

    lines: list[str] = []
    for dom in domains:
        if args.profile != "all" and args.profile not in dom["profiles"]:
            continue
        d_id = dom["id"]
        d_topics = sorted(by_dom.get(d_id, []), key=lambda x: x.id)
        lines.append(f"{d_id} ({len(d_topics)} topics) -- {dom['title']}")
        for t in d_topics:
            lines.append(f"  - {t.id} [{t.kind}]: {t.title}")
    out = "\n".join(lines)
    print(out)
    telemetry_mod.record_event(
        root,
        tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["list"],
        channel="cli",
        start_ns=start_ns,
        attributes={
            "kb.profile": args.profile,
            "kb.response_bytes": len(out.encode("utf-8")),
        },
    )
    return 0


def cmd_sources(args: argparse.Namespace, root: Path) -> int:
    sources = load_sources(root)
    for sid in sorted(sources.keys()):
        s = sources[sid]
        if args.domain and args.domain not in s.get("domains", []):
            continue
        print(f"- {sid} [{s['access']}]: {s['title']} ({s['url']})")
    return 0


def cmd_refs(args: argparse.Namespace, root: Path) -> int:
    sources = load_sources(root)
    action = args.refs_command

    if action == "status":
        rows = refs_mod.refs_status(root, sources)
        print(f"{'SOURCE ID':30s} {'ACCESS':14s} {'FETCH':12s} {'LOCK':13s} {'CACHE':13s} {'FILES':5s} {'TEXT KB':8s}")
        print("-" * 101)
        for r in rows:
            print(
                f"{r['id']:30s} {r['access']:14s} {r['fetch_type']:12s} "
                f"{r['lock_status']:13s} {r['cache_state']:13s} {r['text_files']:5d} {r['text_kb']:8.1f}"
            )
        return 0

    if action == "fetch":
        lock = refs_mod.load_lockfile(root)
        selected: list[str] = []
        for sid in sorted(sources.keys()):
            if args.id and sid != args.id:
                continue
            if args.domain and args.domain not in sources[sid].get("domains", []):
                continue
            selected.append(sid)
        if not selected:
            print("No matching sources selected.", file=sys.stderr)
            return 1

        ok_count = 0
        fail_count = 0
        for sid in selected:
            meta = sources[sid]
            try:
                entry = refs_mod.fetch_source(
                    root,
                    sid,
                    meta,
                    force=args.force,
                    reextract=args.reextract,
                    timeout=args.timeout,
                )
                lock[sid] = entry
                ok_count += 1
                print(
                    f"[OK]   {sid:28s} ({entry['fetch_type']}, {entry['status']}): "
                    f"{entry['text_files']} text files, {entry['text_bytes'] / 1024:.1f} KB"
                )
            except Exception as exc:
                fail_count += 1
                print(f"[FAIL] {sid:28s}: {exc}", file=sys.stderr)

        refs_mod.save_lockfile(root, lock)
        print(f"Updated sources.lock.toml (ok={ok_count}, failed={fail_count}).")
        if fail_count > 0 and (args.strict or ok_count == 0):
            return 1
        return 0

    if action == "verify":
        results = refs_mod.verify_source_urls(sources, only_id=args.id, timeout=args.timeout)
        ok_n = sum(1 for r in results if r["ok"])
        fail_n = len(results) - ok_n
        for r in results:
            tag = "OK  " if r["ok"] else "FAIL"
            code = r["status"] if r["status"] is not None else "ERR"
            extra = f" ({r['error']})" if r["error"] else ""
            print(f"[{tag}] {r['id']:28s} {str(code):4s} {r['url']}{extra}")
        print(f"Verified {len(results)} URL(s): ok={ok_n}, failed={fail_n}.")
        return 1 if fail_n > 0 and args.strict else 0

    if action == "search":
        start_ns = time.time_ns()
        hits = refs_mod.search_raw_texts(root, args.query, source_id=args.id, limit=args.limit)
        if not hits:
            out = "No matches in raw/_text/ (run `python3 tools/kb.py refs fetch` first)."
        else:
            out = "\n".join(
                f"- [{h['source_id']}] {h['file']}:{h['line']}: {h['snippet']}" for h in hits
            )
        print(out)
        attrs: dict[str, Any] = {
            "kb.query": args.query,
            "kb.source_id": args.id,
            "kb.hit_count": len(hits),
            "kb.response_bytes": len(out.encode("utf-8")),
        }
        if hits:
            attrs["kb.top_id"] = hits[0]["source_id"]
        telemetry_mod.record_event(
            root,
            tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["refs_search"],
            channel="cli",
            start_ns=start_ns,
            attributes=attrs,
        )
        return 0

    if action == "coverage":
        domains = load_domains(root)
        rows = refs_mod.refs_coverage(root, domains, sources)
        print(f"{'DOMAIN':26s} {'HEALTH':6s} {'CACHED':8s} {'FILES':6s} {'TEXT KB':9s} SOURCES")
        print("-" * 100)
        for r in rows:
            ratio = f"{r['cached_sources']}/{r['linked_sources']}"
            srcs = ", ".join(r["cached_ids"][:6])
            if len(r["cached_ids"]) > 6:
                srcs += f" (+{len(r['cached_ids']) - 6})"
            print(
                f"{r['domain']:26s} {r['health']:6s} {ratio:8s} {r['text_files']:6d} {r['text_kb']:9.1f} {srcs}"
            )
        return 0

    if action == "links":
        links = refs_mod.extract_links_from_raw(root, args.id, pattern=args.pattern)
        for link in links[: args.limit]:
            print(link)
        print(f"({len(links)} matching link(s) total)")
        return 0

    if action == "probe":
        links = refs_mod.probe_download_links(args.url, pattern=args.pattern, timeout=args.timeout)
        for link in links[: args.limit]:
            print(link)
        print(f"({len(links)} downloadable link(s) found on {args.url})")
        return 0

    return 1


def run_bench(root: Path, bench_path: Path | None = None) -> dict[str, Any]:
    path = bench_path or (root / "bench" / "queries.toml")
    if not path.exists():
        raise FileNotFoundError(f"Benchmark file not found: {path}")
    with path.open("rb") as f:
        spec = tomllib.load(f)

    failures: list[str] = []
    search_total = 0
    search_top1 = 0
    search_top3 = 0
    for case in spec.get("search", []):
        search_total += 1
        q = str(case["query"])
        prof = str(case.get("profile", "all"))
        expected = [str(x) for x in case["expect_top1"]]
        res = search_kb(root, q, profile=prof, limit=5, expand_hops=3)
        direct_ids = [d["id"] for d in res["direct"]]
        hit1 = bool(direct_ids and direct_ids[0] in expected)
        hit3 = any(eid in direct_ids[:3] for eid in expected)
        search_top1 += int(hit1)
        search_top3 += int(hit3)
        if not hit1:
            failures.append(f"[search] '{q}' (profile={prof}): expected top-1 in {expected}, got {direct_ids[:3]}")

    diag_total = 0
    diag_pass = 0
    for case in spec.get("diagnose", []):
        diag_total += 1
        q = str(case["query"])
        exp_sym = str(case["expect_symptom"])
        exp_causes = [str(x) for x in case.get("expect_causes", [])]
        res = diagnose_symptom(root, q)
        matches = res["matches"]
        if not matches or matches[0]["symptom_id"] != exp_sym:
            got_syms = [m["symptom_id"] for m in matches[:3]]
            failures.append(f"[diagnose] '{q}': expected '{exp_sym}', got {got_syms}")
            continue
        cause_ids = {c["id"] for c in matches[0]["causes"]}
        missing = [c for c in exp_causes if c not in cause_ids]
        if missing:
            failures.append(f"[diagnose] '{q}' ({exp_sym}): missing expected causes {missing} (have {sorted(cause_ids)})")
            continue
        diag_pass += 1

    impact_total = 0
    impact_pass = 0
    for case in spec.get("impact", []):
        impact_total += 1
        root_id = str(case["topic"])
        depth = int(case.get("depth", 3))
        expected = [str(x) for x in case["expect_impacted"]]
        res = trace_impact(root, root_id, max_depth=depth)
        got = {item["id"] for item in res["impacted"]}
        missing = [x for x in expected if x not in got]
        if missing:
            failures.append(f"[impact] '{root_id}' (depth={depth}): missing {missing}")
        else:
            impact_pass += 1

    path_total = 0
    path_pass = 0
    for case in spec.get("path", []):
        path_total += 1
        src = str(case["from"])
        dst = str(case["to"])
        max_hops = int(case.get("max_hops", 6))
        res = find_path(root, src, dst)
        if res["mode"] == "unreachable" or len(res["steps"]) > max_hops:
            failures.append(
                f"[path] {src} -> {dst}: mode={res['mode']}, hops={len(res['steps'])} (max {max_hops})"
            )
        else:
            path_pass += 1

    return {
        "passed": len(failures) == 0,
        "search": {"top1": search_top1, "top3": search_top3, "total": search_total},
        "diagnose": {"passed": diag_pass, "total": diag_total},
        "impact": {"passed": impact_pass, "total": impact_total},
        "path": {"passed": path_pass, "total": path_total},
        "failures": failures,
    }


def cmd_bench(args: argparse.Namespace, root: Path) -> int:
    res = run_bench(root, bench_path=args.file)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=True))
    else:
        s = res["search"]
        d = res["diagnose"]
        i = res["impact"]
        p = res["path"]
        status = "PASSED" if res["passed"] else "FAILED"
        print(
            f"KB bench {status}: search top-1={s['top1']}/{s['total']} (top-3={s['top3']}/{s['total']}), "
            f"diagnose={d['passed']}/{d['total']}, impact={i['passed']}/{i['total']}, path={p['passed']}/{p['total']}."
        )
        for fail in res["failures"]:
            print(f"  - {fail}", file=sys.stderr)
    return 0 if res["passed"] else 1


def cmd_calc(args: argparse.Namespace, root: Path) -> int:
    start_ns = time.time_ns()
    calc_name = args.calc_command
    if calc_name == "list":
        if args.json:
            meta = {
                k: {
                    "summary": v["summary"],
                    "required": v["required"],
                    "optional": v["optional"],
                }
                for k, v in sorted(calc_mod.CALCULATORS.items())
            }
            out = json.dumps(meta, indent=2, ensure_ascii=True)
        else:
            lines: list[str] = []
            for k, v in sorted(calc_mod.CALCULATORS.items()):
                req = ", ".join(v["required"])
                opt = ", ".join(v["optional"])
                lines.append(f"- {k}: {v['summary']}")
                lines.append(f"    required: {req} | optional: {opt}")
            out = "\n".join(lines)
        print(out)
        telemetry_mod.record_event(
            root,
            tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["calc"],
            channel="cli",
            start_ns=start_ns,
            attributes={
                "kb.calculator": "list",
                "kb.response_bytes": len(out.encode("utf-8")),
            },
        )
        return 0

    skip = {"command", "calc_command", "func", "json", "root"}
    params = {k: v for k, v in vars(args).items() if k not in skip and v is not None}
    try:
        res = calc_mod.run_calculator(calc_name, params)
    except (KeyError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        telemetry_mod.record_event(
            root,
            tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["calc"],
            channel="cli",
            start_ns=start_ns,
            is_error=True,
            error_type=type(exc).__name__,
            error_message=str(exc),
            attributes={"kb.calculator": calc_name},
        )
        return 1

    if args.json:
        out = json.dumps(res, indent=2, ensure_ascii=True)
    else:
        out = calc_mod.format_calc_markdown(res)
    print(out)
    telemetry_mod.record_event(
        root,
        tool_name=telemetry_mod.CLI_TO_CANONICAL_TOOL["calc"],
        channel="cli",
        start_ns=start_ns,
        attributes={
            "kb.calculator": calc_name,
            "kb.warning_count": len(res.get("warnings", [])),
            "kb.response_bytes": len(out.encode("utf-8")),
        },
    )
    return 0


def cmd_stats(args: argparse.Namespace, root: Path) -> int:
    events = telemetry_mod.load_events(root, days=args.days)
    feedback = telemetry_mod.load_feedback(root, days=args.days)
    all_topic_ids = {t.id for t in load_topics(root)}
    report = telemetry_mod.analyze_usage(
        events,
        days=args.days,
        low_score_threshold=args.low_score,
        all_topic_ids=all_topic_ids,
        feedback=feedback,
    )
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        print(telemetry_mod.format_stats_report(report, gaps_only=args.gaps))
    return 0


def cmd_feedback(args: argparse.Namespace, root: Path) -> int:
    action = args.feedback_command
    if action == "add":
        try:
            entry = telemetry_mod.record_feedback(
                root,
                verdict=args.verdict,
                note=args.note,
                topic_id=args.topic,
                query=args.query,
                channel="cli",
            )
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(entry, indent=2, ensure_ascii=True))
        else:
            print(f"Recorded feedback {entry['id']} [{entry['verdict']}] ({entry['status']}): {entry['note']}")
        return 0

    if action == "list":
        items = telemetry_mod.load_feedback(root, status=args.status, days=args.days)
        if args.json:
            print(json.dumps(items, indent=2, ensure_ascii=True))
            return 0
        if not items:
            print(f"No feedback entries found (status={args.status}).")
            return 0
        for item in items:
            tpart = f" topic=`{item['topic_id']}`" if item.get("topic_id") else ""
            qpart = f" query=`{item['query']}`" if item.get("query") else ""
            res_part = f" (resolved: {item['resolution']})" if item.get("resolution") else ""
            print(
                f"- `{item['id']}` [{item['verdict']} / {item['status']}]{tpart}{qpart}: "
                f"{item['note']}{res_part}"
            )
        return 0

    if action == "resolve":
        try:
            updated = telemetry_mod.resolve_feedback(root, args.id, resolution=args.note)
        except KeyError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(updated, indent=2, ensure_ascii=True))
        else:
            print(f"Resolved feedback {updated['id']}.")
        return 0

    return 1


def cmd_check(args: argparse.Namespace, root: Path) -> int:
    errors = check_kb(root, require_fresh_build=not args.skip_build_check)
    if errors:
        print(f"KB check FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    topics = load_topics(root)
    domains = load_domains(root)
    print(f"KB check PASSED ({len(domains)} domains, {len(topics)} topics, bootstrap budgets OK).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Engine Calibration Knowledge Base CLI")
    p.add_argument("--root", type=Path, default=None, help="Override KB repository root path")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("build", help="Compile graph.json, GRAPH_REPORT.md, tree.json, and index.sqlite")
    sp.set_defaults(func=cmd_build)

    sp = sub.add_parser("bootstrap", help="Output compact startup context for an agent")
    sp.add_argument("--profile", default="all", choices=("all", *VALID_PROFILES))
    sp.set_defaults(func=cmd_bootstrap)

    sp = sub.add_parser("search", help="Search topics with FTS5 BM25 + graph Personalized PageRank")
    sp.add_argument("query", help="Search query string")
    sp.add_argument("--profile", default="all", choices=("all", *VALID_PROFILES))
    sp.add_argument("--limit", type=int, default=8)
    sp.add_argument("--expand", type=int, default=5)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("show", help="Show a topic at L0, L1, or L2 level")
    sp.add_argument("topic_id", help="Topic id")
    sp.add_argument("--level", default="l1", choices=("l0", "l1", "l2"))
    sp.set_defaults(func=cmd_show)

    sp = sub.add_parser("impact", help="Trace physical and calibration impact of changing a topic")
    sp.add_argument("topic_id", help="Topic id")
    sp.add_argument("--depth", type=int, default=3)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_impact)

    sp = sub.add_parser("path", help="Find shortest causal/dependency path between two topics")
    sp.add_argument("from_id", help="Starting topic id")
    sp.add_argument("to_id", help="Target topic id")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_path)

    sp = sub.add_parser("diagnose", help="Reverse-trace root causes for a symptom")
    sp.add_argument("symptom", help="Symptom id or free-text description")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_diagnose)

    sp = sub.add_parser("list", help="List domains and topics")
    sp.add_argument("--profile", default="all", choices=("all", *VALID_PROFILES))
    sp.set_defaults(func=cmd_list)

    sp = sub.add_parser("sources", help="List registered provenance sources")
    sp.add_argument("--domain", default=None, help="Filter by domain id")
    sp.set_defaults(func=cmd_sources)

    sp_refs = sub.add_parser("refs", help="Manage local raw/ reference cache and sources.lock.toml")
    refs_sub = sp_refs.add_subparsers(dest="refs_command", required=True)

    r_status = refs_sub.add_parser("status", help="Show cache and lock status of all sources")
    r_status.set_defaults(func=cmd_refs)

    r_fetch = refs_sub.add_parser("fetch", help="Download open sources into raw/ and update sources.lock.toml")
    r_fetch.add_argument("--id", default=None, help="Fetch only one source id")
    r_fetch.add_argument("--domain", default=None, help="Fetch sources covering a specific domain")
    r_fetch.add_argument("--force", action="store_true", help="Re-download even if cached")
    r_fetch.add_argument("--reextract", action="store_true", help="Re-unpack existing installer in raw/ without re-downloading")
    r_fetch.add_argument("--timeout", type=int, default=30)
    r_fetch.add_argument("--strict", action="store_true", help="Exit non-zero if any source fails")
    r_fetch.set_defaults(func=cmd_refs)

    r_verify = refs_sub.add_parser("verify", help="Verify HTTP reachability of open source URLs")
    r_verify.add_argument("--id", default=None, help="Verify only one source id")
    r_verify.add_argument("--timeout", type=int, default=12)
    r_verify.add_argument("--strict", action="store_true", help="Exit non-zero if any URL fails")
    r_verify.set_defaults(func=cmd_refs)

    r_search = refs_sub.add_parser("search", help="Search extracted plain texts under raw/_text/")
    r_search.add_argument("query", help="Search terms")
    r_search.add_argument("--id", default=None, help="Limit search to one source id")
    r_search.add_argument("--limit", type=int, default=15)
    r_search.set_defaults(func=cmd_refs)

    r_cov = refs_sub.add_parser("coverage", help="Report local reference text coverage per domain")
    r_cov.set_defaults(func=cmd_refs)

    r_links = refs_sub.add_parser("links", help="Extract href links from downloaded raw/<id>/*.html")
    r_links.add_argument("id", help="Source id")
    r_links.add_argument("--pattern", default=None, help="Optional regex filter")
    r_links.add_argument("--limit", type=int, default=60)
    r_links.set_defaults(func=cmd_refs)

    r_probe = refs_sub.add_parser("probe", help="Discover direct PDF/EXE/MSI/ZIP/CHM links on a vendor page")
    r_probe.add_argument("url", help="Vendor downloads page URL")
    r_probe.add_argument("--pattern", default=None, help="Optional regex filter")
    r_probe.add_argument("--timeout", type=int, default=15)
    r_probe.add_argument("--limit", type=int, default=50)
    r_probe.set_defaults(func=cmd_refs)

    sp = sub.add_parser("check", help="Validate schema, links, DAG acyclicity, budgets, and build freshness")
    sp.add_argument("--skip-build-check", action="store_true")
    sp.set_defaults(func=cmd_check)

    sp = sub.add_parser("bench", help="Run retrieval, diagnosis, impact, and path regression benchmarks")
    sp.add_argument("--file", type=Path, default=None, help="Optional path to custom benchmark TOML file")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_bench)

    sp = sub.add_parser("stats", help="Analyze local usage telemetry and KB improvement gaps")
    sp.add_argument("--days", type=int, default=None, help="Limit report to events within the last N days")
    sp.add_argument("--gaps", action="store_true", help="Show only improvement-loop gaps and suggestions")
    sp.add_argument(
        "--low-score",
        type=float,
        default=telemetry_mod.DEFAULT_LOW_SCORE_THRESHOLD,
        help="Top-score threshold below which search hits are flagged as weak",
    )
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_stats)

    sp_fb = sub.add_parser("feedback", help="Record, list, or resolve explicit KB quality feedback")
    fb_sub = sp_fb.add_subparsers(dest="feedback_command", required=True)

    f_add = fb_sub.add_parser("add", help="Record explicit feedback on KB usefulness or gaps")
    f_add.add_argument("--verdict", required=True, choices=telemetry_mod.VALID_FEEDBACK_VERDICTS)
    f_add.add_argument("--note", required=True, help="Short description of the gap, error, or helpful fact")
    f_add.add_argument("--topic", default=None, help="Optional related topic id")
    f_add.add_argument("--query", default=None, help="Optional triggering query or symptom")
    f_add.add_argument("--json", action="store_true")
    f_add.set_defaults(func=cmd_feedback)

    f_list = fb_sub.add_parser("list", help="List recorded feedback entries")
    f_list.add_argument("--status", default="open", choices=("open", "resolved", "all"))
    f_list.add_argument("--days", type=int, default=None, help="Limit to entries within the last N days")
    f_list.add_argument("--json", action="store_true")
    f_list.set_defaults(func=cmd_feedback)

    f_res = fb_sub.add_parser("resolve", help="Mark a feedback item as resolved")
    f_res.add_argument("id", help="Feedback id (e.g., fb_1a2b3c4d)")
    f_res.add_argument("--note", default=None, help="Optional resolution summary")
    f_res.add_argument("--json", action="store_true")
    f_res.set_defaults(func=cmd_feedback)

    sp_calc = sub.add_parser("calc", help="Run physics-grounded calibration engineering calculators")
    calc_sub = sp_calc.add_subparsers(dest="calc_command", required=True)

    c_list = calc_sub.add_parser("list", help="List available calculators and their parameters")
    c_list.add_argument("--json", action="store_true")
    c_list.set_defaults(func=cmd_calc)

    c_kf = calc_sub.add_parser("knock_freq", help="Draper cylinder acoustic knock frequency modes")
    c_kf.add_argument("--bore-mm", type=float, required=True, help="Cylinder bore diameter in mm")
    c_kf.add_argument("--c-sound-m-s", type=float, default=978.0, help="Burned-gas speed of sound in m/s (950-1050)")
    c_kf.add_argument("--json", action="store_true")
    c_kf.set_defaults(func=cmd_calc)

    c_inj = calc_sub.add_parser("injector", help="Injector dP Bernoulli scaling, PW, IDC%%, and Bosch KRKTE")
    c_inj.add_argument("--rated-cc-min", type=float, required=True, help="Rated volumetric flow in cc/min")
    c_inj.add_argument("--dp-rated-bar", type=float, default=3.0, help="Rated differential pressure in bar")
    c_inj.add_argument("--dp-actual-bar", type=float, default=None, help="Actual differential pressure in bar")
    c_inj.add_argument("--rho-fuel-g-cc", type=float, default=0.745, help="Fuel density in g/cc (E0 ~0.745, E85 ~0.782)")
    c_inj.add_argument("--rpm", type=float, default=None, help="Engine speed in RPM (for cycle time / IDC)")
    c_inj.add_argument("--fuel-mg-stroke", type=float, default=None, help="Required fuel mass per cylinder cycle in mg")
    c_inj.add_argument("--dead-time-ms", type=float, default=1.0, help="Injector dead-time (latency) in ms")
    c_inj.add_argument("--spw-adder-ms", type=float, default=0.0, help="Short-pulsewidth adder in ms")
    c_inj.add_argument("--disp-l", type=float, default=None, help="Total engine displacement in liters (for KRKTE)")
    c_inj.add_argument("--cylinders", type=int, default=None, help="Cylinder count (for KRKTE)")
    c_inj.add_argument("--afr-stoich", type=float, default=14.7, help="Stoichiometric AFR (for KRKTE)")
    c_inj.add_argument("--json", action="store_true")
    c_inj.set_defaults(func=cmd_calc)

    c_eth = calc_sub.add_parser("ethanol", help="Flex-fuel E0-E100 blend stoichiometry, density, and flow ratios")
    c_eth.add_argument("--e-pct", type=float, required=True, help="Target ethanol volume percentage (0-100)")
    c_eth.add_argument("--base-pct", type=float, default=0.0, help="Baseline reference ethanol %% (0 for E0, 10 for E10)")
    c_eth.add_argument("--lambda-target", type=float, default=1.0, help="Target lambda")
    c_eth.add_argument("--json", action="store_true")
    c_eth.set_defaults(func=cmd_calc)

    c_air = calc_sub.add_parser("air_mass", help="Cylinder air mass (mg/stroke), load (g/rev, rl%%), and fuel mass")
    c_air.add_argument("--cylinders", type=int, required=True, help="Number of cylinders (4-stroke)")
    c_air.add_argument("--disp-l", type=float, default=None, help="Total displacement in liters")
    c_air.add_argument("--map-kpa", type=float, default=None, help="Manifold absolute pressure in kPa (SD mode)")
    c_air.add_argument("--ve", type=float, default=0.9, help="Volumetric efficiency fraction (e.g., 0.95)")
    c_air.add_argument("--iat-c", type=float, default=30.0, help="Intake air temperature in C")
    c_air.add_argument("--ect-c", type=float, default=None, help="Coolant temperature in C (optional charge-temp blend)")
    c_air.add_argument("--c-blend", type=float, default=0.0, help="ECT charge-temp blend factor (0..1)")
    c_air.add_argument("--maf-g-s", type=float, default=None, help="Measured MAF in g/s (MAF mode)")
    c_air.add_argument("--rpm", type=float, default=None, help="Engine speed in RPM")
    c_air.add_argument("--afr-stoich", type=float, default=14.7, help="Stoichiometric AFR")
    c_air.add_argument("--lambda-target", type=float, default=1.0, help="Target lambda")
    c_air.add_argument("--json", action="store_true")
    c_air.set_defaults(func=cmd_calc)

    c_turbo = calc_sub.add_parser("turbo", help="Compressor PR, outlet temp, intercooler outlet, and corrected flow")
    c_turbo.add_argument("--map-kpa", type=float, required=True, help="Target intake manifold absolute pressure in kPa")
    c_turbo.add_argument("--baro-kpa", type=float, default=101.325, help="Ambient barometric pressure in kPa")
    c_turbo.add_argument("--dp-filter-kpa", type=float, default=2.0, help="Air filter/inlet depression in kPa")
    c_turbo.add_argument("--dp-ic-kpa", type=float, default=5.0, help="Intercooler + piping pressure drop in kPa")
    c_turbo.add_argument("--dp-throttle-kpa", type=float, default=0.0, help="Throttle pressure drop in kPa")
    c_turbo.add_argument("--t-in-c", type=float, default=25.0, help="Compressor inlet temperature in C")
    c_turbo.add_argument("--eta-comp", type=float, default=0.72, help="Compressor isentropic efficiency (0..1)")
    c_turbo.add_argument("--eps-ic", type=float, default=0.75, help="Intercooler thermal effectiveness (0..1)")
    c_turbo.add_argument("--t-amb-c", type=float, default=None, help="Ambient temperature across intercooler in C")
    c_turbo.add_argument("--maf-g-s", type=float, default=None, help="Actual mass airflow in g/s (optional)")
    c_turbo.add_argument("--json", action="store_true")
    c_turbo.set_defaults(func=cmd_calc)

    c_eoi = calc_sub.add_parser("diesel_eoi", help="Diesel injection duration [deg], EOI [deg ATDC], and smoke AFR")
    c_eoi.add_argument("--rpm", type=float, required=True, help="Engine speed in RPM")
    c_eoi.add_argument("--duration-us", type=float, required=True, help="Energizing duration in microseconds")
    c_eoi.add_argument("--soi-btdc", type=float, required=True, help="Start of injection in deg BTDC (positive = BTDC)")
    c_eoi.add_argument("--iq-mg", type=float, default=None, help="Injected fuel quantity in mg/stroke")
    c_eoi.add_argument("--cylinders", type=int, default=4, help="Number of cylinders")
    c_eoi.add_argument("--bsfc-g-kwh", type=float, default=215.0, help="Assumed diesel BSFC in g/(kW*h)")
    c_eoi.add_argument("--air-mg-stroke", type=float, default=None, help="Cylinder air mass in mg/stroke for smoke AFR")
    c_eoi.add_argument("--json", action="store_true")
    c_eoi.set_defaults(func=cmd_calc)

    c_maf = calc_sub.add_parser("maf_scale", help="MAF housing diameter area-ratio scaling estimate")
    c_maf.add_argument("--d-old-mm", type=float, required=True, help="Original MAF housing inner diameter in mm")
    c_maf.add_argument("--d-new-mm", type=float, required=True, help="New MAF housing inner diameter in mm")
    c_maf.add_argument("--maf-old-g-s", type=float, default=None, help="Optional flow point at original diameter in g/s")
    c_maf.add_argument("--json", action="store_true")
    c_maf.set_defaults(func=cmd_calc)

    c_tp = calc_sub.add_parser("torque_power", help="Torque, power (kW/hp/PS), 4-stroke BMEP, and BSFC conversion")
    c_tp.add_argument("--rpm", type=float, required=True, help="Engine speed in RPM")
    c_tp.add_argument("--torque-nm", type=float, default=None, help="Brake torque in Nm")
    c_tp.add_argument("--power-kw", type=float, default=None, help="Brake power in kW")
    c_tp.add_argument("--disp-l", type=float, default=None, help="Total displacement in liters (for BMEP)")
    c_tp.add_argument("--fuel-g-s", type=float, default=None, help="Total fuel flow in g/s (for BSFC)")
    c_tp.add_argument("--json", action="store_true")
    c_tp.set_defaults(func=cmd_calc)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = args.root.resolve() if args.root else default_repo_root()
    return args.func(args, root)


if __name__ == "__main__":
    raise SystemExit(main())
