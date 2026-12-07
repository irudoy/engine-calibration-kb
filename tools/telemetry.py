#!/usr/bin/env python3
"""Zero-dependency local usage telemetry and optional OTLP/HTTP JSON exporter.

Records tool and CLI invocations to local JSONL (`logs/usage.jsonl`) using
OpenTelemetry GenAI Semantic Conventions (`gen_ai.*`) plus KB-specific quality
signals (`kb.*`), and optionally exports standard OTLP/HTTP JSON trace spans
when `OTEL_EXPORTER_OTLP_ENDPOINT` or `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` is
configured.

Requires Python 3.11+ standard library only. Never raises on I/O or network
errors so telemetry cannot break or stall normal KB operations.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import math
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

TELEMETRY_SCHEMA_VERSION = 1
SERVICE_VERSION = "1.0.0"
SCOPE_NAME = "engine_calibration_kb.telemetry"
DEFAULT_SERVICE_NAME = "engine-calibration-kb"
DEFAULT_OTLP_TIMEOUT_S = 1.5
DEFAULT_LOW_SCORE_THRESHOLD = 4.0

_WRITE_LOCK = threading.Lock()
_PROCESS_SESSION_ID = secrets.token_hex(8)
_TRACEPARENT_RE = re.compile(r"^[0-9a-f]{2}-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$")

CLI_TO_CANONICAL_TOOL: dict[str, str] = {
    "bootstrap": "engine_calibration_kb_bootstrap",
    "search": "engine_calibration_kb_search_topics",
    "show": "engine_calibration_kb_get_topic",
    "diagnose": "engine_calibration_kb_diagnose_symptom",
    "impact": "engine_calibration_kb_trace_impact",
    "path": "engine_calibration_kb_find_causal_path",
    "list": "engine_calibration_kb_list_domains",
    "refs_search": "engine_calibration_kb_search_manuals",
    "calc": "engine_calibration_kb_calculate",
}


def is_enabled() -> bool:
    raw = os.environ.get("ENGINE_KB_TELEMETRY", "1").strip().lower()
    return raw not in ("0", "false", "off", "no")


def get_session_id() -> str:
    env_sid = os.environ.get("ENGINE_KB_SESSION_ID") or os.environ.get("OTEL_SESSION_ID")
    if env_sid and env_sid.strip():
        return env_sid.strip()
    return _PROCESS_SESSION_ID


def resolve_log_path(root: Path) -> Path:
    override = os.environ.get("ENGINE_KB_TELEMETRY_PATH", "").strip()
    if override:
        p = Path(override)
        return p if p.is_absolute() else (root / p)
    return root / "logs" / "usage.jsonl"


def parse_traceparent(raw: str | None) -> tuple[str | None, str | None]:
    """Parse W3C traceparent header -> (trace_id, parent_span_id) or (None, None)."""
    if not raw:
        return None, None
    m = _TRACEPARENT_RE.match(raw.strip().lower())
    if not m:
        return None, None
    trace_id, parent_span_id = m.group(1), m.group(2)
    if trace_id == "0" * 32 or parent_span_id == "0" * 16:
        return None, None
    return trace_id, parent_span_id


def parse_kv_env(raw: str | None) -> dict[str, str]:
    """Parse OpenTelemetry comma-separated key=value environment variables."""
    out: dict[str, str] = {}
    if not raw:
        return out
    for part in raw.split(","):
        item = part.strip()
        if not item or "=" not in item:
            continue
        k, v = item.split("=", 1)
        key = urllib.parse.unquote(k.strip())
        val = urllib.parse.unquote(v.strip())
        if key:
            out[key] = val
    return out


def resolve_otlp_traces_endpoint() -> str | None:
    """Resolve OTLP/HTTP traces URL per OpenTelemetry specification."""
    traces_ep = os.environ.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", "").strip()
    if traces_ep:
        return traces_ep
    base_ep = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
    if not base_ep:
        return None
    base_ep = base_ep.rstrip("/")
    if base_ep.endswith("/v1/traces"):
        return base_ep
    return f"{base_ep}/v1/traces"


def resolve_otlp_headers() -> dict[str, str]:
    headers = parse_kv_env(os.environ.get("OTEL_EXPORTER_OTLP_HEADERS"))
    headers.update(parse_kv_env(os.environ.get("OTEL_EXPORTER_OTLP_TRACES_HEADERS")))
    return headers


def resolve_service_name() -> str:
    raw = os.environ.get("OTEL_SERVICE_NAME", "").strip()
    return raw or DEFAULT_SERVICE_NAME


def resolve_otlp_timeout() -> float:
    raw = os.environ.get("ENGINE_KB_OTLP_TIMEOUT", "").strip()
    if raw:
        try:
            val = float(raw)
            if val > 0.0:
                return val
        except ValueError:
            pass
    return DEFAULT_OTLP_TIMEOUT_S


def _otel_attr(key: str, value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return {"key": key, "value": {"boolValue": value}}
    if isinstance(value, int):
        return {"key": key, "value": {"intValue": str(value)}}
    if isinstance(value, float):
        return {"key": key, "value": {"doubleValue": value}}
    return {"key": key, "value": {"stringValue": str(value)}}


def build_otlp_payload(
    event: dict[str, Any],
    *,
    start_ns: int,
    end_ns: int,
    parent_span_id: str | None = None,
) -> dict[str, Any]:
    """Build an OTLP/HTTP JSON ExportTraceServiceRequest payload for one span."""
    service_name = str(event.get("service.name") or resolve_service_name())
    res_attrs_map: dict[str, str] = {
        "service.name": service_name,
        "service.version": SERVICE_VERSION,
    }
    res_attrs_map.update(parse_kv_env(os.environ.get("OTEL_RESOURCE_ATTRIBUTES")))
    resource_attributes = [
        {"key": k, "value": {"stringValue": v}} for k, v in res_attrs_map.items()
    ]

    op_name = str(event.get("gen_ai.operation.name", "execute_tool"))
    tool_name = str(event.get("gen_ai.tool.name", "unknown"))
    span_name = f"{op_name} {tool_name}"
    channel = str(event.get("kb.channel", "cli"))
    # OTLP SpanKind: 1 = INTERNAL, 2 = SERVER
    span_kind = 2 if channel == "mcp" else 1

    skip_keys = {
        "schema_version",
        "ts",
        "trace_id",
        "span_id",
        "parent_span_id",
        "service.name",
        "duration_ms",
        "status",
        "error.message",
    }
    span_attributes: list[dict[str, Any]] = []
    for key, val in event.items():
        if key in skip_keys:
            continue
        attr_key = "session.id" if key == "session_id" else key
        entry = _otel_attr(attr_key, val)
        if entry is not None:
            span_attributes.append(entry)

    is_error = event.get("status") == "error"
    status_obj: dict[str, Any] = {"code": 2 if is_error else 1}
    if is_error and event.get("error.message"):
        status_obj["message"] = str(event["error.message"])[:512]

    span: dict[str, Any] = {
        "traceId": str(event["trace_id"]),
        "spanId": str(event["span_id"]),
        "name": span_name,
        "kind": span_kind,
        "startTimeUnixNano": str(start_ns),
        "endTimeUnixNano": str(end_ns),
        "attributes": span_attributes,
        "status": status_obj,
    }
    if parent_span_id:
        span["parentSpanId"] = parent_span_id

    return {
        "resourceSpans": [
            {
                "resource": {"attributes": resource_attributes},
                "scopeSpans": [
                    {
                        "scope": {
                            "name": SCOPE_NAME,
                            "version": SERVICE_VERSION,
                        },
                        "spans": [span],
                    }
                ],
            }
        ]
    }


def export_otlp_span(
    endpoint: str,
    payload: dict[str, Any],
    *,
    headers: dict[str, str] | None = None,
    timeout: float | None = None,
) -> bool:
    """POST one OTLP/HTTP JSON trace payload. Returns True on 2xx, False otherwise."""
    body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
    req_headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(endpoint, data=body, headers=req_headers, method="POST")
    eff_timeout = timeout if timeout is not None else resolve_otlp_timeout()
    try:
        with urllib.request.urlopen(req, timeout=eff_timeout) as resp:
            return 200 <= int(getattr(resp, "status", 200)) < 300
    except Exception:
        return False


def _clean_text(val: Any, max_len: int = 240) -> str | None:
    if val is None:
        return None
    s = " ".join(str(val).split())
    if not s:
        return None
    return s[:max_len]


def record_event(
    root: Path,
    *,
    tool_name: str,
    channel: str,
    start_ns: int,
    end_ns: int | None = None,
    operation: str = "execute_tool",
    is_error: bool = False,
    error_type: str | None = None,
    error_message: str | None = None,
    attributes: dict[str, Any] | None = None,
    background_otlp: bool = False,
) -> dict[str, Any] | None:
    """Append one telemetry event to local JSONL and optionally export via OTLP/HTTP."""
    if not is_enabled():
        return None

    eff_end_ns = end_ns if end_ns is not None else time.time_ns()
    if eff_end_ns < start_ns:
        eff_end_ns = start_ns
    duration_ms = round((eff_end_ns - start_ns) / 1_000_000.0, 2)

    parent_trace_id, parent_span_id = parse_traceparent(os.environ.get("TRACEPARENT"))
    trace_id = parent_trace_id or secrets.token_hex(16)
    span_id = secrets.token_hex(8)
    ts = dt.datetime.fromtimestamp(eff_end_ns / 1_000_000_000.0, tz=dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S.%fZ"
    )

    event: dict[str, Any] = {
        "schema_version": TELEMETRY_SCHEMA_VERSION,
        "ts": ts,
        "trace_id": trace_id,
        "span_id": span_id,
        "session_id": get_session_id(),
        "service.name": resolve_service_name(),
        "gen_ai.operation.name": operation,
        "gen_ai.tool.name": tool_name,
        "duration_ms": duration_ms,
        "status": "error" if is_error else "ok",
        "kb.channel": channel,
    }
    if parent_span_id:
        event["parent_span_id"] = parent_span_id
    if is_error:
        event["error.type"] = error_type or "ToolError"
        cleaned_msg = _clean_text(error_message, max_len=240)
        if cleaned_msg:
            event["error.message"] = cleaned_msg

    if attributes:
        for key, val in attributes.items():
            if val is None:
                continue
            if isinstance(val, str):
                cleaned = _clean_text(val, max_len=240)
                if cleaned is not None:
                    event[key] = cleaned
            else:
                event[key] = val

    # 1. Local JSONL append (fail-silent)
    try:
        log_path = resolve_log_path(root)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event, ensure_ascii=True) + "\n"
        with _WRITE_LOCK:
            with log_path.open("a", encoding="utf-8") as f:
                f.write(line)
    except Exception:
        pass

    # 2. Optional standard OTLP/HTTP JSON export (fail-silent)
    endpoint = resolve_otlp_traces_endpoint()
    if endpoint:
        payload = build_otlp_payload(
            event,
            start_ns=start_ns,
            end_ns=eff_end_ns,
            parent_span_id=parent_span_id,
        )
        headers = resolve_otlp_headers()
        sync_override = os.environ.get("ENGINE_KB_OTLP_SYNC", "").strip().lower() in (
            "1",
            "true",
            "yes",
        )
        if background_otlp and not sync_override:
            t = threading.Thread(
                target=export_otlp_span,
                args=(endpoint, payload),
                kwargs={"headers": headers},
                daemon=True,
            )
            t.start()
        else:
            export_otlp_span(endpoint, payload, headers=headers)

    return event


# ---------------------------------------------------------------------------
# Usage analysis and improvement-loop gap detection
# ---------------------------------------------------------------------------


def _parse_iso_utc(raw: str) -> dt.datetime | None:
    if not raw:
        return None
    s = raw.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * (pct / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(ordered[lo], 2)
    frac = idx - lo
    return round(ordered[lo] + (ordered[hi] - ordered[lo]) * frac, 2)


def load_events(
    root: Path,
    *,
    days: int | None = None,
    now: dt.datetime | None = None,
    log_path: Path | None = None,
) -> list[dict[str, Any]]:
    path = log_path or resolve_log_path(root)
    if not path.exists():
        return []

    cutoff: dt.datetime | None = None
    if days is not None:
        ref_now = now or dt.datetime.now(tz=dt.timezone.utc)
        cutoff = ref_now - dt.timedelta(days=days)

    events: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            if cutoff is not None:
                ts_dt = _parse_iso_utc(str(obj.get("ts", "")))
                if ts_dt is None or ts_dt < cutoff:
                    continue
            events.append(obj)
    return events


def analyze_usage(
    events: list[dict[str, Any]],
    *,
    days: int | None = None,
    low_score_threshold: float = DEFAULT_LOW_SCORE_THRESHOLD,
    all_topic_ids: set[str] | None = None,
) -> dict[str, Any]:
    total = len(events)
    sessions: set[str] = set()
    channels: collections.Counter[str] = collections.Counter()
    latencies: list[float] = []
    total_bytes = 0
    error_count = 0

    tool_calls: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    topic_reads: dict[str, dict[str, int]] = collections.defaultdict(
        lambda: {"total": 0, "l0": 0, "l1": 0, "l2": 0}
    )
    calc_counts: collections.Counter[str] = collections.Counter()

    # Gap accumulators
    zero_hits: dict[tuple[str, str], dict[str, Any]] = {}
    low_scores: dict[tuple[str, str], dict[str, Any]] = {}
    unreachable_paths: dict[tuple[str, str], int] = collections.Counter()
    error_groups: dict[tuple[str, str, str], dict[str, Any]] = {}

    # Session-scoped L1 -> L2 escalation tracking
    session_l1_seen: dict[str, set[str]] = collections.defaultdict(set)
    session_escalated: set[tuple[str, str]] = set()
    l1_reads_by_topic: collections.Counter[str] = collections.Counter()
    l1_to_l2_by_topic: collections.Counter[str] = collections.Counter()

    for ev in events:
        sid = str(ev.get("session_id") or "")
        if sid:
            sessions.add(sid)
        ch = str(ev.get("kb.channel") or "unknown")
        channels[ch] += 1

        dur = ev.get("duration_ms")
        if isinstance(dur, (int, float)):
            latencies.append(float(dur))

        rbytes = ev.get("kb.response_bytes")
        if isinstance(rbytes, int):
            total_bytes += rbytes

        tool = str(ev.get("gen_ai.tool.name") or "unknown")
        tool_calls[tool].append(ev)

        is_err = ev.get("status") == "error"
        if is_err:
            error_count += 1
            err_type = str(ev.get("error.type") or "ToolError")
            target = str(
                ev.get("kb.topic_id")
                or ev.get("kb.calculator")
                or ev.get("kb.query")
                or ev.get("kb.resource_uri")
                or "-"
            )
            ekey = (tool, err_type, target)
            grp = error_groups.setdefault(
                ekey,
                {
                    "tool": tool,
                    "error_type": err_type,
                    "target": target,
                    "count": 0,
                    "sample_message": "",
                },
            )
            grp["count"] += 1
            if not grp["sample_message"] and ev.get("error.message"):
                grp["sample_message"] = str(ev["error.message"])
            continue

        # Successful call domain analytics
        if tool == "engine_calibration_kb_get_topic":
            tid = str(ev.get("kb.topic_id") or "")
            lvl = str(ev.get("kb.level") or "l1")
            if tid:
                topic_reads[tid]["total"] += 1
                if lvl in ("l0", "l1", "l2"):
                    topic_reads[tid][lvl] += 1
                if lvl == "l1":
                    l1_reads_by_topic[tid] += 1
                    if sid:
                        session_l1_seen[sid].add(tid)
                elif lvl == "l2" and sid and tid in session_l1_seen[sid]:
                    if (sid, tid) not in session_escalated:
                        session_escalated.add((sid, tid))
                        l1_to_l2_by_topic[tid] += 1

        elif tool == "engine_calibration_kb_calculate":
            cname = str(ev.get("kb.calculator") or "")
            if cname and cname != "list":
                calc_counts[cname] += 1

        elif tool in (
            "engine_calibration_kb_search_topics",
            "engine_calibration_kb_diagnose_symptom",
            "engine_calibration_kb_search_manuals",
        ):
            query = str(ev.get("kb.query") or "").strip()
            hit_count = ev.get("kb.hit_count")
            top_score = ev.get("kb.top_score")
            top_id = ev.get("kb.top_id")
            if query and isinstance(hit_count, int):
                qkey = (tool, query.lower())
                if hit_count == 0:
                    rec = zero_hits.setdefault(
                        qkey,
                        {
                            "tool": tool,
                            "query": query,
                            "count": 0,
                            "last_ts": str(ev.get("ts") or ""),
                        },
                    )
                    rec["count"] += 1
                    rec["last_ts"] = str(ev.get("ts") or rec["last_ts"])
                elif (
                    tool == "engine_calibration_kb_search_topics"
                    and isinstance(top_score, (int, float))
                    and float(top_score) < low_score_threshold
                ):
                    rec = low_scores.setdefault(
                        qkey,
                        {
                            "tool": tool,
                            "query": query,
                            "count": 0,
                            "score_sum": 0.0,
                            "top_id": str(top_id or ""),
                        },
                    )
                    rec["count"] += 1
                    rec["score_sum"] += float(top_score)
                    if top_id:
                        rec["top_id"] = str(top_id)

        elif tool == "engine_calibration_kb_find_causal_path":
            if ev.get("kb.path_mode") == "unreachable":
                src = str(ev.get("kb.from_id") or "")
                dst = str(ev.get("kb.to_id") or "")
                if src and dst:
                    unreachable_paths[(src, dst)] += 1

    # Summarize by tool
    by_tool: list[dict[str, Any]] = []
    for tname in sorted(tool_calls.keys(), key=lambda k: (-len(tool_calls[k]), k)):
        items = tool_calls[tname]
        t_lats = [float(x["duration_ms"]) for x in items if isinstance(x.get("duration_ms"), (int, float))]
        t_bytes = [int(x["kb.response_bytes"]) for x in items if isinstance(x.get("kb.response_bytes"), int)]
        t_errs = sum(1 for x in items if x.get("status") == "error")
        by_tool.append(
            {
                "tool": tname,
                "calls": len(items),
                "errors": t_errs,
                "avg_ms": round(sum(t_lats) / len(t_lats), 2) if t_lats else 0.0,
                "p95_ms": _percentile(t_lats, 95.0),
                "avg_response_bytes": round(sum(t_bytes) / len(t_bytes)) if t_bytes else 0,
            }
        )

    top_topics: list[dict[str, Any]] = []
    for tid, counts in sorted(topic_reads.items(), key=lambda kv: (-kv[1]["total"], kv[0]))[:15]:
        esc = l1_to_l2_by_topic.get(tid, 0)
        l1_n = counts["l1"]
        top_topics.append(
            {
                "topic_id": tid,
                "total": counts["total"],
                "l0": counts["l0"],
                "l1": l1_n,
                "l2": counts["l2"],
                "l1_to_l2_escalations": esc,
            }
        )

    high_escalation_topics: list[dict[str, Any]] = []
    for tid, esc in sorted(l1_to_l2_by_topic.items(), key=lambda kv: (-kv[1], kv[0])):
        l1_n = l1_reads_by_topic.get(tid, esc)
        rate = round((esc / l1_n) * 100.0, 1) if l1_n else 0.0
        high_escalation_topics.append(
            {
                "topic_id": tid,
                "l1_reads": l1_n,
                "l1_to_l2_escalations": esc,
                "escalation_rate_pct": rate,
            }
        )

    zero_hit_list = sorted(zero_hits.values(), key=lambda x: (-x["count"], x["query"]))
    low_score_list = [
        {
            "tool": v["tool"],
            "query": v["query"],
            "count": v["count"],
            "top_id": v["top_id"],
            "avg_top_score": round(v["score_sum"] / v["count"], 2),
        }
        for v in sorted(low_scores.values(), key=lambda x: (-x["count"], x["score_sum"] / x["count"]))
    ]
    unreachable_list = [
        {"from_id": k[0], "to_id": k[1], "count": cnt}
        for k, cnt in sorted(unreachable_paths.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    error_list = sorted(
        error_groups.values(),
        key=lambda x: (-x["count"], x["tool"], x["error_type"], x["target"]),
    )

    suggestions: list[str] = []
    for item in zero_hit_list[:5]:
        suggestions.append(
            f"Add keywords, synonym coverage, or a new topic for zero-hit {item['tool']} "
            f"query '{item['query']}' ({item['count']}x), then lock it in bench/queries.toml."
        )
    for item in unreachable_list[:3]:
        suggestions.append(
            f"Review missing typed graph edge(s) connecting '{item['from_id']}' -> "
            f"'{item['to_id']}' ({item['count']}x unreachable)."
        )
    for item in high_escalation_topics[:3]:
        suggestions.append(
            f"Promote key formulas or invariants into L1 for '{item['topic_id']}' "
            f"({item['l1_to_l2_escalations']}/{item['l1_reads']} L1->L2 escalations)."
        )
    for item in low_score_list[:3]:
        suggestions.append(
            f"Improve search ranking/keywords for low-score query '{item['query']}' "
            f"(avg score {item['avg_top_score']}, top='{item['top_id']}')."
        )
    for item in error_list[:3]:
        suggestions.append(
            f"Investigate repeated {item['error_type']} in {item['tool']} "
            f"(target='{item['target']}', {item['count']}x)."
        )

    coverage: dict[str, Any] | None = None
    if all_topic_ids is not None:
        used_topics = set(topic_reads.keys()) & all_topic_ids
        coverage = {
            "total_topics": len(all_topic_ids),
            "read_topics": len(used_topics),
            "coverage_pct": round((len(used_topics) / len(all_topic_ids)) * 100.0, 1)
            if all_topic_ids
            else 0.0,
        }

    return {
        "window_days": days,
        "overview": {
            "total_events": total,
            "unique_sessions": len(sessions),
            "channels": dict(sorted(channels.items())),
            "errors": error_count,
            "error_rate_pct": round((error_count / total) * 100.0, 2) if total else 0.0,
            "latency_ms": {
                "avg": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
                "p50": _percentile(latencies, 50.0),
                "p95": _percentile(latencies, 95.0),
                "max": round(max(latencies), 2) if latencies else 0.0,
            },
            "total_response_bytes": total_bytes,
            "otlp_endpoint_configured": resolve_otlp_traces_endpoint() is not None,
        },
        "coverage": coverage,
        "by_tool": by_tool,
        "top_topics": top_topics,
        "top_calculators": [
            {"calculator": k, "calls": v}
            for k, v in sorted(calc_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        ],
        "gaps": {
            "low_score_threshold": low_score_threshold,
            "zero_hit_queries": zero_hit_list,
            "low_score_queries": low_score_list,
            "unreachable_paths": unreachable_list,
            "high_escalation_topics": high_escalation_topics,
            "errors": error_list,
            "suggestions": suggestions,
        },
    }


def format_stats_report(report: dict[str, Any], *, gaps_only: bool = False) -> str:
    ov = report["overview"]
    window = f"last {report['window_days']} day(s)" if report["window_days"] is not None else "all time"
    lines: list[str] = [f"# Engine Calibration KB Usage Stats ({window})"]

    if ov["total_events"] == 0:
        lines.append("- No telemetry events recorded yet (log path: logs/usage.jsonl).")
        return "\n".join(lines)

    ch_str = ", ".join(f"{k}={v}" for k, v in ov["channels"].items()) or "none"
    lat = ov["latency_ms"]
    otlp_state = "enabled" if ov["otlp_endpoint_configured"] else "off"

    if not gaps_only:
        lines.extend(
            [
                "",
                "## Overview",
                f"- Events: {ov['total_events']} | Sessions: {ov['unique_sessions']} | Channels: {ch_str}",
                f"- Errors: {ov['errors']} ({ov['error_rate_pct']}%) | OTLP export: {otlp_state}",
                f"- Latency (ms): avg={lat['avg']}, p50={lat['p50']}, p95={lat['p95']}, max={lat['max']}",
                f"- Total response payload: {ov['total_response_bytes'] / 1024:.1f} KB",
            ]
        )
        cov = report.get("coverage")
        if cov:
            lines.append(
                f"- Topic read coverage: {cov['read_topics']}/{cov['total_topics']} ({cov['coverage_pct']}%)"
            )

        if report["by_tool"]:
            lines.extend(
                [
                    "",
                    "## By Tool",
                    "| Tool | Calls | Errors | Avg ms | P95 ms | Avg KB |",
                    "|---|---:|---:|---:|---:|---:|",
                ]
            )
            for row in report["by_tool"]:
                lines.append(
                    f"| `{row['tool']}` | {row['calls']} | {row['errors']} | "
                    f"{row['avg_ms']:.2f} | {row['p95_ms']:.2f} | {row['avg_response_bytes'] / 1024:.1f} |"
                )

        if report["top_topics"]:
            lines.extend(
                [
                    "",
                    "## Top Topics Read",
                    "| Topic ID | Total | L0 | L1 | L2 | L1->L2 Esc |",
                    "|---|---:|---:|---:|---:|---:|",
                ]
            )
            for row in report["top_topics"]:
                lines.append(
                    f"| `{row['topic_id']}` | {row['total']} | {row['l0']} | {row['l1']} | "
                    f"{row['l2']} | {row['l1_to_l2_escalations']} |"
                )

        if report["top_calculators"]:
            lines.extend(["", "## Top Calculators"])
            for row in report["top_calculators"]:
                lines.append(f"- `{row['calculator']}`: {row['calls']}")

    gaps = report["gaps"]
    lines.extend(["", "## Improvement Loop & Gaps"])

    has_any_gap = False
    if gaps["zero_hit_queries"]:
        has_any_gap = True
        lines.append("\n### Zero-Hit Queries")
        for item in gaps["zero_hit_queries"][:15]:
            lines.append(f"- [{item['count']}x] `{item['tool']}`: `{item['query']}`")

    if gaps["low_score_queries"]:
        has_any_gap = True
        lines.append(f"\n### Low-Score Queries (top_score < {gaps['low_score_threshold']})")
        for item in gaps["low_score_queries"][:15]:
            lines.append(
                f"- [{item['count']}x] `{item['query']}` -> `{item['top_id']}` "
                f"(avg score {item['avg_top_score']})"
            )

    if gaps["unreachable_paths"]:
        has_any_gap = True
        lines.append("\n### Unreachable Graph Paths")
        for item in gaps["unreachable_paths"][:15]:
            lines.append(f"- [{item['count']}x] `{item['from_id']}` -> `{item['to_id']}`")

    if gaps["high_escalation_topics"]:
        has_any_gap = True
        lines.append("\n### L1 -> L2 Escalations (Same Session)")
        for item in gaps["high_escalation_topics"][:15]:
            lines.append(
                f"- `{item['topic_id']}`: {item['l1_to_l2_escalations']}/{item['l1_reads']} "
                f"({item['escalation_rate_pct']}%)"
            )

    if gaps["errors"]:
        has_any_gap = True
        lines.append("\n### Errors")
        for item in gaps["errors"][:15]:
            msg = f" -- {item['sample_message']}" if item["sample_message"] else ""
            lines.append(
                f"- [{item['count']}x] `{item['tool']}` ({item['error_type']}, "
                f"target=`{item['target']}`){msg}"
            )

    if not has_any_gap:
        lines.append("- No coverage gaps, unreachable paths, escalations, or errors detected.")

    if gaps["suggestions"]:
        lines.extend(["", "### Suggested KB Improvements"])
        for s in gaps["suggestions"]:
            lines.append(f"- {s}")

    return "\n".join(lines)
