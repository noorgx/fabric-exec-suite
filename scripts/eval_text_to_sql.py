"""Score text-to-SQL against evals/text_to_sql.json on the real gold data. Needs ANTHROPIC_API_KEY (paid calls: ~20 requests).
A question passes when the generated query's result equals the reference result (row order ignored where the question has
no ranking; numbers compared to 0.01%). An unanswerable question passes when the model returns no SQL."""

import json
import math
import sys

from exec_app.ask import ClaudeWriter
from exec_app.engine import DuckDBEngine
from exec_app.guard import Rejected, check


def norm(rows):
    out = []
    for r in rows:
        out.append(tuple(round(float(v), 2) if isinstance(v, int | float) or type(v).__name__ == "Decimal" else v for v in r))
    return out


def same(a, b, ordered: bool) -> bool:
    if len(a) != len(b):
        return False
    a, b = (a, b) if ordered else (sorted(a, key=str), sorted(b, key=str))
    for ra, rb in zip(a, b, strict=True):
        nums_a = [v for v in ra if isinstance(v, float)]
        nums_b = [v for v in rb if isinstance(v, float)]
        if len(nums_a) != len(nums_b) or any(not math.isclose(x, y, rel_tol=1e-4, abs_tol=0.01) for x, y in zip(nums_a, nums_b, strict=True)):
            return False
    return True


def main(root: str = "data/gold_parquet") -> int:
    eng, writer = DuckDBEngine(root), ClaudeWriter()
    results = []
    for case in json.load(open("evals/text_to_sql.json", encoding="utf-8")):
        a = writer.write(case["question"])
        if not case["gold_sql"]:
            ok = not a.sql.strip()
        else:
            try:
                got = norm(eng.run(check(a.sql).sql)[1])
                want = norm(eng.run(check(case["gold_sql"]).sql)[1])
                ok = same(got, want, ordered="order by" in case["gold_sql"].lower() and "limit" in case["gold_sql"].lower())
            except (Rejected, Exception) as e:  # noqa: BLE001 - any failure is a miss
                ok, a.explanation = False, f"error: {e}"
        results.append({"id": case["id"], "ok": ok, "sql": a.sql})
        print(("PASS" if ok else "FAIL"), case["id"], case["question"])
    score = sum(r["ok"] for r in results)
    print(f"{score}/{len(results)} correct")
    json.dump(results, open("data/eval-results.json", "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
