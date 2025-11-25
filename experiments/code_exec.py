"""
Code Execution Experiment: Model Writes TypeScript

This experiment has the model generate TypeScript code that calls Playwright MCP directly.
The code executes outside the model context, keeping intermediate DOM data in variables.
Only the final JSON summary is sent back to the model.
"""
import asyncio
import json
import os
import subprocess
import tempfile
import time
from datetime import datetime

from models import get_openrouter_llm


SYSTEM_PROMPT = """You are an expert TypeScript and MCP automation engineer.

You will write a complete TypeScript script that:
- Uses the @modelcontextprotocol/sdk to connect to a local Playwright MCP server
- Calls MCP tools to automate browser tasks
- Prints ONLY a final JSON summary to stdout

The Playwright MCP server is running via stdio. Always launch it with:
- command: node
- args: [\"/app/node_modules/@playwright/mcp/cli.js\", \"--no-sandbox\"]

Available tools include:
- browser_navigate(url: string)
- browser_snapshot()
- browser_click(element, ref)
- And many others

Your script MUST:
1. Import { Client } from "@modelcontextprotocol/sdk/client/index.js"
2. Import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js"
3. Connect to the MCP server
4. Call the necessary tools
5. Print ONLY a JSON object to stdout with the results
6. NOT print intermediate HTML, DOM, or debug logs

Example structure:
```typescript
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const client = new Client({
  name: "experiment",
  version: "1.0.0"
}, {
  capabilities: {}
});

const transport = new StdioClientTransport({
  command: "node",
  args: ["/app/node_modules/@playwright/mcp/cli.js", "--no-sandbox"]
});

await client.connect(transport);

// Navigate to first page
await client.callTool({
  name: "browser_navigate",
  arguments: { url: "https://example.com" }
});

// Extract H1 heading using JavaScript evaluation
const result1 = await client.callTool({
  name: "browser_evaluate",
  arguments: {
    function: "() => document.querySelector('h1')?.textContent || ''"
  }
});
// Parse the result from MCP response text
const text1 = result1.content[0].text;
const match1 = text1.match(/### Result\n"(.*?)"/s);
const heading1 = match1 ? match1[1] : '';

// Navigate to second page
await client.callTool({
  name: "browser_navigate",
  arguments: { url: "https://en.wikipedia.org" }
});

// Extract H1 heading
const result2 = await client.callTool({
  name: "browser_evaluate",
  arguments: {
    function: "() => document.querySelector('h1')?.textContent || ''"
  }
});
// Parse the result from MCP response text
const text2 = result2.content[0].text;
const match2 = text2.match(/### Result\n"(.*?)"/s);
const heading2 = match2 ? match2[1] : '';

// Print final JSON only
console.log(JSON.stringify({
  heading1: heading1,
  heading2: heading2
}));

// Clean up - close the connection
await client.close();
```

Write ONLY the TypeScript code, no explanation."""


async def generate_typescript_code(task: str) -> tuple[str, dict]:
    """
    Use LLM to generate TypeScript code for the task.

    Returns:
        (typescript_code, usage_metadata)
    """
    llm = get_openrouter_llm()

    user_prompt = f"""Write a TypeScript script that:
{task}

The script should print ONLY a JSON object with the requested fields for this task (for books, an array of objects with title, price, url). Do not print anything else."""

    print("Generating TypeScript code...")
    start = time.perf_counter()
    response = llm.invoke([
        ("system", SYSTEM_PROMPT),
        ("user", user_prompt)
    ])
    end = time.perf_counter()

    print(f"Code generated in {end - start:.2f}s")

    # Extract code (remove markdown fences if present)
    code = response.content
    if "```typescript" in code:
        code = code.split("```typescript")[1].split("```")[0]
    elif "```" in code:
        code = code.split("```")[1].split("```")[0]

    code = code.strip()

    # Get usage metadata
    usage = getattr(response, "usage_metadata", None) or getattr(response, "response_metadata", {}).get("token_usage", {})

    return code, usage


