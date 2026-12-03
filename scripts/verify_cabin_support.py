"""Validate an immutable cabin repair in a new directory, without a live planner."""
import argparse
import json
from pathlib import Path
import time

from car2lego3d.assembly_agent import execution_hash
from car2lego3d.assembly_checkpoint import copy_assets
from car2lego3d.assembly_graph import IOArchive
from car2lego3d.assembly_tools import AssemblyTools
from car2lego3d.common import digest, write_json
from scripts.probe_cabin_integration import linkage_issues, seed_context
from scripts.probe_countach_door import native_check_passed, native_motion_passed


def inventory(directory):
    return {path.relative_to(directory).as_posix(): digest(path)
            for path in directory.rglob("*") if path.is_file()}


def verify(source, output, native, chassis):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.exists() or source.is_relative_to(output) or output.is_relative_to(source):
        raise ValueError("Select a new independent output directory; preserve previous evidence")
    inputs = inventory(source)
    repair = json.loads((source / "repair.json").read_text(encoding="utf-8"))
    state_path = source / "assembly/state.json"
    if digest(state_path) != repair["state_sha256"]:
        raise ValueError("Repair checkpoint changed after preparation")
    _, _, profile, _, seed_inputs = seed_context(chassis)
    state = json.loads(state_path.read_text(encoding="utf-8"))
    tools = AssemblyTools(output / "assembly", native)
    migrated, assets = copy_assets(source / "assembly", tools.directory, state)
    tools.restore_state(migrated)
    tools.save()
    graph, code_hash = tools.assembly.graph(), execution_hash()
    original = Path(repair["source"]) / "mission.json"
    mission_hash = digest(original)
    tools.vehicle_contract = json.loads(original.read_text(encoding="utf-8"))["vehicle_contract"]
    started, stages = time.monotonic(), {}
    requests = [("check", {}), ("motion", dict(samples=9)),
        ("linkage_motion", dict(driver=profile["driver"], passive=profile["passive"],
            rolling=profile["rolling"], samples=9)), ("preview", {}), ("export", {})]
    for tool, arguments in requests:
        tick = time.monotonic()
        observation = tools.call(tool, arguments)
        result = observation.get("result", {})
        stages[tool] = dict(ok=observation["ok"], seconds=time.monotonic() - tick,
            status=result.get("status"), error=observation.get("error"))
        if observation["ok"]:
            if tool == "check":
                stages[tool]["native_pass"] = native_check_passed(result)
            elif tool == "motion":
                stages[tool]["native_pass"] = native_motion_passed(result)
            elif tool == "linkage_motion":
                issues, poses = linkage_issues(graph, result, profile)
                stages[tool].update(native_pass=not issues, issues=issues, pose_count=len(poses))
        print(json.dumps(dict(stage=tool, **stages[tool])), flush=True)
        write_json(output / "stages.json", stages)
    archive = tools.directory / "model.io"
    content = lambda value: {key: item for key, item in value.items()
                            if key not in {"revision", "source_sha256"}}
    roundtrip = archive.is_file() and content(IOArchive(archive).assembly.graph()) == content(graph)
    unchanged = (inventory(source) == inputs and tools.assembly.graph() == graph
        and execution_hash() == code_hash and digest(original) == mission_hash
        and all(digest(Path(path)) == expected for path, expected in seed_inputs.items()))
    passed = (unchanged and roundtrip and all(row["ok"] for row in stages.values())
        and all(stages[key].get("native_pass") for key in ("check", "motion", "linkage_motion")))
    report = dict(schema="cabin-support-validation.v1", status="pass" if passed else "fail",
        source=str(source), source_state_sha256=repair["state_sha256"], source_files=inputs,
        seed_files=seed_inputs, mission_sha256=mission_hash, asset_transfer=assets,
        execution_hash=code_hash, seconds=time.monotonic() - started, stages=stages,
        source_and_geometry_unchanged=unchanged, archive_roundtrip=roundtrip,
        live_planner=False, planner_cabin_integration_pass=False,
        acceptance=dict(vehicle_completion_ready=False, appearance="unverified", studio="unverified",
            retention="unverified", load="unverified", physical="unverified"))
    write_json(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native", type=Path, default=Path("D:/lego/Studio 2.0/ldraw"))
    parser.add_argument("--chassis", type=Path,
        default=Path("runs/car-modules-20261030/autonomous-linkage-live-v2"))
    args = parser.parse_args()
    report = verify(args.source, args.output, args.native, args.chassis)
    print(json.dumps({key: report[key] for key in ("status", "seconds", "archive_roundtrip")}), flush=True)
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
