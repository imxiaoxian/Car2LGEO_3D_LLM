"""Current native checks for host-owned recipes; historical passes are not imported."""
from copy import deepcopy
import json
from pathlib import Path

from jsonschema import ValidationError
import numpy as np
import pytest

from car2lego3d.assembly_graph import IOArchive
from car2lego3d.assembly_module_plan import validate_plan
from car2lego3d.assembly_tools import AssemblyTools
from car2lego3d.assembly_vehicle_recipes import (
    compile_chassis, compile_cabin, compile_door, compact_vehicle_plan, contracts)

CHASSIS_PARAMETERS = dict(structure_color=71, rim_color=71, tyre_color=0)
CABIN_PARAMETERS = dict(seat_color=4, trim_color=0)


@pytest.fixture
def tools(tmp_path):
    root = Path("D:/lego/Studio 2.0/ldraw")
    if not root.is_dir():
        pytest.skip("Installed native library required")
    return AssemblyTools(tmp_path, root)


def test_recipes_keep_module_hierarchy_and_require_native_contact_joint_derivation():
    a, details = compile_chassis(CHASSIS_PARAMETERS)
    b, repeated = compile_chassis(deepcopy(CHASSIS_PARAMETERS))
    assert a.text() == b.text() and details == repeated
    assert sum(row["quantity"] for row in a.bom()) == 20
    assert len([n for n in a.graph()["instances"] if n["kind"] == "module"]) == 7
    assert len(details["joint_requests"]) == 7 and not a.joints
    for joint in details["joint_requests"]:
        assert joint["source"].startswith(joint["instance"] + "/")
        assert not joint["target"].startswith(joint["instance"] + "/")
        assert "origin" not in joint and "axis" not in joint
    cabin, packing = compile_cabin(CABIN_PARAMETERS)
    assert sum(row["quantity"] for row in cabin.bom()) == 8
    assert any(row["part"] == "3623.dat" for row in cabin.bom())
    assert not packing["joint_requests"] and not cabin.joints
    assert {row["id"] for row in contracts()} == {
        "compact_linked_chassis.v1", "compact_two_seat_cabin.v1", "compact_scissor_door.v1"}


@pytest.mark.parametrize("length", [4, 6, 8])
@pytest.mark.parametrize("side", ["left", "right"])
def test_door_size_changes_native_part_counts_without_scaling(length, side):
    door, metadata = compile_door(dict(panel_color=15, mount_color=0, length_studs=length, side=side))
    assert sum(row["quantity"] for row in door.bom()) == 5 + length // 2
    assert metadata["joint_requests"][0]["limits"] == ([0, 90] if side == "left" else [-90, 0])
    for node in door.graph()["instances"]:
        assert np.allclose(np.asarray(node["world"])[:3, :3].T @ np.asarray(node["world"])[:3, :3], np.eye(3))
    with pytest.raises(ValidationError):
        compile_door(dict(panel_color=15, mount_color=0, length_studs=length + 1, side=side))


@pytest.mark.parametrize("expander,parameters,joint_count", [
    ("compact_linked_chassis.v1", CHASSIS_PARAMETERS, 7),
    ("compact_two_seat_cabin.v1", CABIN_PARAMETERS, 0),
    *[("compact_scissor_door.v1", dict(panel_color=15, mount_color=0, length_studs=length, side=side), 1)
      for length in (4, 6, 8) for side in ("left", "right")]])
def test_native_recipe_expansion_preserves_nested_parts_joints_restart_and_io(tools, expander, parameters, joint_count):
    result = tools.call("expand_module", dict(revision=0, expander=expander, parameters=parameters))
    assert result["ok"], result
    assert result["result"]["joint_count"] == joint_count
    assert result["result"]["revision"] == 1 and tools.assembly.revision == 1
    assert len(tools.assembly.joints) == joint_count
    assert result["result"]["internal_native_status"] == result["result"]["installation_status"] == "pass"
    assert result["result"]["motion"] == result["result"]["physical"] == "unverified"
    assert len(json.dumps(result["result"])) < 4500
    assert tools.call("export", {})["ok"]
    assert IOArchive(tools.directory / "model.io").assembly.graph()["joints"] == tools.assembly.joints
    resumed = AssemblyTools(tools.directory, tools.catalog_root)
    assert resumed.assembly.graph() == tools.assembly.graph()
    record, = tools.expansion_records.values()
    assert len(record["joint_installations"][result["result"]["instance"]]) == joint_count
    assert len(record["manifest"]["sections"]) > 1 or joint_count == 0
    read = resumed.call("context", dict(resource=result["result"]["module_resource"],
        pointer=result["result"]["module_pointer"] + "/manifest/packing/named_instances"))
    assert read["ok"] and read["result"]["total"] > 0


