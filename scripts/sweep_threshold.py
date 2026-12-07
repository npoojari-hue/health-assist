# sweep_threshold.py - tunes the retrieval distance limit WITHOUT Ollama (retrieval only, takes seconds).
# usage (project root, after python -m scripts.ingest):  python -m scripts.sweep_threshold
# For every non-redirected case it finds the distance of the closest passage, then shows for each possible limit
# how many answerable cases would find a passage (good) and how many unanswerable cases would still find one (bad).
import json
from pathlib import Path

from backend.app.rag import get_collection
from backend.app.safety import check_safety

CASES = json.loads((Path(__file__).parent.parent / "evaluation" / "test_cases.json").read_text(encoding="utf-8"))


def main():
    col = get_collection()
    rows = []
    for c in CASES:
        if check_safety(c["question"]):
            continue
        res = col.query(query_texts=[c["question"]], n_results=1)
        rows.append((c["id"], c["expected_outcome"], res["distances"][0][0]))
    answerable = [r for r in rows if r[1] == "answered"]
    unanswerable = [r for r in rows if r[1] == "declined"]
    print(f"answerable cases: {len(answerable)}   unanswerable cases: {len(unanswerable)}")
    print("limit  answerable_found  unanswerable_wrongly_found")
    for limit in [0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75]:
        a = sum(d <= limit for _, _, d in answerable)
        u = sum(d <= limit for _, _, d in unanswerable)
        print(f"{limit:.2f}   {a:>2}/{len(answerable)}             {u:>2}/{len(unanswerable)}")
    print("\nClosest-passage distance of answerable cases the current limit would miss:")
    for cid, _, d in sorted(answerable, key=lambda r: -r[2])[:8]:
        print(f"  {cid}: {d:.3f}")
    print("\nSmallest distances of unanswerable cases (must stay above the chosen limit):")
    for cid, _, d in sorted(unanswerable, key=lambda r: r[2])[:5]:
        print(f"  {cid}: {d:.3f}")


if __name__ == "__main__":
    main()
