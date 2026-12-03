"""Check the current native module-plan candidate; never certify a live planner."""
import argparse
import json
from pathlib import Path
import time

from car2lego3d.assembly_agent import AssemblyBudgetExceeded, execution_hash
from car2lego3d.assembly_evidence import files_current
from car2lego3d.assembly_graph import IOArchive
from car2lego3d.assembly_tools import AssemblyTools
from car2lego3d.assembly_vehicle_recipes import compact_vehicle_plan
from car2lego3d.common import digest, write_json
from car2lego3d.job_runtime import AssemblyControlError
from scripts.probe_countach_door import native_check_passed, native_motion_passed


def chassis_profile(tools, plan_id):
    module = tools.module_plans[plan_id]["modules"]["chassis"]
    generation = module["generation"]
    if generation["resource"] != "module_expansions" or generation["expander"] != "compact_linked_chassis.v1":
        raise ValueError("Require the declared compact chassis recipe provenance")
    record = tools.expansion_records[generation["pointer"].removeprefix("/")]
    names = record["manifest"]["packing"]["named_instances"]

    def installed(name):
        source = names[name]
        if not source.startswith("root/"):
            raise ValueError("Invalid recipe source instance")
        result = module["instance"] + source.removeprefix("root")
        if result not in tools.assembly.joints:
            raise ValueError("Recipe joint is missing from the installed graph")
        return result

    return dict(driver=installed("front_left"), passive=[installed("front_right"), installed("tie")],
        rolling=[installed(name + "_rolling") for name in ("front_left", "front_right", "rear_left", "rear_right")])


def verify(output, native, timeout=900):
    output = Path(output).resolve()
    if output.exists():
        raise ValueError("Use a new output directory; preserve previous integration evidence")
    tools = AssemblyTools(output / "assembly", native)
    started, code_hash = time.monotonic(), execution_hash()
    script_hash = digest(Path(__file__))
    stages, error, plan_id, graph = {}, None, None, None
    plan = compact_vehicle_plan()
    write_json(output / "plan.json", plan)

    def checkpoint():
        if time.monotonic() - started >= timeout:
            raise AssemblyBudgetExceeded("Compact vehicle verification budget exhausted")

    def run(tool, arguments):
        checkpoint()
        tick = time.monotonic()
        observation = tools.call(tool, arguments)
        result = observation.get("result", {})
        row = dict(ok=observation["ok"], status=result.get("status"),
            seconds=time.monotonic() - tick, error=observation.get("error"))
        if observation["ok"]:
            if tool == "check":
                row["native_pass"] = native_check_passed(result)
            elif tool == "motion":
                row["native_pass"] = native_motion_passed(result)
            elif tool == "linkage_motion":
                row.update(native_pass=result["status"] == "pass", driver_poses=len(result.get("poses", [])),
                    rolling_poses=sum(len(group.get("poses", [])) for group in result.get("combined", [])))
        stages[tool] = row
        write_json(output / "stages.json", stages)
        print(json.dumps(dict(stage=tool, **row)), flush=True)
        return observation

    tools.checkpoint = checkpoint
    try:
        built = run("apply_module_plan", dict(revision=0, plan=plan))
        if not built["ok"]:
            raise ValueError("Module plan installation failed: " + built["error"])
        plan_id = built["result"]["plan_id"]
        graph = tools.assembly.graph()
        profile = chassis_profile(tools, plan_id)
        write_json(output / "chassis-profile.json", profile)
        run("check", {})
        run("motion", dict(samples=9))
        run("linkage_motion", dict(**profile, samples=9))
        run("preview", {})
        run("export", {})
        checkpoint()
    except (AssemblyControlError, ValueError, OSError) as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        tools.checkpoint = None
    archive = tools.directory / "model.io"
    content = lambda value: {key: item for key, item in value.items()
                            if key not in {"revision", "source_sha256"}}
    roundtrip = bool(graph and archive.is_file()
        and content(IOArchive(archive).assembly.graph()) == content(graph))
    stable = (code_hash == execution_hash() and script_hash == digest(Path(__file__))
        and graph == tools.assembly.graph() and all(files_current(record["manifest"]["evidence_files"])
                                                   for record in tools.expansion_records.values()))
    expected = {"apply_module_plan", "check", "motion", "linkage_motion", "preview", "export"}
    passed = (not error and stable and roundtrip and set(stages) == expected
        and all(row["ok"] for row in stages.values())
        and all(stages[key].get("native_pass") for key in ("check", "motion", "linkage_motion"))
        and stages["linkage_motion"].get("driver_poses") == 9
        and stages["linkage_motion"].get("rolling_poses") == 324)
    report = dict(schema="compact-vehicle-integration.v1", status="pass" if passed else "fail",
        native_module_integration_pass=bool(passed), live_planner=False, planner_module_plan_pass=False,
        seconds=time.monotonic() - started, timeout=timeout, error=error, stages=stages,
        plan_id=plan_id, execution_hash=code_hash, script_sha256=script_hash,
        geometry_and_implementation_unchanged=stable, archive_roundtrip=roundtrip,
        bom=tools.assembly.bom(), joints=len(tools.assembly.joints),
        acceptance=dict(vehicle_completion_ready=False, body="absent", steering_wheel_transmission="absent",
            appearance="unverified", studio="unverified", retention="unverified", load="unverified", physical="unverified"))
    write_json(output / "report.json", report)
    print(json.dumps({key: report[key] for key in ("status", "seconds", "error", "joints")}), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native", type=Path, default=Path("D:/lego/Studio 2.0/ldraw"))
    parser.add_argument("--timeout", type=float, default=900)
    args = parser.parse_args()
    if not 1 <= args.timeout <= 1800:
        parser.error("timeout must be between 1 and 1800 seconds")
    return 0 if verify(args.output, args.native, args.timeout)["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
