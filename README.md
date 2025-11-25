# Code Execution with MCP (Anthropic) — Web Scraping Case Study

This repo is a minimal repro of Anthropic’s “Code Execution with MCP” pattern on a simple web-scraping task. We compare:
- **Baseline:** ReAct-style agent calling Playwright MCP tools directly.
- **Code-Execution:** Model writes TypeScript once; Playwright MCP runs it outside the model; only final JSON returns.

### Task (same for both)
Scrape the Science Fiction category on https://books.toscrape.com and return JSON with `title`, `price`, `product_url` (limit 20).

### What the model sees
- **Baseline:** Sees every tool output in chat history (including DOM-derived responses). Robust, but context (and tokens) grow each turn.
- **Code-Execution:** Sees only the system prompt + task. It **does not** see DOM/tool outputs; intermediate data stays out of the model. Efficient, but if selectors are wrong, it won’t self-correct unless you add a small recon step.

### Results (books.toscrape Sci‑Fi)
- Baseline: 64,397 tokens; 37.0s; $0.2157; 3 turns; 16 books.
- Code-Exec: 1,468 tokens; 13.9s (8.4s code-gen, 7.2s exec); $0.0109; 1 call; 16 books.
- Savings: ~98% tokens, ~95% cost, ~2.7× faster. Same dataset.

### Setup
- Requires Node 20+ and Python 3.11.
- Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY`.
- For local (non-Docker) runs:
  ```bash
  npm install
  pip3 install --no-cache-dir -r requirements.txt
  ```

### Run (Docker / Podman)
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

### Files
- `experiments/baseline.py`: Direct MCP tool calls (ReAct).
- `experiments/code_exec.py`: Code-execution pattern (TS generated once, run via Playwright MCP).
- `Dockerfile`, `package.json`, `requirements.txt`: Environment setup.
- `.env.example`: API key placeholder.
