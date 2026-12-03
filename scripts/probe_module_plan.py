"""Run live adaptation of an explicit automotive module template from an empty scene."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time
from zipfile import BadZipFile

from car2lego3d.assembly_agent import AssemblyAgent, CodexPlanner, execution_hash
from car2lego3d.assembly_evidence import check_current, files_current
from car2lego3d.assembly_graph import IOArchive
from car2lego3d.assembly_tools import AssemblyTools
from car2lego3d.assembly_vehicle_recipes import compact_vehicle_plan
from car2lego3d.common import digest, write_json
from scripts.probe_autonomous_wheel import records
from scripts.probe_cabin_integration import linkage_issues
from scripts.probe_countach_door import native_check_passed, native_motion_passed
from scripts.verify_compact_vehicle import chassis_profile


def requirements():
    return dict(chassis=("compact_linked_chassis.v1", dict(structure_color=71, rim_color=15, tyre_color=0)),
        cabin=("compact_two_seat_cabin.v1", dict(seat_color=2, trim_color=0)),
        door_left=("compact_scissor_door.v1", dict(panel_color=14, mount_color=0, length_studs=4, side="left")),
        door_right=("compact_scissor_door.v1", dict(panel_color=14, mount_color=0, length_studs=4, side="right")))


def plan_issues(plan):
    modules = {row["id"]: row for row in plan["modules"]}
    issues = []
    if len(plan["modules"]) != 4 or set(modules) != set(requirements()):
        issues.append("requires_exactly_chassis_cabin_and_two_doors")
    for name, (expander, parameters) in requirements().items():
        source = modules.get(name, {}).get("source", {})
        if (source.get("kind") != "expand" or source.get("expander") != expander
                or source.get("parameters") != parameters):
            issues.append("requested_recipe_parameters_missing:" + name)
    return issues


def read_report(tools, name):
    path = tools.directory / name
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def archive_current(tools):
    path = tools.directory / "model.io"
    if not path.is_file():
        return False
    content = lambda graph: {key: value for key, value in graph.items()
                            if key not in {"revision", "source_sha256"}}
    try:
        return content(IOArchive(path).assembly.graph()) == content(tools.assembly.graph())
    except (OSError, ValueError, KeyError, BadZipFile):
        return False


def evidence(tools):
    graph = tools.assembly.graph()
    issues, profile, count = [], None, 0
    if len(tools.module_plans) != 1:
        issues.append("one_installed_module_plan_required")
    else:
        plan_id, installed = next(iter(tools.module_plans.items()))
        issues.extend(plan_issues(installed["plan"]))
        if installed["revision"] != graph["revision"]:
            issues.append("installed_plan_revision_changed")
        try:
            profile = chassis_profile(tools, plan_id)
        except (KeyError, ValueError) as error:
            issues.append("native_chassis_profile_missing:" + str(error))
        nodes = [node for node in graph["instances"] if node["kind"] == "part"]
        if len(nodes) != 42 or len(graph["joints"]) != 9:
            issues.append("requires_42_native_parts_and_nine_joints")
        for name, module in installed["modules"].items():
            members = [node for node in nodes if node["id"].startswith(module["instance"] + "/")]
            if name == "chassis" and any(node["color"] != 15 for node in members if node["part"] == "55982.dat"):
                issues.append("requested_white_rims_missing")
            if name == "cabin" and any(node["color"] != 2 for node in members if node["part"] == "4079.dat"):
                issues.append("requested_green_seats_missing")
            if name.startswith("door_") and any(node["color"] != 14 for node in members
                    if node["part"] in {"3004.dat", "3710.dat"}):
                issues.append("requested_yellow_door_panels_missing")
        if not all(files_current(record["manifest"]["evidence_files"])
                   for record in tools.expansion_records.values()):
            issues.append("generation_dependencies_changed")
    check, motion, linked, preview = [read_report(tools, name) for name in
        ("checks.json", "motion.json", "linkage-motion.json", "preview.json")]
    if not check_current(graph, check) or not native_check_passed(check):
        issues.append("current_native_check_required")
    if not check_current(graph, motion) or not native_motion_passed(motion):
        issues.append("current_ordinary_motion_required")
    if not profile or not check_current(graph, linked):
        issues.append("current_linkage_motion_required")
    else:
        linked_issues, poses = linkage_issues(graph, linked, dict(profile, contacts=check.get("connections", [])))
        issues.extend(linked_issues)
        count = len(poses)
    if not check_current(graph, preview) or preview.get("status") != "pass":
        issues.append("current_preview_required")
    if not archive_current(tools):
        issues.append("current_io_roundtrip_required")
    return dict(status="fail" if issues else "pass", issues=sorted(set(issues)),
        motion_profile=profile, linkage_poses=count, revision=graph["revision"],
        vehicle_completion_ready=False, appearance="unverified", studio="unverified", physical="unverified")


def probe_sources():
    return {name: digest(Path(__file__).with_name(name)) for name in (
        "probe_module_plan.py", "verify_compact_vehicle.py", "probe_cabin_integration.py",
        "probe_countach_door.py", "probe_autonomous_wheel.py")}


def run(output, native, *, model=None, timeout=1800, max_steps=60):
    output = Path(output).resolve()
    if output.exists():
        raise ValueError("Use a new output directory; preserve previous live planner evidence")
    tools = AssemblyTools(output / "assembly", native)
    mission = dict(request=dict(goal=
        "Starting from the EMPTY scene, adapt reference_plan at MODULE level with apply_module_plan. "
        "Retain its four module IDs, common native scale, actual interfaces, dependencies and placements. "
        "Change the chassis rim_color to 15 (white), cabin seat_color to 2 (green), and BOTH door panel_color "
        "values to 14 (yellow). All other recipe parameters stay the same. Submit the complete four-module "
        "plan; the host generates native leaf parts and coordinates. Do not build/edit individual parts. "
        "Do not reinstall after a successful plan. Then check, ordinary motion(samples=9), module_progress. "
        "Read module_progress's result/module_task/motion_profile for current driver, passive and rolling IDs, "
        "and use them with linkage_motion(samples=9). Preview and inspect actual pixels, export the current "
        "revision, then explicitly finish. module_progress lists missing measured evidence. This is adaptation "
        "of the supplied host template, with sampled digital checks; body, steering-wheel transmission, "
        "free-form mechanism discovery, candidate comparison, appearance and physical acceptance remain open.",
        reference_plan=compact_vehicle_plan()),
        module_task=dict(id="compact_module_template_adaptation", motion_samples=9,
            requirement=dict(module_count=4, native_parts=42, joints=9, linked_poses=333)))
    write_json(output / "mission.json", mission)
    sources = probe_sources()
    backend = CodexPlanner(output / "planner", model=model, timeout=timeout)
    agent = AssemblyAgent(tools, backend, mission, max_steps=max_steps, max_seconds=timeout,
        finish_check=lambda: evidence(tools), finalize=False)
    started, error = time.monotonic(), None
    try:
        state = agent.run()
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        state = read_report(tools, "agent.json")
    trace = records(tools.directory / "agent-decisions.jsonl")
    checks = evidence(tools)
    preview = read_report(tools, "preview.json")
    pixels = [dict(step=row["step"], sha256=item["sha256"]) for row in trace
        for item in json.loads(row["input_text"]).get("image_inputs", [])
        if item["sha256"] == preview.get("image", {}).get("sha256")]
    successful = [row for row in trace if row["observation"].get("ok")]
    actions = {row["decision"]["tool"] for row in successful}
    required = {"apply_module_plan", "check", "motion", "linkage_motion", "preview", "export", "finish"}
    leaf_edits = {"edit", "build", "graft", "snap", "attach", "articulate", "expand_module"} & actions
    stable = execution_hash() == agent.contract["execution_hash"] and sources == probe_sources()
    passed = (not error and stable and state.get("stop_reason") == "planner_finished"
        and checks["status"] == "pass" and bool(pixels) and required <= actions and not leaf_edits
        and sum(row["decision"]["tool"] == "apply_module_plan" for row in successful) == 1)
    report = dict(schema="live-module-plan-probe.v1", live_planner=True, planner=backend.name,
        planner_module_plan_pass=bool(passed), planning_scope="live_adaptation_of_declared_module_template",
        seconds=time.monotonic() - started, error=error, stop_reason=state.get("stop_reason"),
        input_hash=agent.input_hash, contract=agent.contract, probe_sources=sources,
        execution_unchanged=stable, planner_actions=Counter(row["decision"]["tool"] for row in trace),
        planner_errors=[dict(step=row["step"], tool=row["decision"]["tool"], error=row["observation"].get("error"))
                        for row in trace if not row["observation"].get("ok")],
        evidence=checks, pixel_feedback=pixels, archive_roundtrip=archive_current(tools), bom=tools.assembly.bom(),
        acceptance=dict(vehicle_completion_ready=False, body="absent", steering_wheel_transmission="absent",
            candidate_comparison="unverified", appearance="unverified", studio="unverified",
            retention="unverified", load="unverified", physical="unverified"))
    write_json(output / "report.json", report)
    print(json.dumps({key: report[key] for key in
        ("planner_module_plan_pass", "stop_reason", "seconds", "planner_actions", "error")}), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native", type=Path, default=Path("D:/lego/Studio 2.0/ldraw"))
    parser.add_argument("--model")
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--max-steps", type=int, default=60)
    args = parser.parse_args()
    return 0 if run(args.output, args.native, model=args.model, timeout=args.timeout,
        max_steps=args.max_steps)["planner_module_plan_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
