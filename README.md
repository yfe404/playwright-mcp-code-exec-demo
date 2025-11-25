# Playwright MCP: Direct vs Code-Execution (Books.toscrape)

Minimal repro for comparing a ReAct-style agent (direct MCP tool calls) vs the code-execution pattern (model writes TypeScript once, executed via Playwright MCP) on a simple scraping task.

## Task
Scrape the Science Fiction category on https://books.toscrape.com and return JSON with title, price, and product URL (limit 20).

## Setup
- Requires Node 20+ and Python 3.11.
- Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY`.

If you prefer running locally (without Docker), install deps:
```bash
npm install
pip3 install --no-cache-dir -r requirements.txt
```

## Run
Baseline (direct tools):
```bash
podman run --rm \
  -v $(pwd):/app \
  --env-file .env \
  -e HTTP_PROXY= -e HTTPS_PROXY= \
  -w /app \
  localhost/mcp-experiment python3 experiments/baseline.py
```

Code-exec (LLM generates TS, executed via MCP):
```bash
podman run --rm \
  -v $(pwd):/app \
  --env-file .env \
  -e HTTP_PROXY= -e HTTPS_PROXY= \
  -w /app \
  localhost/mcp-experiment python3 experiments/code_exec.py
```

## Files
- `experiments/baseline.py`: ReAct agent calling MCP tools directly.
- `experiments/code_exec.py`: Code-execution flow; LLM emits TS; Playwright MCP runs it.
- `Dockerfile`, `package.json`, `requirements.txt`: environment.

## Note on differences
- Baseline sees tool outputs in context (more robust, higher tokens).
- Code-exec does not see DOM/tool outputs (lower tokens/cost, needs good selectors or a small recon step to avoid empty results).
