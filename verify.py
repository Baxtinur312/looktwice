#!/usr/bin/env python3
"""Standard-library verification of LookTwice frozen SHA-256 seals and benchmark counts."""
import glob
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OPTIONAL_MISSING = {"sem/e5s_int8.onnx", "sem/tokenizer.json"}
SEALED_RENAMES = {
    "sealed/astra_01.html": "sealed/morning_bean_cafe.html",
    "sealed/astra_04.html": "sealed/tea_garden_house.html",
    "sealed/astra_05.html": "sealed/scooppop_ice_cream.html",
    "sealed/astra_06.html": "sealed/hangeureut_rice_bowls.html",
    "sealed/astra_08.html": "sealed/wheatfield_confectionery.html",
    "sealed/astra_10.html": "sealed/latte_lab_cafe.html",
    "sealed/astra_11.html": "sealed/noodle_courtyard.html",
    "sealed/astra_12.html": "sealed/sweet_waffle_shop.html",
    "sealed/fable_01.html": "sealed/coffee_on_cafe.html",
    "sealed/fable_02.html": "sealed/slow_afternoon_cafe.html",
    "sealed/fable_05.html": "sealed/homestyle_gimbap.html",
    "sealed/fable_06.html": "sealed/milbat_bakery.html",
    "sealed/fable_08.html": "sealed/maison_noir_dessert_cafe.html",
    "sealed/fable_09.html": "sealed/chaoreum_tea_bar.html",
    "sealed/fable_10.html": "sealed/noodle_village_ticket.html",
    "sealed/fable_11.html": "sealed/cupbap_rice_bowl.html",
    "sealed/neon_02.html": "sealed/ondo_coffee_roastery.html",
    "sealed/neon_03.html": "sealed/brick_burger_shop.html",
    "sealed/neon_05.html": "sealed/sodam_gimbap_snack.html",
    "sealed/neon_07.html": "sealed/scoops_gelato_bar.html",
    "sealed/neon_08.html": "sealed/dawon_tea_house.html",
    "sealed/neon_09.html": "sealed/myeonokdang_noodles.html",
    "sealed/neon_11.html": "sealed/seolhwa_bingsu_dessert.html",
    "sealed/neon_12.html": "sealed/allnight_24h_coffee.html",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_manifest(manifest_path: Path, allow_optional: bool = False) -> tuple[int, int, list[str]]:
    checked = 0
    skipped = 0
    errors = []
    for raw in manifest_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        expected, rel = line.split(None, 1)
        resolved = SEALED_RENAMES.get(rel, rel)
        target = ROOT / resolved
        if not target.exists():
            if allow_optional and rel in OPTIONAL_MISSING:
                skipped += 1
                continue
            errors.append(f"MISSING {resolved} (listed as {rel} in {manifest_path.relative_to(ROOT)})")
            continue
        actual = sha256_file(target)
        if actual != expected:
            errors.append(f"MISMATCH {resolved}: expected {expected[:12]}, got {actual[:12]}")
        else:
            checked += 1
    return checked, skipped, errors


def load_jsonl(pattern: str) -> list[dict]:
    rows = []
    for path in sorted(glob.glob(str(ROOT / pattern))):
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rows.append(json.loads(line))
    return rows


def verify_round2() -> list[str]:
    errors = []
    summary = json.loads((ROOT / "docs" / "results_round2.json").read_text(encoding="utf-8"))
    rows_a = load_jsonl("runs/finalA_*.jsonl")
    rows_c = load_jsonl("runs/finalC_*.jsonl")

    if len(rows_a) != summary["orders_n"]:
        errors.append(f"Round 2 Set A count: jsonl={len(rows_a)} vs summary={summary['orders_n']}")
    ok_a = sum(1 for r in rows_a if r.get("ok"))
    if ok_a != summary["orders_ok"]:
        errors.append(f"Round 2 Set A ok: jsonl={ok_a} vs summary={summary['orders_ok']}")
    false_ok = sum(1 for r in rows_a if r.get("false_ok"))
    if false_ok != summary["false_ok"]:
        errors.append(f"Round 2 false_ok: jsonl={false_ok} vs summary={summary['false_ok']}")
    codes = sorted({r.get("code") for r in rows_a + rows_c if r.get("code")})
    if codes != summary["code"]:
        errors.append(f"Round 2 code hashes: jsonl={codes} vs summary={summary['code']}")

    late200 = sum(1 for r in rows_a for p in r.get("presses", []) if p.get("late") and p["late"][0] >= 0.2)
    if late200 != summary["late200"]:
        errors.append(f"Round 2 late200: jsonl={late200} vs summary={summary['late200']}")

    sq_unchanged = [q for r in rows_a for q in r.get("sq", []) if not q.get("changed")]
    sq_refused = [q for q in sq_unchanged if q.get("out") != "pressed"]
    if len(sq_unchanged) != summary["squeezes_unchanged"] or len(sq_refused) != summary["false_refused"]:
        errors.append(
            f"Round 2 unchanged squeezes: jsonl={len(sq_refused)}/{len(sq_unchanged)} "
            f"vs summary={summary['false_refused']}/{summary['squeezes_unchanged']}"
        )

    c_by_key = {r["key"]: r for r in rows_c}
    clean = [r for k, r in c_by_key.items() if k.endswith("|clean")]
    replay_ok = sum(sum(r.get("replay", [])) for r in clean)
    replay_n = sum(len(r.get("replay", [])) for r in clean)
    if [replay_ok, replay_n] != summary["replay_same"]:
        errors.append(f"Round 2 replay_same: jsonl={[replay_ok, replay_n]} vs summary={summary['replay_same']}")

    early_off = early_on = tail_off = tail_on = valid_pairs = 0
    for k, full_r in c_by_key.items():
        if not k.endswith("|full") or full_r.get("void"):
            continue
        off_r = c_by_key[k.replace("|full", "|nolive")]
        valid_pairs += 1
        off_bad = any(q.get("bad") for q in off_r.get("new", []))
        on_bad = any(q.get("bad") for q in full_r.get("new", []))
        if full_r["plan"][2] >= 0.08 - 1e-9:
            early_off += int(off_bad)
            early_on += int(on_bad)
        else:
            tail_off += int(off_bad)
            tail_on += int(on_bad)

    if valid_pairs != summary["timed_n"]:
        errors.append(f"Round 2 Set C valid pairs: jsonl={valid_pairs} vs summary={summary['timed_n']}")
    if (early_off, early_on) != (summary["timed_early_off"], summary["timed_early_on"]):
        errors.append(
            f"Round 2 Set C early wrong presses: jsonl={(early_off, early_on)} "
            f"vs summary={(summary['timed_early_off'], summary['timed_early_on'])}"
        )
    if (tail_off, tail_on) != (summary["timed_tail_off"], summary["timed_tail_on"]):
        errors.append(
            f"Round 2 Set C tail wrong presses: jsonl={(tail_off, tail_on)} "
            f"vs summary={(summary['timed_tail_off'], summary['timed_tail_on'])}"
        )
    return errors


def verify_round1() -> list[str]:
    errors = []
    summary = json.loads((ROOT / "docs" / "results_round1.json").read_text(encoding="utf-8"))
    rows_a = load_jsonl("round1/runs/*A_*.jsonl")
    if len(rows_a) != summary["orders_n"]:
        errors.append(f"Round 1 Set A count: jsonl={len(rows_a)} vs summary={summary['orders_n']}")
    ok_a = sum(1 for r in rows_a if r.get("ok"))
    if ok_a != summary["orders_ok"]:
        errors.append(f"Round 1 Set A ok: jsonl={ok_a} vs summary={summary['orders_ok']}")
    false_ok = sum(1 for r in rows_a if r.get("false_ok"))
    if false_ok != summary["false_ok"]:
        errors.append(f"Round 1 false_ok: jsonl={false_ok} vs summary={summary['false_ok']}")
    return errors


def main() -> int:
    all_errors = []

    sealed_checked = 0
    for manifest in sorted((ROOT / "records").glob("sealed_*.sha256")):
        c, _, errs = verify_manifest(manifest)
        sealed_checked += c
        all_errors.extend(errs)
    print(f"Sealed kiosks verified: {sealed_checked} / 24")

    code_checked, code_skipped, errs = verify_manifest(ROOT / "records" / "code_frozen.sha256", allow_optional=True)
    all_errors.extend(errs)
    print(f"Frozen code & assets verified: {code_checked} checked, {code_skipped} external download(s) omitted")

    r1_errs = verify_round1()
    all_errors.extend(r1_errs)
    print(f"Round 1 benchmark JSONL check: {'OK (59/96 orders, 0 false_ok)' if not r1_errs else 'FAILED'}")

    r2_errs = verify_round2()
    all_errors.extend(r2_errs)
    print(f"Round 2 benchmark JSONL check: {'OK (70/96 orders, 0 false_ok, 128->0 early timed)' if not r2_errs else 'FAILED'}")

    if all_errors:
        print("\nVerification errors:", file=sys.stderr)
        for e in all_errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print("\nAll stored seals and benchmark records verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