def test_repeated_articulated_expansions_share_stable_manifest_with_independent_joint_records(tools):
    parameters = dict(panel_color=15, mount_color=0, length_studs=4, side="left")
    first = tools.call("expand_module", dict(revision=0, expander="compact_scissor_door.v1", parameters=parameters))
    assert first["ok"], first
    matrix = np.eye(4)
    matrix[0, 3] = 400
    second = tools.call("expand_module", dict(revision=1, expander="compact_scissor_door.v1",
        parameters=parameters, matrix=matrix.tolist(), strict=False))
    assert second["ok"], second
    assert first["result"]["manifest"] == second["result"]["manifest"]
    record, = tools.expansion_records.values()
    assert len(record["occurrences"]) == len(record["joint_installations"]) == 2
    assert len(tools.assembly.joints) == 2
    assert AssemblyTools(tools.directory, tools.catalog_root).expansion_records == tools.expansion_records


def test_joint_derivation_failure_rolls_back_all_nested_definitions_and_success_records(tools, monkeypatch):
    before = deepcopy(tools.assembly.graph()), deepcopy(tools.assembly.sections)

    def reject(*args, **kwargs):
        raise ValueError("test missing native hinge contact")

    monkeypatch.setattr(tools, "tool_articulate", reject)
    result = tools.call("expand_module", dict(revision=0, expander="compact_scissor_door.v1",
        parameters=dict(panel_color=15, mount_color=0, length_studs=4, side="left")))
    assert not result["ok"] and "missing native hinge contact" in result["error"]
    assert (tools.assembly.graph(), tools.assembly.sections) == before
    assert not tools.expansion_records and not tools.assembly.joints
    assert not (tools.directory / "state.json").exists()
    assert not list((tools.directory / "module-expansions").glob("*.json"))


def test_common_frame_plan_uses_four_module_requests_and_explicit_native_anchors():
    value = compact_vehicle_plan()
    _, order = validate_plan(value)
    assert order == ["chassis", "cabin", "door_left", "door_right"]
    assert len(json.dumps(value)) < 5500
    assert all("coordinates" not in row["source"]["parameters"] for row in value["modules"])
    assert {row["source"]["expander"] for row in value["modules"]} == {
        "compact_linked_chassis.v1", "compact_two_seat_cabin.v1", "compact_scissor_door.v1"}


def test_common_frame_plan_installs_chassis_cabin_and_doors_with_current_native_contacts(tools):
    result = tools.call("apply_module_plan", dict(revision=0, plan=compact_vehicle_plan()))
    assert result["ok"], result
    assert result["result"]["native_status"] == "pass" and tools.assembly.revision == 1
    assert result["result"]["part_count"] == 42 and len(tools.assembly.joints) == 9
    assert result["result"]["motion"] == result["result"]["physical"] == "unverified"
    plan = tools.module_plans[result["result"]["plan_id"]]
    assert set(plan["modules"]) == {"chassis", "cabin", "door_left", "door_right"}
    assert tools.call("export", {})["ok"]
    assert IOArchive(tools.directory / "model.io").assembly.graph()["joints"] == tools.assembly.joints
    assert AssemblyTools(tools.directory, tools.catalog_root).assembly.graph() == tools.assembly.graph()
    from scripts.verify_compact_vehicle import chassis_profile
    profile = chassis_profile(tools, result["result"]["plan_id"])
    assert len(profile["passive"]) == 2 and len(profile["rolling"]) == 4
    assert tools.assembly.joints[profile["driver"]]["purpose"] == "steering"
    assert all(tools.assembly.joints[key]["purpose"] == "rolling" for key in profile["rolling"])
