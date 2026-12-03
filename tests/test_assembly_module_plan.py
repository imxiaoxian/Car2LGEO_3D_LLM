"""The planner sends module contracts; the host owns leaves, interfaces and scale."""
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
import pytest

from car2lego3d.assembly_module_plan import VERSION, validate_plan
from car2lego3d.assembly_tools import AssemblyTools


def panel(name, *, dependencies=()):
    return dict(id=name, source=dict(kind="expand", expander="plate_panel.v1",
        parameters=dict(length_studs=8, width_studs=6, layers=2, color=4)),
        matrix=np.eye(4).tolist(), dependencies=list(dependencies),
        interfaces=dict(top=dict(position_ldu=[-50, -16, -30], direction=[0, 1, 0], kind="stud"),
                        bottom=dict(position_ldu=[-50, 0, -30], direction=[0, 1, 0], kind="hole")),
        envelope_ldu=[[-80, -20, -60], [80, 0, 60]])


def plan():
    base, upper = panel("base"), panel("upper", dependencies=["base"])
    upper["mount"] = dict(source="bottom", target_module="base", target="top")
    return dict(schema=VERSION, frame=dict(unit="LDU", axes="X_length_Y_down_Z_width",
        envelope_ldu=[[-90, -50, -70], [90, 10, 70]]), modules=[upper, base])


def test_plan_uses_real_dependency_order_and_rejects_cycles_unknowns_and_native_scaling():
    modules, order = validate_plan(plan())
    assert order == ["base", "upper"] and set(modules) == {"base", "upper"}
    for change in ("cycle", "unknown", "scale", "duplicate", "zero_axis", "bounds", "mount"):
        value = plan()
        if change == "cycle":
            value["modules"][1]["dependencies"] = ["upper"]
        elif change == "unknown":
            value["modules"][1]["dependencies"] = ["absent"]
        elif change == "scale":
            value["modules"][0]["matrix"][0][0] = 2
        elif change == "duplicate":
            value["modules"][1]["id"] = "upper"
        elif change == "zero_axis":
            value["modules"][0]["interfaces"]["bottom"]["direction"] = [0, 0, 0]
        elif change == "bounds":
            value["frame"]["envelope_ldu"] = [[0, 0, 0], [0, 0, 0]]
        else:
            value["modules"][0]["mount"]["source"] = "invented"
        with pytest.raises(ValueError):
            validate_plan(value)


@pytest.fixture
def tools(tmp_path):
    native = Path("D:/lego/Studio 2.0/ldraw")
    if not native.is_dir():
        pytest.skip("Installed native library required")
    return AssemblyTools(tmp_path, native)


def test_native_module_plan_mounts_modules_atomically_and_persists_source_plan(tools):
    value = plan()
    result = tools.call("apply_module_plan", dict(revision=0, plan=value))
    assert result["ok"], result
    output = result["result"]
    assert output["revision"] == 1 and output["native_status"] == "pass"
    assert len(json.dumps(output)) < 2500
    assert output["motion"] == output["appearance"] == "unverified"
    saved = tools.module_plans[output["plan_id"]]
    assert saved["plan"] == value
    upper = saved["modules"]["upper"]["instance"]
    node = next(node for node in tools.assembly.graph()["instances"] if node["id"] == upper)
    assert node["world"][1][3] == pytest.approx(-16)
    assert saved["modules"]["upper"]["interfaces"]["bottom"]["instance"].startswith(upper + "/")
    resumed = AssemblyTools(tools.directory, tools.catalog_root)
    assert resumed.module_plans == tools.module_plans
    assert resumed.assembly.graph() == tools.assembly.graph()


def test_plan_can_clone_a_prior_module_without_enumerating_its_leaves(tools):
    value = plan()
    value["modules"][0]["source"] = dict(kind="clone", instance="$base")
    result = tools.call("apply_module_plan", dict(revision=0, plan=value))
    assert result["ok"], result
    assert result["result"]["native_status"] == "pass" and tools.assembly.revision == 1
    assert sum(item["quantity"] for item in tools.assembly.bom()) > 4


def test_automotive_module_plan_expands_fixed_native_wheel_without_leaf_poses(tools):
    wheel = dict(id="wheel", source=dict(kind="expand", expander="wheel_axle_pin.v1",
        parameters=dict(rim_color=71, tyre_color=0, pin_color=71)),
        matrix=np.eye(4).tolist(), dependencies=[], interfaces={},
        envelope_ldu=[[-100, -100, -100], [100, 100, 100]])
    value = dict(schema=VERSION, frame=dict(unit="LDU", axes="X_length_Y_down_Z_width",
        envelope_ldu=wheel["envelope_ldu"]), modules=[wheel])
    result = tools.call("apply_module_plan", dict(revision=0, plan=value))
    assert result["ok"], result
    assert result["result"]["native_status"] == "pass" and result["result"]["part_count"] == 3
    assert tools.assembly.revision == 1
    assert result["result"]["motion"] == result["result"]["physical"] == "unverified"


def test_nested_module_cannot_silently_outgrow_its_parent_contract(tools):
    value = plan()
    value["modules"][0]["parent"] = "$base"
    value["modules"][0].pop("mount")
    value["modules"][0]["matrix"][1][3] = -16
    result = tools.call("apply_module_plan", dict(revision=0, plan=value))
    assert not result["ok"] and "final common-scale envelope: base" in result["error"]
    assert tools.assembly.revision == 0 and not tools.module_plans


@pytest.mark.parametrize("failure", ["unknown_expander", "wrong_interface", "local_size", "object_size"])
def test_plan_failure_after_first_expansion_rolls_back_every_module_and_manifest(tools, failure):
    value = plan()
    if failure == "unknown_expander":
        value["modules"][0]["source"]["expander"] = "unsupported.v1"
    elif failure == "wrong_interface":
        value["modules"][0]["interfaces"]["bottom"]["position_ldu"][0] += 3
    elif failure == "local_size":
        value["modules"][0]["envelope_ldu"][1][0] = 20
    else:
        value["frame"]["envelope_ldu"][1][0] = 20
    before = deepcopy(tools.assembly.graph())
    result = tools.call("apply_module_plan", dict(revision=0, plan=value))
    assert not result["ok"]
    assert tools.assembly.graph() == before
    assert not tools.module_plans and not tools.expansion_records
    assert not (tools.directory / "state.json").exists()
    assert not list((tools.directory / "module-expansions").glob("*.json"))