async def execute_typescript_code(code: str) -> dict:
    """
    Execute the TypeScript code and capture the JSON output.

    Returns:
        JSON object from stdout
    """
    print("Executing TypeScript code...")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Write code to file
        ts_path = os.path.join(tmpdir, "experiment.ts")
        with open(ts_path, "w") as f:
            f.write(code)

        # Create minimal package.json
        package_json = {
            "type": "module",
            "dependencies": {}
        }
        with open(os.path.join(tmpdir, "package.json"), "w") as f:
            json.dump(package_json, f)

        # Create node_modules symlink to access installed packages
        os.symlink("/app/node_modules", os.path.join(tmpdir, "node_modules"))

        # Execute with tsx (better ESM support than ts-node)
        try:
            result = subprocess.run(
                ["/app/node_modules/.bin/tsx", ts_path],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=tmpdir
            )

            if result.returncode != 0:
                print(f"Error executing TypeScript:")
                print(result.stderr)
                raise RuntimeError(f"TypeScript execution failed: {result.stderr}")

            # Parse JSON output
            output = result.stdout.strip()
            print(f"Script output: {output}")

            return json.loads(output)

        except subprocess.TimeoutExpired:
            raise RuntimeError("TypeScript execution timed out")
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Failed to parse JSON output: {e}\nOutput: {result.stdout}")


async def run_code_exec():
    """Run the code execution experiment."""
    print("\n=== CODE EXECUTION EXPERIMENT: Model Writes TypeScript ===\n")

    llm = get_openrouter_llm()
    print(f"Model: {llm.model_name}")

    # Define the task
    task = """Go to https://books.toscrape.com/ and extract a small sample of books from the Science Fiction category. Ensure you are on the Science Fiction category page (catalogue/category/books/science-fiction_16/index.html) before extracting. Return JSON with title, price, and product URL. Limit to the first 20 books you encounter."""

    print(f"\nTask:\n{task}\n")

    # Measure total time
    total_start = time.perf_counter()

    # Step 1: Generate code
    typescript_code, code_gen_usage = await generate_typescript_code(task)

    print("\n=== GENERATED CODE ===")
    print(typescript_code)
    print("=" * 50 + "\n")

    # Step 2: Execute code
    exec_start = time.perf_counter()
    summary = await execute_typescript_code(typescript_code)
    exec_end = time.perf_counter()

    total_end = time.perf_counter()

    print("\n=== FINAL SUMMARY ===")
    print(json.dumps(summary, indent=2))

    # Calculate costs (handle both usage_metadata and response_metadata formats)
    prompt_tokens = code_gen_usage.get("input_tokens", code_gen_usage.get("prompt_tokens", 0))
    completion_tokens = code_gen_usage.get("output_tokens", code_gen_usage.get("completion_tokens", 0))
    total_tokens = code_gen_usage.get("total_tokens", prompt_tokens + completion_tokens)

    prompt_cost = prompt_tokens * 0.000003
    completion_cost = completion_tokens * 0.000015
    total_cost = prompt_cost + completion_cost

    # Prepare results
    results = {
        "approach": "code_exec",
        "model": llm.model_name,
        "temperature": llm.temperature,
        "task": task,
        "timestamp": datetime.now().isoformat(),
        "measurements": {
            "total_tokens": total_tokens,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "wall_clock_seconds": round(total_end - total_start, 3),
            "code_gen_seconds": round(exec_start - total_start, 3),
            "code_exec_seconds": round(exec_end - exec_start, 3),
            "tool_calls_count": 1,  # Only one LLM call (code generation)
            "cost_usd": round(total_cost, 4),
        },
        "success": True,
        "generated_code": typescript_code,
        "final_output": summary,
    }

    # Save results
    output_path = "/app/results/code_exec_result.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n=== MEASUREMENTS ===")
    print(f"Total tokens: {results['measurements']['total_tokens']:,}")
    print(f"Prompt tokens: {results['measurements']['prompt_tokens']:,}")
    print(f"Completion tokens: {results['measurements']['completion_tokens']:,}")
    print(f"Wall clock: {results['measurements']['wall_clock_seconds']}s")
    print(f"  - Code generation: {results['measurements']['code_gen_seconds']}s")
    print(f"  - Code execution: {results['measurements']['code_exec_seconds']}s")
    print(f"Tool calls to LLM: {results['measurements']['tool_calls_count']}")
    print(f"Cost: ${results['measurements']['cost_usd']}")
    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(run_code_exec())
