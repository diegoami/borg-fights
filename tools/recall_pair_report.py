"""Report matched Recall outcomes from a fight build or pinned scenario receipts."""
import argparse
from contextlib import closing, redirect_stdout
import json
from pathlib import Path
import sqlite3
import sys

from evidence import Evidence, evidence_record
from zoo_evidence import json_rows

ROOT = Path(__file__).resolve().parents[1]
ORDINARY_MANIFESTS = ("zoo-917.json", "zoos-922-923.json")
ARM_NAMES = {"A": "scenario_shipped", "H": "scenario_narrow", "C": "scenario_global_603"}


def receipts(manifest, cache, artifact_ids, expected_hashes=None):
    with closing(sqlite3.connect(":memory:")) as scratch:
        scratch.executescript((ROOT / "db/schema.sql").read_text(encoding="utf-8"))
        evidence = Evidence(ROOT / "evidence" / manifest, cache, scratch)
        for artifact_id in sorted(evidence.items.keys() & artifact_ids):
            item = evidence.items[artifact_id]
            if expected_hashes is not None and item["sha256"] != expected_hashes[artifact_id]:
                raise ValueError(f"{artifact_id}: receipt pin differs from the database")
            with redirect_stdout(sys.stderr):
                path = evidence.get(artifact_id)
            for line, row in json_rows(path):
                yield artifact_id, line, f"{item['original_url']}#L{line}", row


def ordinary(database, cache, seed):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        pair_sql = (ROOT / "queries/zoo917_pairs.sql").read_text(encoding="utf-8")
        pairs = [p for p in db.execute(pair_sql) if p["cohort"] == "ordinary_birth"]
        if seed is not None:
            pairs = [p for p in pairs if p["start_id"] == str(seed)]
        if not pairs:
            raise ValueError("no recorded ordinary pair matches the requested scope")
        run_ids = {p[column] for p in pairs for column in ("ship_run_id", "off_run_id")}
        runs = {r["run_id"]: r for r in db.execute("""
            SELECT m.*, a.artifact_id AS receipt_artifact, a.sha256 AS receipt_sha256
            FROM zoo917_run_metrics m JOIN run r USING (run_id)
            JOIN source s ON s.source_id = r.source_receipt JOIN artifact a USING (artifact_id)
        """) if r["run_id"] in run_ids}
    if runs.keys() != run_ids:
        raise ValueError("a recorded ordinary run has no pinned receipt source")
    needed = {(r["receipt_artifact"], r["receipt_line"]): r["receipt_url"] for r in runs.values()}
    if len(needed) != len(runs):
        raise ValueError("multiple ordinary runs reference the same receipt line")
    hashes = {r["receipt_artifact"]: r["receipt_sha256"] for r in runs.values()}
    rows_by_receipt = {}
    for manifest in ORDINARY_MANIFESTS:
        for artifact, line, url, row in receipts(manifest, cache, hashes.keys(), hashes):
            key = artifact, line
            if key not in needed:
                continue
            if key in rows_by_receipt or url != needed[key]:
                raise ValueError(f"{url}: duplicate ordinary receipt or mismatched source link")
            rows_by_receipt[key] = row
    if rows_by_receipt.keys() != needed.keys():
        raise ValueError("ordinary receipt lines differ from the database")
    results = []
    for pair in pairs:
        sides = {}
        for arm, field in (("ship", "ship_run_id"), ("off", "off_run_id")):
            run = runs[pair[field]]
            url = run["receipt_url"]
            row = rows_by_receipt[run["receipt_artifact"], run["receipt_line"]]
            with evidence_record(url):
                if row["seed"] != run["seed"] or not row["profile"].endswith("-" + run["arm"]):
                    raise ValueError(f"{url}: ordinary receipt identity differs")
                sides[arm] = {
                    "run_id": run["run_id"], "outcome": run["terminal_outcome"],
                    "end_turn": row["final"]["turn"], "max_cl": run["max_character_level"],
                    "max_sampled_dl": run["deepest_observed_depth"], "observed_fires": run["observed_fires"],
                    "cures": run["observed_cure_potions"], "phase_scrolls": run["observed_phase_scrolls"],
                    "sampled_town_turns": row["return_activity"]["sampled_town_turns"],
                    "death_cause": row["cause"] if run["terminal_outcome"] == "dead" else None, "receipt": url,
                }
        results.append({"seed": int(pair["start_id"]), "identical_keys": bool(pair["identical_key_streams"]), **sides})
    if seed is not None:
        return results[0]
    summary = {"pairs": len(results), "identical_key_pairs": sum(p["identical_keys"] for p in results),
               "new_ship_deaths": sum(p["ship"]["outcome"] == "dead" and p["off"]["outcome"] == "alive_at_cap" for p in results),
               "ship_rescues": sum(p["ship"]["outcome"] == "alive_at_cap" and p["off"]["outcome"] == "dead" for p in results)}
    for arm in ("ship", "off"):
        rows = [p[arm] for p in results]
        summary[arm] = {field: sum(row[field] for row in rows) for field in
                        ("sampled_town_turns", "cures", "phase_scrolls", "observed_fires")}
        summary[arm].update(deaths=sum(row["outcome"] == "dead" for row in rows),
                            max_cl=max((row["max_cl"] for row in rows), default=None),
                            max_sampled_dl=max((row["max_sampled_dl"] for row in rows), default=None))
    return summary


