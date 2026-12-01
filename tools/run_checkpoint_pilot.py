"""Run the pinned capture-on/off experiment in isolated native harness directories."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess

from evidence import digest
from import_native import read_native_config

PLAN = Path(__file__).resolve().parents[1] / "evidence/checkpoint-plan.json"


def git_head(path):
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def run_native(source, cemetery, output, run, cadence, start_save=None):
    command = [
        "bash", "harness/run.sh", str(output), str(run["seed"]), str(run["race_idx"]),
        str(run["class_idx"]), str(run["stop_turn"]), "exact,menu",
    ]
    if start_save is not None:
        command[-1] += ",keep-load-rng"
        command.extend(["--", "-load", str(start_save)])
    output.parent.mkdir(exist_ok=True, parents=True)
    env = {name: value for name, value in os.environ.items()
           if not name.startswith(("BORG_", "BORGH_", "PBORG_"))}
    for name in ("ANGBAND_BIN", "BORG_IMPL", "STALL_TIMEOUT_SECONDS"):
        env.pop(name, None)
    env.update(CHECKPOINT_EVERY=str(cadence), BORG_CORE="borg-rs",
               PBORG_SET="borg_param_hopeless_fight=0", BORG_CEMETERY_DIR=str(cemetery),
               RUN_TIMEOUT_SECONDS="120")
    with output.with_suffix(".log").open("xb") as log:
        try:
            subprocess.run(command, cwd=source, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        except subprocess.CalledProcessError as error:
            raise ValueError(f"{output}: harness failed, see {log.name} and stderr.log") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="pinned borg-reborn-rs checkout with a native build")
    parser.add_argument("cemetery", type=Path, help="pinned Cemetery tools checkout")
    parser.add_argument("saves", type=Path, help="directory with the three untouched root saves")
    parser.add_argument("output", type=Path, help="new directory for native runs")
    parser.add_argument("--plan", type=Path, default=PLAN)
    args = parser.parse_args()
    source, cemetery, saves, output = (path.resolve() for path in
                                       (args.source, args.cemetery, args.saves, args.output))
    plan = json.loads(args.plan.read_text())
    if git_head(source) != plan["core_commit"] or git_head(cemetery) != plan["cemetery_tools_commit"]:
        raise ValueError("the engine or Cemetery tools checkout differs from the pilot plan")
    build_path = source / "build/rust/BUILD_ID"
    build = read_native_config(build_path)
    binary = source / "build/rust/game/angband"
    if (build["git_rev"] != plan["core_commit"] or build["engine_upstream"] != plan["engine_upstream"]
            or build["inputs_dirty"] != "no" or digest(binary) != build["binary_sha256"]):
        raise ValueError("the native binary differs from its clean pinned build receipt")

    jobs = []
    output.mkdir(parents=True)
    (output / "BUILD_ID").write_bytes(build_path.read_bytes())
    for run in plan["runs"]:
        initial = None
        if run["cohort"] == "selected_save":
            name = run["id"] + ".save"
            original = saves / name
            if digest(original) != run["save_sha256"]:
                raise ValueError(f"{original}: starting save differs from the pilot plan")
            initial = output / "inputs" / name
            initial.parent.mkdir(exist_ok=True)
            initial.write_bytes(original.read_bytes())
        for arm, cadence in (("on", plan["cadence"]), ("off", 0)):
            jobs.append((source, cemetery, output / run["id"] / arm, run, cadence, initial))
    with ThreadPoolExecutor(max_workers=2) as pool:
        for _ in pool.map(lambda job: run_native(*job), jobs):
            pass


if __name__ == "__main__":
    main()
