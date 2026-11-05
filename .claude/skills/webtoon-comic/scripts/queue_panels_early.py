"""Queue panel requests before their sheets exist (the user chose not to wait for approval).

queue_panels_early.py COMIC OUTDIR PART [PART...]: writes request JSONs to OUTDIR and records them in
COMIC/handoff.json; upload with: rclone copy OUTDIR "<remote>/requests/". Each panel attaches the
generator's own sheet results by request id (results/<rid>_<sheet>.png)."""
import json, sys
from pathlib import Path
comic = Path(sys.argv[1]); outdir = Path(sys.argv[2])
sys.path.insert(0, str(Path(__file__).parent))
import check_script as cs, handoff as ho
led = ho.load_ledger(comic)
by_target = {q["target"]: rid for rid, q in led["requests"].items() if q["kind"] == "sheet"}
n = 0
for part in map(int, sys.argv[3:]):
    bible, entries, manifest, per_panel = ho.part_state(comic, part)
    cs.write_prompts(comic, bible, part, entries, per_panel)
    jobs = json.loads((comic / "parts" / f"part-{part:02d}.panel-jobs.json").read_text())
    for j in jobs:
        refs = [x for x in j["attach"] if "style-swatch" not in x]
        missing = [x for x in refs if x not in by_target]
        if missing:
            sys.exit(f"{j['id']}: no sheet request for {missing}")
        attach = [f"results/{by_target[x]}_{Path(x).stem}.png" for x in refs]
        prompt = j["prompt"]
        if attach:
            ids = ", ".join(by_target[x] for x in refs)
            prompt += (f" The reference sheets to attach are your own results for sheet requests {ids}, in results/"
                       f" (use .jpg if that is how you saved them). Finish those sheet requests before this panel.")
        rid = ho.new_id(led)
        body = {"request_id": rid, "kind": "panel", "panel": j["id"], "part": part, "name": f"{part:02d}-{j['id']}",
                "aspect": j["aspect"], "prompt": prompt, "attach": attach, "change": "", "no_text": True}
        led["requests"][rid] = {"kind": "panel", "key": j["id"], "target": j["out"], "state": "requested"}
        (outdir / f"{rid}.json").write_text(json.dumps(body, indent=1, ensure_ascii=False))
        n += 1
ho.save_ledger(comic, led)
first, last = min(p.stem for p in outdir.glob("*.json")), max(p.stem for p in outdir.glob("*.json"))
print(n, first, last)
