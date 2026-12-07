#!/usr/bin/env python3
"""Zero-dependency local MCP (Model Context Protocol) server over stdio for engine-calibration-kb.

Requires Python 3.11+ standard library only. Speaks JSON-RPC 2.0 over stdin/stdout
(supporting both newline-delimited JSON-RPC and Content-Length framed messages).
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import calc as calc_mod  # noqa: E402
import kb  # noqa: E402
import refs as refs_mod  # noqa: E402
import telemetry as telemetry_mod  # noqa: E402

SERVER_NAME = "engine-calibration-kb"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"

SERVER_INSTRUCTIONS = (
    "Use progressive disclosure (L0 -> L1 -> L2) instead of reading raw topic files:\n"
    "1. Start calibration, diagnostics, or ECU reverse-engineering tasks with engine_calibration_kb_bootstrap(profile) "
    "(profiles: si, diesel, hev, alt-fuel, motorsport, or all).\n"
    "2. For drivability or datalog symptoms, call engine_calibration_kb_diagnose_symptom(symptom) first to get ranked root "
    "causes and prerequisite checks; for concepts or OEM symbols, call engine_calibration_kb_search_topics(query).\n"
    "3. Inspect topic cards with engine_calibration_kb_get_topic(topic_id, level='l1') for equations, invariants, edges, "
    "and citations; escalate to level='l2' only when deep implementation detail is required.\n"
    "4. Before recommending calibration changes, call engine_calibration_kb_trace_impact(topic_id) or "
    "engine_calibration_kb_find_causal_path(from_id, to_id) to verify downstream coupling and safety constraints.\n"
    "5. Use engine_calibration_kb_calculate(calculator, params) for verified engineering math (knock_freq, injector, ethanol, "
    "air_mass, turbo, diesel_eoi, maf_scale, torque_power) and engine_calibration_kb_search_manuals(query) to verify "
    "pinpoint textbook or OEM manual passages.\n"
    "6. When a lookup reveals a missing topic, weak invariant, or discrepancy against silicon/manuals (or confirms a critical "
    "safety invariant), log it with engine_calibration_kb_log_feedback(verdict, note, topic_id, query)."
)

PROFILE_ENUM = ["all", *kb.VALID_PROFILES]

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "engine_calibration_kb_bootstrap",
        "description": (
            "Return compact O(1) Layer 0 startup context (core calibration invariants, ECU taxonomy, "
            "quick formulas, profile overlay, and domain routing map). Call first at the start of an "
            "ICE/ECU calibration or reverse-engineering task."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "profile": {
                    "type": "string",
                    "enum": PROFILE_ENUM,
                    "default": "all",
                    "description": "Powertrain profile overlay to load.",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_search_topics",
        "description": (
            "Hybrid FTS5 BM25 + graph Personalized PageRank (1-2 hop) search over engine calibration "
            "topics, returning ranked direct matches and graph-expanded neighbors."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Technical search query."},
                "profile": {"type": "string", "enum": PROFILE_ENUM, "default": "all"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 6},
                "expand": {"type": "integer", "minimum": 0, "maximum": 10, "default": 4},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_get_topic",
        "description": (
            "Read a specific calibration topic card at L0 (1-line summary), L1 (core invariants, "
            "equations, graph relations, citations), or L2 (complete technical reference)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic_id": {"type": "string", "description": "Snake-case topic id."},
                "level": {
                    "type": "string",
                    "enum": ["l0", "l1", "l2"],
                    "default": "l1",
                },
            },
            "required": ["topic_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_diagnose_symptom",
        "description": (
            "Reverse-trace a drivability, mechanical, or datalog symptom to ranked physical root "
            "causes and mandatory calibration prerequisites to verify first."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "symptom": {
                    "type": "string",
                    "description": "Symptom topic id or free-text problem description.",
                }
            },
            "required": ["symptom"],
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_trace_impact",
        "description": (
            "Trace downstream physical, control, and symptom blast radius when modifying a topic "
            "or calibration subsystem."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic_id": {"type": "string", "description": "Starting topic id."},
                "depth": {"type": "integer", "minimum": 1, "maximum": 5, "default": 3},
            },
            "required": ["topic_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_find_causal_path",
        "description": "Find the shortest causal or dependency chain between two calibration topics.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "from_id": {"type": "string", "description": "Origin topic id."},
                "to_id": {"type": "string", "description": "Destination topic id."},
            },
            "required": ["from_id", "to_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_list_domains",
        "description": "List calibration domains and topic ids filtered by powertrain profile.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "profile": {"type": "string", "enum": PROFILE_ENUM, "default": "all"}
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_search_manuals",
        "description": (
            "Full-text search across locally extracted primary engineering textbooks and OEM/ECU "
            "manuals under raw/_text/ (Heywood, Bosch, Guzzella, Isermann, Kiencke, MED9.1, etc.)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search terms."},
                "source_id": {
                    "type": "string",
                    "description": "Optional source id from sources.toml to scope search.",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 30, "default": 10},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_calculate",
        "description": (
            "Run physics-grounded engine calibration calculators (knock_freq, injector, ethanol, "
            "air_mass, turbo, diesel_eoi, maf_scale, torque_power) or 'list' to inspect schemas."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "calculator": {
                    "type": "string",
                    "enum": ["list", *sorted(calc_mod.CALCULATORS.keys())],
                    "description": "Calculator name or 'list' to inspect available calculators and parameters.",
                },
                "params": {
                    "type": "object",
                    "description": "Keyword parameters for the chosen calculator (omitted for 'list').",
                    "default": {},
                },
            },
            "required": ["calculator"],
            "additionalProperties": False,
        },
    },
    {
        "name": "engine_calibration_kb_log_feedback",
        "description": (
            "Record explicit KB quality feedback (helpful, partial, missing, or inaccurate) into "
            "the local improvement queue (logs/feedback.jsonl) and optional OTLP logs/metrics."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "verdict": {
                    "type": "string",
                    "enum": list(telemetry_mod.VALID_FEEDBACK_VERDICTS),
                    "description": "Outcome assessment of the KB lookup.",
                },
                "note": {
                    "type": "string",
                    "description": "Concise description of what worked, was missing, or disagreed with hardware/manuals.",
                },
                "topic_id": {
                    "type": "string",
                    "description": "Optional related topic id.",
                },
                "query": {
                    "type": "string",
                    "description": "Optional triggering search query or symptom.",
                },
            },
            "required": ["verdict", "note"],
            "additionalProperties": False,
        },
    },
]

MCP_RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "engine-calibration-kb://bootstrap/all",
        "name": "Full Calibration KB Bootstrap",
        "description": "Core invariants, ECU taxonomy, quick formulas, all profile overlays, and routing map.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "engine-calibration-kb://graph/report",
        "name": "Compiled Knowledge Graph Report",
        "description": "Domain coverage, God nodes, cross-domain bridges, communities, and topological order.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "engine-calibration-kb://domains",
        "name": "Calibration Domains Registry",
        "description": "Canonical JSON listing of all 15 domains and their topic summaries.",
        "mimeType": "application/json",
    },
]


def _render_show(root: Path, topic_id: str, level: str) -> str:
    topics = kb.load_topics(root)
    sources = kb.load_sources(root)
    topic_by_id = {t.id: t for t in topics}
    if topic_id not in topic_by_id:
        raise KeyError(f"Topic '{topic_id}' not found")
    t = topic_by_id[topic_id]
    outgoing, incoming, _ = kb.build_adjacency(topics)

    if level == "l0":
        return f"`{t.id}` [{t.domain} / {t.kind}]: {t.summary_l0}"

    out: list[str] = [
        f"# {t.title} (`{t.id}`)",
        f"Domain: `{t.domain}` | Kind: `{t.kind}` | Profiles: `{', '.join(t.profiles)}` | Updated: `{t.updated}`",
        f"ECU Families: `{', '.join(t.ecu_families)}`",
        "",
        t.l1_body if level == "l1" else t.full_body,
    ]
    if outgoing[t.id] or incoming[t.id]:
        out.append("\n## Graph Relations")
        for e in outgoing[t.id]:
            out.append(f"- `--[{e.type}]-->` `{e.target}`: {e.note}")
        for e in incoming[t.id]:
            out.append(f"- `<--[{e.type}]--` `{e.source}`: {e.note}")
    if t.citations:
        out.append("\n## Pinpoint Citations")
        for cit in t.citations:
            out.append(f"- `{cit.source}` ({cit.section}): {cit.fact}")
    out.append("\n## Sources")
    for sid in t.sources:
        src = sources.get(sid)
        if src:
            out.append(f"- `{sid}` ({src['access']}): {src['title']} -- {src['url']}")
        else:
            out.append(f"- `{sid}`")
    return "\n".join(out)


def _render_list(root: Path, profile: str) -> str:
    domains = kb.load_domains(root)
    topics = kb.load_topics(root)
    by_dom: dict[str, list[kb.Topic]] = {}
    for t in topics:
        if profile == "all" or profile in t.profiles:
            by_dom.setdefault(t.domain, []).append(t)
    lines: list[str] = []
    for dom in domains:
        if profile != "all" and profile not in dom["profiles"]:
            continue
        d_id = dom["id"]
        d_topics = sorted(by_dom.get(d_id, []), key=lambda x: x.id)
        lines.append(f"{d_id} ({len(d_topics)} topics) -- {dom['title']}")
        for t in d_topics:
            lines.append(f"  - {t.id} [{t.kind}]: {t.title}")
    return "\n".join(lines)


def dispatch_tool(root: Path, name: str, arguments: dict[str, Any]) -> tuple[str, bool]:
    start_ns = time.time_ns()
    attrs: dict[str, Any] = {}
    err_type: str | None = None
    err_msg: str | None = None
    text = ""
    is_error = False

    try:
        if name == "engine_calibration_kb_bootstrap":
            profile = str(arguments.get("profile", "all"))
            attrs["kb.profile"] = profile
            text = kb.assemble_bootstrap(root, profile)

        elif name == "engine_calibration_kb_search_topics":
            query = str(arguments["query"])
            profile = str(arguments.get("profile", "all"))
            limit = int(arguments.get("limit", 6))
            expand = int(arguments.get("expand", 4))
            attrs["kb.query"] = query
            attrs["kb.profile"] = profile
            res = kb.search_kb(root, query, profile=profile, limit=limit, expand_hops=expand)
            direct = res.get("direct", [])
            attrs["kb.hit_count"] = len(direct)
            attrs["kb.expanded_count"] = len(res.get("expanded", []))
            if direct:
                attrs["kb.top_id"] = direct[0]["id"]
                attrs["kb.top_score"] = direct[0]["score"]
            text = json.dumps(res, indent=2, ensure_ascii=True)

        elif name == "engine_calibration_kb_get_topic":
            topic_id = str(arguments["topic_id"])
            level = str(arguments.get("level", "l1"))
            attrs["kb.topic_id"] = topic_id
            attrs["kb.level"] = level
            if level not in ("l0", "l1", "l2"):
                text = f"Invalid level '{level}'. Expected l0, l1, or l2."
                is_error = True
                err_type = "ValueError"
                err_msg = text
            else:
                text = _render_show(root, topic_id, level)

        elif name == "engine_calibration_kb_diagnose_symptom":
            symptom = str(arguments["symptom"])
            attrs["kb.query"] = symptom
            res = kb.diagnose_symptom(root, symptom)
            matches = res.get("matches", [])
            attrs["kb.hit_count"] = len(matches)
            if matches:
                attrs["kb.top_id"] = matches[0]["symptom_id"]
            text = json.dumps(res, indent=2, ensure_ascii=True)

        elif name == "engine_calibration_kb_trace_impact":
            topic_id = str(arguments["topic_id"])
            depth = int(arguments.get("depth", 3))
            attrs["kb.topic_id"] = topic_id
            attrs["kb.depth"] = depth
            res = kb.trace_impact(root, topic_id, max_depth=depth)
            attrs["kb.hit_count"] = len(res.get("impacted", []))
            text = json.dumps(res, indent=2, ensure_ascii=True)

        elif name == "engine_calibration_kb_find_causal_path":
            from_id = str(arguments["from_id"])
            to_id = str(arguments["to_id"])
            attrs["kb.from_id"] = from_id
            attrs["kb.to_id"] = to_id
            res = kb.find_path(root, from_id, to_id)
            attrs["kb.path_mode"] = res.get("mode")
            attrs["kb.hop_count"] = len(res.get("steps", []))
            text = json.dumps(res, indent=2, ensure_ascii=True)

        elif name == "engine_calibration_kb_list_domains":
            profile = str(arguments.get("profile", "all"))
            attrs["kb.profile"] = profile
            text = _render_list(root, profile)

        elif name == "engine_calibration_kb_search_manuals":
            query = str(arguments["query"])
            source_id = arguments.get("source_id")
            if source_id is not None:
                source_id = str(source_id) or None
            limit = int(arguments.get("limit", 10))
            attrs["kb.query"] = query
            attrs["kb.source_id"] = source_id
            hits = refs_mod.search_raw_texts(root, query, source_id=source_id, limit=limit)
            attrs["kb.hit_count"] = len(hits)
            if hits:
                attrs["kb.top_id"] = hits[0]["source_id"]
            text = json.dumps({"query": query, "hits": hits}, indent=2, ensure_ascii=True)

        elif name == "engine_calibration_kb_calculate":
            calc_name = str(arguments["calculator"])
            attrs["kb.calculator"] = calc_name
            if calc_name == "list":
                meta = {
                    k: {
                        "summary": v["summary"],
                        "required": v["required"],
                        "optional": v["optional"],
                    }
                    for k, v in sorted(calc_mod.CALCULATORS.items())
                }
                text = json.dumps(meta, indent=2, ensure_ascii=True)
            else:
                params = arguments.get("params") or {}
                if not isinstance(params, dict):
                    text = "params must be a JSON object."
                    is_error = True
                    err_type = "TypeError"
                    err_msg = text
                else:
                    res = calc_mod.run_calculator(calc_name, params)
                    attrs["kb.warning_count"] = len(res.get("warnings", []))
                    text = json.dumps(res, indent=2, ensure_ascii=True)

        elif name == "engine_calibration_kb_log_feedback":
            verdict = str(arguments["verdict"])
            note = str(arguments["note"])
            topic_id = arguments.get("topic_id")
            query = arguments.get("query")
            attrs["kb.feedback_verdict"] = verdict
            if topic_id is not None:
                topic_id = str(topic_id) or None
                attrs["kb.topic_id"] = topic_id
            if query is not None:
                query = str(query) or None
                attrs["kb.query"] = query
            entry = telemetry_mod.record_feedback(
                root,
                verdict=verdict,
                note=note,
                topic_id=topic_id,
                query=query,
                channel="mcp",
                background_otlp=True,
            )
            attrs["kb.feedback_id"] = entry["id"]
            text = json.dumps(entry, indent=2, ensure_ascii=True)

        else:
            text = f"Unknown tool: {name}"
            is_error = True
            err_type = "UnknownTool"
            err_msg = text

    except Exception as exc:
        text = f"Error executing {name}: {exc}"
        is_error = True
        err_type = type(exc).__name__
        err_msg = str(exc)

    attrs["kb.response_bytes"] = len(text.encode("utf-8"))
    telemetry_mod.record_event(
        root,
        tool_name=name,
        channel="mcp",
        start_ns=start_ns,
        is_error=is_error,
        error_type=err_type,
        error_message=err_msg,
        attributes=attrs,
        background_otlp=True,
    )
    return text, is_error


def read_resource(root: Path, uri: str) -> dict[str, Any]:
    if uri == "engine-calibration-kb://bootstrap/all":
        return {
            "uri": uri,
            "mimeType": "text/markdown",
            "text": kb.assemble_bootstrap(root, "all"),
        }
    if uri == "engine-calibration-kb://graph/report":
        report_path = root / "build" / "GRAPH_REPORT.md"
        if not report_path.exists():
            kb.write_compiled_artifacts(root)
        return {
            "uri": uri,
            "mimeType": "text/markdown",
            "text": report_path.read_text(encoding="utf-8"),
        }
    if uri == "engine-calibration-kb://domains":
        tree_path = root / "build" / "tree.json"
        if not tree_path.exists():
            kb.write_compiled_artifacts(root)
        return {
            "uri": uri,
            "mimeType": "application/json",
            "text": tree_path.read_text(encoding="utf-8"),
        }
    raise KeyError(f"Unknown resource URI: {uri}")


def handle_request(msg: dict[str, Any], root: Path) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request and return a response dict (or None for notifications)."""
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if not isinstance(method, str):
        if req_id is None:
            return None
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32600, "message": "Invalid Request"},
        }

    # Notifications (no id) require no response
    if req_id is None:
        return None

    if method == "initialize":
        client_ver = params.get("protocolVersion")
        proto = str(client_ver) if isinstance(client_ver, str) and client_ver else PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": proto,
                "capabilities": {
                    "tools": {},
                    "resources": {},
                },
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": SERVER_VERSION,
                },
                "instructions": SERVER_INSTRUCTIONS,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Tool arguments must be an object"},
            }
        text, is_error = dispatch_tool(root, tool_name, arguments)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": text}],
                "isError": is_error,
            },
        }

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": MCP_RESOURCES}}

    if method == "resources/read":
        uri = str(params.get("uri", ""))
        start_ns = time.time_ns()
        try:
            item = read_resource(root, uri)
            telemetry_mod.record_event(
                root,
                tool_name="resources/read",
                operation="read_resource",
                channel="mcp",
                start_ns=start_ns,
                attributes={
                    "kb.resource_uri": uri,
                    "kb.response_bytes": len(str(item.get("text", "")).encode("utf-8")),
                },
                background_otlp=True,
            )
            return {"jsonrpc": "2.0", "id": req_id, "result": {"contents": [item]}}
        except KeyError as exc:
            telemetry_mod.record_event(
                root,
                tool_name="resources/read",
                operation="read_resource",
                channel="mcp",
                start_ns=start_ns,
                is_error=True,
                error_type="KeyError",
                error_message=str(exc),
                attributes={"kb.resource_uri": uri},
                background_otlp=True,
            )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": str(exc)},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def _read_message(stream: io.BufferedReader) -> tuple[dict[str, Any] | None, str]:
    """Read one JSON-RPC message; returns (parsed_dict_or_None, framing_mode)."""
    while True:
        raw_line = stream.readline()
        if not raw_line:
            return None, "jsonl"
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr = stream.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body = stream.read(length)
            return json.loads(body.decode("utf-8")), "lsp"
        return json.loads(stripped.decode("utf-8")), "jsonl"


def _write_message(stream: io.BufferedWriter, payload: dict[str, Any], framing: str) -> None:
    encoded = json.dumps(payload, ensure_ascii=True).encode("utf-8")
    if framing == "lsp":
        header = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii")
        stream.write(header + encoded)
    else:
        stream.write(encoded + b"\n")
    stream.flush()


def serve_stdio(root: Path) -> int:
    in_stream = sys.stdin.buffer
    out_stream = sys.stdout.buffer
    while True:
        try:
            msg, framing = _read_message(in_stream)
        except Exception as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            _write_message(out_stream, err, "jsonl")
            continue
        if msg is None:
            break
        resp = handle_request(msg, root)
        if resp is not None:
            _write_message(out_stream, resp, framing)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local MCP stdio server for engine-calibration-kb")
    parser.add_argument("--root", type=Path, default=None, help="Override KB repository root path")
    args = parser.parse_args(argv)
    root = args.root.resolve() if args.root else kb.default_repo_root()
    return serve_stdio(root)


if __name__ == "__main__":
    raise SystemExit(main())
