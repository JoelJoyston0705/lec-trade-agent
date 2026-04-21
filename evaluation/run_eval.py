"""
Evaluation harness for LEC Trade Agent.
Runs 10 multi-step queries, grades each against success criteria,
outputs precision metrics and failure analysis.
"""
import json
import time
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import run_agent
# Evaluation harness — grades agent responses against keyword and tool-use criteria
from evaluation.queries import EVALUATION_QUERIES


def grade_response(result: dict, criteria: dict) -> dict:
    """Grade a single agent response against success criteria."""
    answer = result.get("answer", "").lower()
    token_usage = result.get("token_usage", {})
    
    scores = {}
    
    # Check must_contain keywords
    must_contain = criteria.get("must_contain", [])
    contain_hits = [kw for kw in must_contain if kw.lower() in answer]
    contain_score = len(contain_hits) / len(must_contain) if must_contain else 1.0
    scores["keyword_coverage"] = contain_score
    scores["keywords_found"] = contain_hits
    scores["keywords_missed"] = [kw for kw in must_contain if kw.lower() not in answer]
    
    # Check tool usage
    must_use = criteria.get("must_use_tools", [])
    messages = result.get("messages", [])
    # We check tool_usage summary for tool call count as proxy
    tool_calls_made = token_usage.get("tool_calls", 0)
    tool_score = 1.0 if tool_calls_made >= len(must_use) else tool_calls_made / max(len(must_use), 1)
    scores["tool_usage_score"] = tool_score
    scores["tool_calls_made"] = tool_calls_made
    scores["tools_required"] = len(must_use)
    
    # Check numeric answer present
    if criteria.get("numeric_answer"):
        import re
        has_number = bool(re.search(r'[\d,]+\.?\d*', answer))
        scores["has_numeric_answer"] = has_number
    else:
        scores["has_numeric_answer"] = True
    
    # Overall success: keyword coverage >= 0.6, tool calls made, numeric if required
    overall = (
        contain_score >= 0.6 and
        tool_calls_made >= 1 and
        scores["has_numeric_answer"] and
        result.get("success", False)
    )
    scores["overall_success"] = overall
    
    return scores


def run_evaluation(max_queries: int = None, verbose: bool = True) -> dict:
    """Run full evaluation suite and return results."""
    queries = EVALUATION_QUERIES[:max_queries] if max_queries else EVALUATION_QUERIES
    
    results = []
    total_start = time.time()
    
    print(f"\n{'='*60}")
    print(f"LEC AI Trade Agent — Evaluation Suite")
    print(f"Running {len(queries)} queries...")
    print(f"{'='*60}\n")
    
    for i, q in enumerate(queries):
        print(f"[{i+1}/{len(queries)}] {q['id']} ({q['difficulty'].upper()}): {q['query'][:70]}...")
        
        start = time.time()
        result = run_agent(
            query=q["query"],
            budget_tokens=8000,
            max_iterations=10,
        )
        duration = time.time() - start
        
        grades = grade_response(result, q["success_criteria"])
        
        entry = {
            "id": q["id"],
            "difficulty": q["difficulty"],
            "query": q["query"],
            "answer": result["answer"][:300] + "..." if len(result.get("answer","")) > 300 else result.get("answer",""),
            "plan": result.get("plan", "")[:200],
            "grades": grades,
            "token_usage": result.get("token_usage", {}),
            "duration_seconds": duration,
            "error": result.get("error", ""),
        }
        results.append(entry)
        
        status = "✅ PASS" if grades["overall_success"] else "❌ FAIL"
        print(f"   {status} | Keywords: {grades['keyword_coverage']:.0%} | "
              f"Tools called: {grades['tool_calls_made']} | "
              f"Tokens: {result.get('token_usage',{}).get('total_tokens',0)} | "
              f"Time: {duration:.1f}s")
        
        if verbose and grades["keywords_missed"]:
            print(f"   Missing keywords: {grades['keywords_missed']}")
        if result.get("error"):
            print(f"   Error: {result['error'][:80]}")
        print()
    
    # Aggregate metrics
    total_duration = time.time() - total_start
    passed = sum(1 for r in results if r["grades"]["overall_success"])
    success_rate = passed / len(results) if results else 0
    
    by_difficulty = {}
    for r in results:
        d = r["difficulty"]
        by_difficulty.setdefault(d, {"passed": 0, "total": 0})
        by_difficulty[d]["total"] += 1
        if r["grades"]["overall_success"]:
            by_difficulty[d]["passed"] += 1
    
    avg_tokens = sum(r["token_usage"].get("total_tokens", 0) for r in results) / len(results) if results else 0
    avg_duration = sum(r["duration_seconds"] for r in results) / len(results) if results else 0
    total_cost = sum(r["token_usage"].get("estimated_cost_usd", 0) for r in results)
    
    summary = {
        "total_queries": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "success_rate": round(success_rate, 3),
        "by_difficulty": {
            d: {
                "passed": v["passed"],
                "total": v["total"],
                "rate": round(v["passed"] / v["total"], 3) if v["total"] else 0
            }
            for d, v in by_difficulty.items()
        },
        "avg_tokens_per_query": round(avg_tokens),
        "avg_duration_seconds": round(avg_duration, 2),
        "total_cost_usd": round(total_cost, 6),
        "total_duration_seconds": round(total_duration, 2),
        "results": results,
    }
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"EVALUATION SUMMARY")
    print(f"{'='*60}")
    print(f"Success rate:     {success_rate:.0%} ({passed}/{len(results)})")
    print(f"By difficulty:")
    for d, v in summary["by_difficulty"].items():
        print(f"  {d.capitalize():8}: {v['rate']:.0%} ({v['passed']}/{v['total']})")
    print(f"Avg tokens/query: {avg_tokens:.0f}")
    print(f"Avg latency:      {avg_duration:.1f}s")
    print(f"Total cost:       ${total_cost:.4f} USD")
    print(f"Total time:       {total_duration:.1f}s")
    print(f"{'='*60}\n")
    
    return summary


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--max", type=int, default=None, help="Max queries to run")
    parser.add_argument("--output", type=str, default="evaluation/results.json")
    args = parser.parse_args()
    
    summary = run_evaluation(max_queries=args.max)
    
    with open(args.output, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"Results saved to {args.output}")
