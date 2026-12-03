from copy import deepcopy

from car2lego3d.assembly_tools import AssemblyTools
from car2lego3d.assembly_vehicle_recipes import compact_vehicle_plan
from scripts.probe_module_plan import evidence, plan_issues, requirements


def requested_plan():
    plan = compact_vehicle_plan()
    for module in plan["modules"]:
        module["source"]["parameters"] = deepcopy(requirements()[module["id"]][1])
    return plan


def test_default_template_does_not_meet_requested_adaptation():
    issues = plan_issues(compact_vehicle_plan())
    assert set(issues) == {"requested_recipe_parameters_missing:" + name for name in requirements()}
    assert not plan_issues(requested_plan())


def test_omitted_or_reused_module_does_not_count_as_adaptation():
    missing = requested_plan()
    missing["modules"].pop()
    assert "requires_exactly_chassis_cabin_and_two_doors" in plan_issues(missing)
    reused = requested_plan()
    reused["modules"][0]["source"] = dict(kind="clone", instance="root/old")
    assert "requested_recipe_parameters_missing:chassis" in plan_issues(reused)


def test_empty_scene_never_inherits_plan_or_motion_acceptance(tmp_path):
    tools = AssemblyTools(tmp_path / "assembly", tmp_path / "native")
    result = evidence(tools)
    assert result["status"] == "fail" and result["vehicle_completion_ready"] is False
    assert result["motion_profile"] is None and result["linkage_poses"] == 0
    assert {"one_installed_module_plan_required", "current_native_check_required",
        "current_ordinary_motion_required", "current_linkage_motion_required",
        "current_preview_required", "current_io_roundtrip_required"} <= set(result["issues"])
