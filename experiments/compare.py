"""
Compare baseline and code-exec results and generate a report.
"""
import json
import os
from datetime import datetime


def load_results(path: str) -> dict:
    """Load results from JSON file."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Results file not found: {path}")

    with open(path, "r") as f:
        return json.load(f)


def calculate_reduction(baseline_value: float, code_exec_value: float) -> float:
    """Calculate percentage reduction."""
    if baseline_value == 0:
        return 0.0
    return ((baseline_value - code_exec_value) / baseline_value) * 100


def generate_report(baseline: dict, code_exec: dict) -> str:
    """Generate comparison report."""
    b_metrics = baseline["measurements"]
    c_metrics = code_exec["measurements"]

    # Calculate reductions
    token_reduction = calculate_reduction(b_metrics["total_tokens"], c_metrics["total_tokens"])
    cost_reduction = calculate_reduction(b_metrics["cost_usd"], c_metrics["cost_usd"])
    time_reduction = calculate_reduction(b_metrics["wall_clock_seconds"], c_metrics["wall_clock_seconds"])

    report = f"""# MCP Playwright Experiment Results

## Experiment Details
- **Date**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **Model**: {baseline["model"]}
- **Temperature**: {baseline["temperature"]}

## Task
{baseline["task"]}

---

## Results Comparison

### Token Usage

| Metric | Baseline | Code-Exec | Reduction |
|--------|----------|-----------|-----------|
| **Total tokens** | {b_metrics["total_tokens"]:,} | {c_metrics["total_tokens"]:,} | **{token_reduction:.1f}%** |
| Prompt tokens | {b_metrics["prompt_tokens"]:,} | {c_metrics["prompt_tokens"]:,} | {calculate_reduction(b_metrics["prompt_tokens"], c_metrics["prompt_tokens"]):.1f}% |
| Completion tokens | {b_metrics["completion_tokens"]:,} | {c_metrics["completion_tokens"]:,} | {calculate_reduction(b_metrics["completion_tokens"], c_metrics["completion_tokens"]):.1f}% |

### Performance

| Metric | Baseline | Code-Exec | Reduction |
|--------|----------|-----------|-----------|
| **Wall clock time** | {b_metrics["wall_clock_seconds"]:.2f}s | {c_metrics["wall_clock_seconds"]:.2f}s | **{time_reduction:.1f}%** |
| LLM calls | {b_metrics["tool_calls_count"]} | {c_metrics["tool_calls_count"]} | {calculate_reduction(b_metrics["tool_calls_count"], c_metrics["tool_calls_count"]):.1f}% |

### Cost

| Metric | Baseline | Code-Exec | Reduction |
|--------|----------|-----------|-----------|
| **Total cost** | ${b_metrics["cost_usd"]:.4f} | ${c_metrics["cost_usd"]:.4f} | **{cost_reduction:.1f}%** |

---

## Analysis

### Baseline Approach (Direct Tool Calls)
- The agent made **{b_metrics["tool_calls_count"]} tool calls** through the LLM
- Each tool output (including DOM snapshots) flowed through the model context
- Total tokens: **{b_metrics["total_tokens"]:,}**
- Cost: **${b_metrics["cost_usd"]:.4f}**

### Code Execution Approach
- The model generated TypeScript code in **1 LLM call**
- Code executed outside model context, keeping intermediate data in variables
- Only final JSON summary sent to model
- Total tokens: **{c_metrics["total_tokens"]:,}**
- Cost: **${c_metrics["cost_usd"]:.4f}**

### Key Findings

1. **Token Reduction: {token_reduction:.1f}%**
   - Baseline used {b_metrics["total_tokens"]:,} tokens
   - Code-exec used {c_metrics["total_tokens"]:,} tokens
   - Savings: {b_metrics["total_tokens"] - c_metrics["total_tokens"]:,} tokens

2. **Cost Reduction: {cost_reduction:.1f}%**
   - Baseline cost: ${b_metrics["cost_usd"]:.4f}
   - Code-exec cost: ${c_metrics["cost_usd"]:.4f}
   - Savings: ${b_metrics["cost_usd"] - c_metrics["cost_usd"]:.4f}

3. **Time Reduction: {time_reduction:.1f}%**
   - Baseline took {b_metrics["wall_clock_seconds"]:.2f}s
   - Code-exec took {c_metrics["wall_clock_seconds"]:.2f}s
   - Savings: {b_metrics["wall_clock_seconds"] - c_metrics["wall_clock_seconds"]:.2f}s

### Why Code Execution is More Efficient

**Problem 1: Context Window Overload (Baseline)**
- Tool definitions sent with every agent turn
- For multi-turn conversations, definitions are repeated multiple times

**Problem 2: Redundant Data Processing (Baseline)**
- Each tool output stays in conversation context
- DOM snapshots and page content reprocessed on every subsequent turn
- Context grows linearly, but reprocessing cost grows quadratically

**Solution: Code Execution**
- Tool definitions loaded once (in code import)
- Intermediate data stored in TypeScript variables, outside model context
- Only final summary sent to model
- Result: {token_reduction:.1f}% token reduction

---

## Conclusion

This experiment validates the findings from Anthropic's article "[Code Execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp)":

✅ **Direct tool-calling is inefficient** for multi-step workflows
✅ **Code execution dramatically reduces token usage** ({token_reduction:.1f}% reduction)
✅ **Cost savings are significant** ({cost_reduction:.1f}% reduction)
✅ **Performance improves** ({time_reduction:.1f}% faster)

The code execution approach achieves these gains by keeping intermediate data outside the model's context window, processing it in the execution environment, and only returning final results to the model.

---

## Raw Data

### Baseline Output
```
{baseline.get("final_output", "N/A")}
```

### Code-Exec Output
```json
{json.dumps(code_exec.get("final_output", {}), indent=2)}
```
"""

    return report


def main():
    """Compare results and generate report."""
    print("Loading results...")

    try:
        baseline = load_results("/app/results/baseline_result.json")
        print("✓ Baseline results loaded")
    except FileNotFoundError:
        print("✗ Baseline results not found. Run baseline.py first.")
        return

    try:
        code_exec = load_results("/app/results/code_exec_result.json")
        print("✓ Code-exec results loaded")
    except FileNotFoundError:
        print("✗ Code-exec results not found. Run code_exec.py first.")
        return

    print("\nGenerating comparison report...")
    report = generate_report(baseline, code_exec)

    # Save report
    output_path = "/app/results/comparison_report.md"
    with open(output_path, "w") as f:
        f.write(report)

    print(f"✓ Report saved to: {output_path}\n")
    print(report)


if __name__ == "__main__":
    main()
