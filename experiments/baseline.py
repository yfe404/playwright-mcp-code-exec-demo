"""
Baseline Experiment: Direct MCP Tool Calls

This experiment uses LangChain's ReAct agent to call Playwright MCP tools directly.
All tool outputs (including large DOM snapshots) flow through the model context.
"""
import asyncio
import json
import os
import time
from datetime import datetime

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.prebuilt import create_react_agent

from models import get_openrouter_llm


async def load_playwright_tools_with_session():
    """Connect to Playwright MCP server and load its tools, keeping session alive."""
    print("Starting Playwright MCP server...")
    server_params = StdioServerParameters(
        command="node",
        args=[
            "/app/node_modules/@playwright/mcp/cli.js",
            "--no-sandbox"
        ],
        env={
            **{k: v for k, v in os.environ.items() if k not in ("HTTP_PROXY", "HTTPS_PROXY")},
            "npm_config_proxy": "",
            "npm_config_https_proxy": "",
            "PLAYWRIGHT_BROWSER": "chromium",  # Use chromium instead of chrome
        }
    )

    # Return the context managers so they stay alive
    stdio_ctx = stdio_client(server_params)
    read, write = await stdio_ctx.__aenter__()

    session = ClientSession(read, write)
    await session.__aenter__()
    await session.initialize()

    print("Loading MCP tools...")
    tools = await load_mcp_tools(session)
    print(f"Loaded {len(tools)} tools from Playwright MCP")

    return tools, session, stdio_ctx


async def run_baseline():
    """Run the baseline experiment."""
    print("\n=== BASELINE EXPERIMENT: Direct MCP Tool Calls ===\n")

    # Clean up any stale browser locks
    import shutil
    cache_dir = os.path.expanduser("~/.cache/ms-playwright")
    if os.path.exists(cache_dir):
        print("Cleaning stale browser cache...")
        for item in os.listdir(cache_dir):
            if item.startswith("mcp-"):
                item_path = os.path.join(cache_dir, item)
                try:
                    if os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                    else:
                        os.remove(item_path)
                    print(f"  Removed: {item}")
                except Exception as e:
                    print(f"  Could not remove {item}: {e}")

    # Get LLM
    llm = get_openrouter_llm()
    print(f"Model: {llm.model_name}")

    # Load Playwright MCP tools (keeping session alive)
    tools, session, stdio_ctx = await load_playwright_tools_with_session()

    # Create agent with higher recursion limit
    print("Creating ReAct agent...")
    agent = create_react_agent(llm, tools, state_modifier="You are a helpful assistant that can use browser tools. If you encounter errors, try alternative approaches.")

    # Define the task
    task = """Go to https://books.toscrape.com/ and extract a small sample of books from the Science Fiction category. Ensure you are on the Science Fiction category page (catalogue/category/books/science-fiction_16/index.html) before extracting. Return JSON with title, price, and product URL. Limit to the first 20 books you encounter."""

    print(f"\nTask:\n{task}\n")
    print("Running agent...\n")

    try:
        # Measure execution
        start_time = time.perf_counter()
        result = await agent.ainvoke(
            {"messages": [("user", task)]},
            config={"recursion_limit": 50}  # Allow up to 50 turns
        )
        end_time = time.perf_counter()
    finally:
        # Clean up MCP session
        print("\nCleaning up MCP session...")
        await session.__aexit__(None, None, None)
        await stdio_ctx.__aexit__(None, None, None)

    # Extract final message
    final_msg = result["messages"][-1]

    print("\n=== RESULT ===")
    print(final_msg.content)

    # Accumulate token usage from ALL AI messages
    total_tokens = 0
    prompt_tokens = 0
    completion_tokens = 0

    for msg in result["messages"]:
        usage_meta = getattr(msg, "usage_metadata", None)
        if usage_meta:
            # usage_metadata uses input_tokens/output_tokens
            total_tokens += usage_meta.get("total_tokens", 0)
            prompt_tokens += usage_meta.get("input_tokens", 0)
            completion_tokens += usage_meta.get("output_tokens", 0)
        else:
            # Fallback to response_metadata
            response_usage = getattr(msg, "response_metadata", {}).get("token_usage", {})
            if response_usage:
                total_tokens += response_usage.get("total_tokens", 0)
                prompt_tokens += response_usage.get("prompt_tokens", 0)
                completion_tokens += response_usage.get("completion_tokens", 0)

    if total_tokens == 0:
        print("\nWarning: No usage metadata found in any message")

    usage = {"total_tokens": total_tokens, "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens}

    # Count tool calls from message history
    tool_calls_count = sum(
        1 for msg in result["messages"]
        if hasattr(msg, "additional_kwargs")
        and "tool_calls" in msg.additional_kwargs
    )

    # Calculate cost (OpenRouter pricing for Claude 3.5 Sonnet)
    prompt_cost = usage.get("prompt_tokens", 0) * 0.000003  # $3/M input tokens
    completion_cost = usage.get("completion_tokens", 0) * 0.000015  # $15/M output tokens
    total_cost = prompt_cost + completion_cost

    # Prepare results
    results = {
        "approach": "baseline",
        "model": llm.model_name,
        "temperature": llm.temperature,
        "task": task,
        "timestamp": datetime.now().isoformat(),
        "measurements": {
            "total_tokens": usage.get("total_tokens", 0),
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "wall_clock_seconds": round(end_time - start_time, 3),
            "tool_calls_count": tool_calls_count,
            "cost_usd": round(total_cost, 4),
        },
        "success": True,
        "final_output": final_msg.content,
    }

    # Save results
    output_path = "/app/results/baseline_result.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n=== MEASUREMENTS ===")
    print(f"Total tokens: {results['measurements']['total_tokens']:,}")
    print(f"Prompt tokens: {results['measurements']['prompt_tokens']:,}")
    print(f"Completion tokens: {results['measurements']['completion_tokens']:,}")
    print(f"Wall clock: {results['measurements']['wall_clock_seconds']}s")
    print(f"Tool calls: {results['measurements']['tool_calls_count']}")
    print(f"Cost: ${results['measurements']['cost_usd']}")
    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(run_baseline())