def constructed(cache, seed):
    main, reviewed = "mage-horde-three-arm", "mage-horde-reviewed"
    groups = {main: {}, reviewed: {}}
    for artifact, _, url, row in receipts("recall-constructed.json", cache, groups.keys()):
        with evidence_record(url):
            arm = ARM_NAMES[row["arm"]]
            key = row["seed"], arm
            if (key in groups[artifact] or row["crowd"] != "recorded"
                    or type(row["dead"]) is not bool or type(row["recalled"]) is not bool):
                raise ValueError(f"{url}: duplicate or unexpected scenario result")
            groups[artifact][key] = {"dead": row["dead"], "town_at_end": row["recalled"],
                                     "reported_recall_turn": row["recall_turn"], "end_turn": row["end_turn"],
                                     "reported_quaff_notes": row["quaffs"], "cause": row["cause"] or None,
                                     "receipt": url}
    seeds = set(range(1, 51))
    if (groups[main].keys() != {(n, arm) for n in seeds for arm in ARM_NAMES.values()}
            or groups[reviewed].keys() != {(n, "scenario_narrow") for n in seeds}):
        raise ValueError("scenario ledgers do not cover the expected arm and seed combinations")
    if seed is not None:
        if seed not in seeds:
            raise ValueError(f"seed {seed} is outside the constructed roster (1–50)")
        return {"seed": seed, **{arm: groups[main][seed, arm] for arm in ARM_NAMES.values()},
                "reviewed_narrow_rerun": groups[reviewed][seed, "scenario_narrow"]}

    def summary(rows):
        return {"runs": len(rows),
                **{field: sum(r[field] for r in rows) for field in ("dead", "town_at_end", "reported_quaff_notes")}}

    arms = {}
    for arm in ARM_NAMES.values():
        rows = [groups[main][n, arm] for n in seeds]
        arms[arm] = summary(rows)
        if arm != "scenario_shipped":
            arms[arm].update(new_deaths=sum(groups[main][n, arm]["dead"] and not groups[main][n, "scenario_shipped"]["dead"] for n in seeds),
                             rescued_to_town=sum(groups[main][n, arm]["town_at_end"] and groups[main][n, "scenario_shipped"]["dead"] for n in seeds))
    return {"paired_seeds": len(seeds), "arms": arms, "reviewed_narrow_rerun": summary(list(groups[reviewed].values()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cohort", required=True)
    sub.add_parser("ordinary").add_argument("database", type=Path)
    sub.add_parser("constructed")
    for command in sub.choices.values():
        command.add_argument("--cache", type=Path, default=Path("build/evidence"))
        command.add_argument("--seed", type=int)
    args = parser.parse_args()
    result = ordinary(args.database, args.cache, args.seed) if args.cohort == "ordinary" else constructed(args.cache, args.seed)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
