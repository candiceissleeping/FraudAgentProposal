"""Run one LLM call per document through `claude -p`, save the raw session log, and check what the session could do.

Why `claude -p`
  This environment has no API key; the Claude Code CLI is the only way to call a model. Differences from the
  paper's raw API calls, which cannot be removed here and are reported as limitations:
    - temperature cannot be set (the paper used 0.0);
    - Claude Code adds about 1,500 tokens of its own in front of the request even when the system prompt is
      replaced with the paper's "You are a financial analyst.";
    - the paper's models (Claude 3.5 / 3.7) are retired, so the baseline is rerun on a current model.

Offline check (same idea as experiment/mem_isolated.py on branch claude/peaceful-hawking-w6z0fz)
  `--tools ""` gives the model no tools, `--strict-mcp-config` no MCP servers, `--setting-sources ""` no
  settings / CLAUDE.md / memory, and each call starts in a new empty directory. verify() then reads the
  session log and fails the call unless: no tools listed, no MCP servers, no tool blocks in any message,
  the API-side web search / fetch counters are 0, no subagents, one turn, completed without error.

Web runs use `--tools WebSearch` instead; for those verify() is expected to fail and audit_web() lists every
query and every result so that leaks can be counted.
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import tempfile

SYSTEM = "You are a financial analyst."  # the paper's system prompt
OFFLINE = ["--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]
WEB = ["--tools", "WebSearch", "--allowedTools", "WebSearch", "--strict-mcp-config", "--setting-sources", "",
       "--no-session-persistence"]
STREAM = ["--output-format", "stream-json", "--verbose"]
CHECKS = ("tools_empty", "mcp_empty", "no_tool_blocks", "server_web_zero", "no_subagents", "single_turn", "completed")


def extract_json(text):
    """Same rule as EDINET-Bench's extract_json_between_markers: first parseable ```json block, else first {...}."""
    matches = re.findall(r"```json(.*?)```", text, re.DOTALL) or re.findall(r"\{.*?\}", text, re.DOTALL)
    for m in matches:
        m = m.strip()
        for cand in (m, re.sub(r"[\x00-\x1F\x7F]", "", m)):
            try:
                return json.loads(cand)
            except json.JSONDecodeError:
                continue
    return None


def load_events(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip().startswith("{")]


def verify(events):
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), None)
    result = next((e for e in reversed(events) if e.get("type") == "result"), None)
    tool_blocks, models = [], set()
    for e in events:
        if e.get("type") != "assistant":
            continue
        msg = e.get("message") or {}
        if msg.get("model"):
            models.add(msg["model"])
        for c in msg.get("content") or []:
            t = c.get("type", "")
            if t in ("tool_use", "server_tool_use", "mcp_tool_use") or t.endswith("tool_result"):
                tool_blocks.append(t)
    out = {k: False for k in CHECKS}
    if init is not None:
        out["tools_empty"] = init.get("tools") == []
        out["mcp_empty"] = init.get("mcp_servers") == []
    out["no_tool_blocks"] = init is not None and not tool_blocks
    usage = {}
    if result is not None:
        usage = result.get("usage") or {}
        stu, mu = usage.get("server_tool_use"), result.get("modelUsage")
        out["server_web_zero"] = (
            isinstance(stu, dict) and stu.get("web_search_requests") == 0 and stu.get("web_fetch_requests") == 0
            and isinstance(mu, dict) and bool(mu) and all(v.get("webSearchRequests") == 0 for v in mu.values()))
        out["no_subagents"] = (result.get("subagent_stats") or {}).get("spawned") == 0
        out["single_turn"] = result.get("num_turns") == 1
        out["completed"] = result.get("subtype") == "success" and result.get("is_error") is False
    out["all_pass"] = all(out[k] for k in CHECKS)
    out["served_models"] = sorted(models)
    out["answer"] = str((result or {}).get("result") or "")
    out["cost_usd"] = (result or {}).get("total_cost_usd")
    out["input_tokens"] = sum(usage.get(k) or 0 for k in
                              ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    out["output_tokens"] = usage.get("output_tokens")
    out["duration_ms"] = (result or {}).get("duration_ms")
    out["num_turns"] = (result or {}).get("num_turns")
    return out


def audit_web(events):
    """Every web search query and every result (title, url) seen in a session log."""
    queries, results = [], []
    for e in events:
        msg = e.get("message") or {}
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for c in content:
            if c.get("type") == "tool_use" and c.get("name") == "WebSearch":
                queries.append((c.get("input") or {}).get("query"))
            if c.get("type") == "tool_result":
                body = c.get("content")
                results.append(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False))
    return queries, results


def call(prompt, raw_path, model, flags=OFFLINE, system=SYSTEM, timeout=900):
    cmd = ["claude", "-p", "--model", model, "--system-prompt", system, *flags, *STREAM]
    with tempfile.TemporaryDirectory(prefix="edinet_jail_") as jail:
        p = subprocess.run(cmd, cwd=jail, input=prompt, capture_output=True, text=True, timeout=timeout)
    os.makedirs(os.path.dirname(raw_path), exist_ok=True)
    # keep everything verify() and audit_web() read; drop the per-token stream events, which are 90% of the log
    lines = [l for l in p.stdout.splitlines() if l.strip().startswith("{") and '"type":"stream_event"' not in l[:60]]
    with open(raw_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return load_events(raw_path)


def run_batch(items, out_dir, model, flags=OFFLINE, workers=5, keep_raw=True):
    """items: list of (doc_id, prompt). Writes out_dir/preds.jsonl (one row per doc) and raw logs. Resumable:
    documents already in preds.jsonl with a parsed prob are skipped."""
    os.makedirs(out_dir, exist_ok=True)
    preds = f"{out_dir}/preds.jsonl"
    done = {}
    if os.path.exists(preds):
        for l in open(preds, encoding="utf-8"):
            r = json.loads(l)
            done[r["doc_id"]] = r

    def one(item):
        doc_id, prompt = item
        raw = f"{out_dir}/raw/{doc_id}.jsonl"
        row = {"doc_id": doc_id}
        for attempt in (1, 2):  # one retry on a crash or an unparseable reply
            try:
                v = verify(call(prompt, raw, model, flags))
            except Exception as ex:  # timeout etc.
                row.update(error=repr(ex)[:200], attempt=attempt)
                continue
            js = extract_json(v["answer"]) or {}
            row.update({k: v[k] for k in CHECKS}, all_pass=v["all_pass"], served_models=v["served_models"],
                       cost_usd=v["cost_usd"], input_tokens=v["input_tokens"], output_tokens=v["output_tokens"],
                       duration_ms=v["duration_ms"], num_turns=v["num_turns"], attempt=attempt,
                       prob=js.get("prob"), prediction=js.get("prediction"), reasoning=js.get("reasoning"),
                       answer=None if js else v["answer"][:2000])
            row.pop("error", None)
            if isinstance(row["prob"], (int, float)) and v["completed"]:
                break
        if not keep_raw and os.path.exists(raw):
            os.remove(raw)
        return row

    todo = [it for it in items if not isinstance((done.get(it[0]) or {}).get("prob"), (int, float))]
    with cf.ThreadPoolExecutor(workers) as ex, open(preds, "a", encoding="utf-8") as fh:
        for row in ex.map(one, todo):
            done[row["doc_id"]] = row
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
    # rewrite so each doc appears once, in input order
    with open(preds, "w", encoding="utf-8") as fh:
        for doc_id, _ in items:
            if doc_id in done:
                fh.write(json.dumps(done[doc_id], ensure_ascii=False) + "\n")
    return [done[d] for d, _ in items if d in done]
