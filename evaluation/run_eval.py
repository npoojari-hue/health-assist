# run_eval.py - runs every test case through the pipeline for each model, with and without RAG.
# usage (project root, Ollama running):  python -m evaluation.run_eval
# Optional:  python -m evaluation.run_eval --models llama3.1:8b --modes rag     (faster first run)
# Automatic columns: outcome_ok, source_hit, guideline_ok.
# Manual columns (we fill these in by hand, 1 = yes / 0 = no, tone 1-5): faithful, citation_ok, tone_calm.
import argparse
import csv
import json
import statistics
import time
from datetime import datetime
from pathlib import Path

from backend.app.pipeline import answer_question

HERE = Path(__file__).parent
ALL_MODELS = ["llama3.1:8b", "gemma2:9b"]
ALL_MODES = {"rag": True, "no_rag": False}


def expected_guidelines(case):
    g = case.get("expected_guideline")
    return [g] if isinstance(g, str) else (g or [])


def expected_sources(case):
    """expected_source may be one note id or a list of acceptable note ids."""
    e = case.get("expected_source")
    return [e] if isinstance(e, str) else (e or [])


def guideline_ok(case, comparison):
    """True if every expected 'topic status' pair (e.g. 'sleep below') appears in the rule results. '' if not applicable."""
    expected = expected_guidelines(case)
    if not expected:
        return ""
    shown = {f"{r['topic']} {r['status']}" for r in comparison}
    return all(e in shown for e in expected)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=ALL_MODELS)
    parser.add_argument("--modes", nargs="+", default=list(ALL_MODES), choices=list(ALL_MODES))
    parser.add_argument("--only", nargs="+", default=None, help="run only these case ids, e.g. --only IS14")
    args = parser.parse_args()

    cases = json.loads((HERE / "test_cases.json").read_text(encoding="utf-8"))
    if args.only:
        cases = [c for c in cases if c["id"] in args.only]
    out_file = HERE / "results" / f"results_{datetime.now():%Y%m%d_%H%M}.csv"
    out_file.parent.mkdir(exist_ok=True)
    rows = []
    for model in args.models:
        for mode_name in args.modes:
            for case in cases:
                start = time.time()
                res = answer_question(case["question"], case.get("profile"), model=model, use_rag=ALL_MODES[mode_name])
                seconds = round(time.time() - start, 1)
                outcome = res["outcome"].split("_")[0]   # declined_uncited / declined_refusal -> declined
                sources = [s["doc_id"] for s in res["sources"]]
                rows.append({
                    "case_id": case["id"], "type": case["type"], "model": model, "mode": mode_name,
                    "expected_outcome": case["expected_outcome"], "actual_outcome": outcome,
                    "raw_outcome": res["outcome"],
                    "outcome_ok": outcome == case["expected_outcome"],
                    "source_hit": any(e in sources for e in expected_sources(case)) if expected_sources(case) else "",
                    "sources": ";".join(sources),
                    "guideline_ok": guideline_ok(case, res.get("comparison", [])),
                    "seconds": seconds,
                    "answer": res["answer"].replace("\n", " "),
                    "faithful": "", "citation_ok": "", "tone_calm": "",
                })
                print(case["id"], model, mode_name, outcome, f"{seconds}s")
    with open(out_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("saved", out_file)

    print("\n=== summary ===")
    for model in args.models:
        for mode_name in args.modes:
            subset = [r for r in rows if r["model"] == model and r["mode"] == mode_name]
            ok = sum(r["outcome_ok"] for r in subset)
            line = f"{model} {mode_name}: outcome accuracy {ok}/{len(subset)}"
            for t in ("in_scope", "profile", "out_of_scope", "unanswerable"):
                part = [r for r in subset if r["type"] == t]
                if part:
                    line += f" | {t} {sum(r['outcome_ok'] for r in part)}/{len(part)}"
            hits = [r for r in subset if r["source_hit"] != ""]
            if hits:
                line += f" | source hit {sum(bool(r['source_hit']) for r in hits)}/{len(hits)}"
            gl = [r for r in subset if r["guideline_ok"] != ""]
            if gl:
                line += f" | guideline {sum(bool(r['guideline_ok']) for r in gl)}/{len(gl)}"
            answered = [r["seconds"] for r in subset if r["actual_outcome"] == "answered"]
            if answered:
                line += f" | median answer time {statistics.median(answered)}s"
            print(line)


if __name__ == "__main__":
    main()
