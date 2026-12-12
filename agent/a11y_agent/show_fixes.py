"""Print reports/fix.json for humans: per file, kept diff, rejected edits, skipped findings."""
import json

from . import REPORTS


def main() -> None:
    fixes = json.loads((REPORTS / "fix.json").read_text(encoding="utf-8"))
    for f in fixes:
        print(f"\n=== {f['file']}  [{f['backend']}]  kept {len(f['edits'])} edit(s), "
              f"guardrails {'OK' if f['guardrails']['final']['ok'] else 'n/a'}")
        for e in f["edits"]:
            print(f"  ✓ {e['finding_id']}: {e['why']}")
        for fid in f.get("fixed", []):
            if fid not in {e['finding_id'] for e in f["edits"]}:
                print(f"  ✓ {fid}: fixed by the same edit")
        for r in f["guardrails"]["rejected"]:
            what = "REJECTED by guardrails" if r.get("stage") == "guardrails" else "could not be applied"
            print(f"  ✗ {r['finding_id']} {what}: {'; '.join(r['problems'])}")
        for s in f["skipped"]:
            print(f"  · {s['finding_id']} needs human/LLM: {s['reason']}")
        if f["diff"]:
            print(f["diff"].rstrip())


if __name__ == "__main__":
    main()
