"""Module contracts expand on the host without per-leaf planner output."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
from jsonschema import ValidationError

from car2lego3d.assembly_expansion import compile_panel, compile_wheel, expanders
from car2lego3d.assembly_graph import IOArchive
from car2lego3d.assembly_tools import AssemblyTools


def parameters(**values):
    return dict(dict(length_studs=8, width_studs=6, layers=2, color=4), **values)


def test_compact_plan_expands_thousands_of_rigid_native_leaves_deterministically():
    plan = dict(length_studs=80, width_studs=80, layers=8, color=4,
                cutouts=[dict(x=32, z=32, length=16, width=16)])
    a, packing = compile_panel(plan)
    b, _ = compile_panel(json.loads(json.dumps(plan)))
    assert a.text() == b.text()
    graph = a.graph()
    assert 2000 < len(graph["instances"]) < 4122
    assert len(json.dumps(plan)) < 200
    assert packing["cells"] == (80 * 80 - 16 * 16) * 8
    assert all(np.isclose(abs(np.linalg.det(np.asarray(n["world"])[:3, :3])), 1)
               for n in graph["instances"])
    assert all(n["kind"] == "part" for n in graph["instances"])


@pytest.mark.parametrize("change", [dict(cutouts=[dict(x=7, z=0, length=2, width=1)]),
    dict(cutouts=[dict(x=0, z=0, length=8, width=6)]), dict(layers=0),
    dict(length_studs=129), dict(coordinates=[[1, 2, 3]])])
def test_invalid_module_contracts_are_rejected(change):
    plan = parameters()
    plan.update(change)
    with pytest.raises((ValueError, ValidationError)):
        compile_panel(plan)


@pytest.fixture
def tools(tmp_path):
    root = Path("D:/lego/Studio 2.0/ldraw")
    if not root.is_dir():
        pytest.skip("Installed native library required")
    return AssemblyTools(tmp_path, root)


def test_native_expansion_is_one_revision_and_roundtrips(tools):
    catalog = tools.call("query_expanders", {})
    assert catalog["ok"] and catalog["result"] == expanders()
    result = tools.call("expand_module", dict(revision=0, expander="plate_panel.v1", parameters=parameters()))
    assert result["ok"], result
    row = result["result"]
    assert row["revision"] == 1 and row["internal_native_status"] == row["installation_status"] == "pass"
    assert row["part_count"] > 1 and len(json.dumps(row)) < 2500
    assert row["motion"] == row["semantic_roles"] == row["appearance"] == "unverified"
    assert row["instance"] in {n["id"] for n in tools.assembly.graph()["instances"]}
    exported = tools.call("export", {})
    assert exported["ok"], exported
    assert IOArchive(tools.directory / "model.io").assembly.bom() == tools.assembly.bom()
    assert (tools.directory / row["manifest"]["file"]).is_file()
    manifest = json.loads((tools.directory / row["manifest"]["file"]).read_text())
    module, _ = compile_panel(parameters())
    assert manifest["generated_text_sha256"] == sha256(module.text().encode("utf-8")).hexdigest()
    resumed = AssemblyTools(tools.directory, tools.catalog_root)
    assert resumed.expansion_records == tools.expansion_records
    assert resumed.assembly.bom() == tools.assembly.bom()


def test_failed_expansion_is_atomic_and_draft_installation_does_not_certify_motion(tools):
    args = dict(expander="plate_panel.v1", parameters=parameters())
    first = tools.call("expand_module", dict(revision=0, **args))
    assert first["ok"], first
    before = tools.assembly.text(), (tools.directory / "state.json").read_bytes()
    collision = tools.call("expand_module", dict(revision=1, **args))
    assert not collision["ok"]
    assert (tools.assembly.text(), (tools.directory / "state.json").read_bytes()) == before
    stale = tools.call("expand_module", dict(revision=0, **args))
    assert not stale["ok"] and tools.assembly.revision == 1
    moved = np.eye(4)
    moved[0, 3] = 500
    draft = tools.call("expand_module", dict(revision=1, **args, matrix=moved.tolist(), strict=False))
    assert draft["ok"], draft
    assert draft["result"]["installation_status"] == "unverified"
    assert tools.call("check", {})["result"]["gates"]["connections"] == "fail"


def test_expander_rejects_unknown_kinds_and_native_scaling(tools):
    for arguments in (dict(expander="whole_car.v1"), dict(matrix=(np.eye(4) * 2).tolist())):
        args = dict(revision=0, expander="plate_panel.v1", parameters=parameters())
        args.update(arguments)
        assert not tools.call("expand_module", args)["ok"]
        assert tools.assembly.revision == 0


def test_fixed_automotive_wheel_generator_checks_native_geometry_and_io(tools):
    plan = dict(rim_color=71, tyre_color=0, pin_color=71)
    compiled, _ = compile_wheel(plan)
    assert {row["part"] for row in compiled.bom()} == {"55982.dat", "89201.dat", "3749.dat"}
    result = tools.call("expand_module", dict(revision=0, expander="wheel_axle_pin.v1", parameters=plan))
    assert result["ok"], result
    assert result["result"]["part_count"] == 3
    assert result["result"]["internal_native_status"] == "pass"
    assert result["result"]["motion"] == result["result"]["physical"] == "unverified"
    assert tools.call("export", {})["ok"]
    assert IOArchive(tools.directory / "model.io").assembly.bom() == compiled.bom()
    resumed = AssemblyTools(tools.directory, tools.catalog_root)
    assert resumed.assembly.graph() == tools.assembly.graph()
    with pytest.raises(ValidationError):
        compile_wheel(dict(plan, diameter=50))


@pytest.mark.parametrize("plan", [parameters(length_studs=6, width_studs=8),
    parameters(length_studs=9, width_studs=7, layers=3),
    *[parameters(length_studs=x, width_studs=z) for x, z in ((3, 3), (5, 5), (7, 9), (1, 9), (9, 1))],
    parameters(length_studs=16, width_studs=12, cutouts=[dict(x=6, z=4, length=4, width=4)])])
def test_native_panel_dimensions_and_holes_remain_connected(tools, plan):
    result = tools.call("expand_module", dict(revision=0, expander="plate_panel.v1", parameters=plan))
    assert result["ok"], result


def test_disconnected_panels_fail_with_bounded_addressable_feedback(tools):
    result = tools.call("expand_module", dict(revision=0, expander="plate_panel.v1",
        parameters=parameters(length_studs=32, width_studs=32, layers=1)))
    assert not result["ok"]
    assert len(result["error"]) < 2000
    resource = result["diagnostic"]["resource"]
    full = tools.context_resources[resource]
    assert full["report"]["status"] == "fail" and full["graph"]["instances"]
    restarted = AssemblyTools(tools.directory, tools.catalog_root)
    read = restarted.call("context", dict(resource=resource + ":/report/status"))
    assert read["ok"] and read["result"]["text"] == "fail"
    assert tools.assembly.revision == 0 and not tools.expansion_records


def test_restart_rejects_failure_diagnostic_tampering(tools):
    from car2lego3d.assembly_expansion import native_failure
    error = native_failure(tools, dict(status="fail", gates={}, components=[], collisions=[], unknown=[]), "internal")
    path = tools.directory / error.diagnostic["file"]
    full = json.loads(path.read_text())
    full["stage"] = "changed"
    path.write_text(json.dumps(full))
    restarted = AssemblyTools(tools.directory, tools.catalog_root)
    read = restarted.call("context", dict(resource=error.diagnostic["resource"] + ":/report"))
    assert not read["ok"] and "diagnostic changed" in read["error"]


def test_protected_rejection_does_not_write_expansion_manifest(tools, monkeypatch):
    from car2lego3d import assembly_mounts
    tools.protected_state = dict(bindings={"chassis": {}})
    monkeypatch.setattr(assembly_mounts, "protected_changed", lambda *args: True)
    result = tools.call("expand_module", dict(revision=0, expander="plate_panel.v1", parameters=parameters()))
    assert not result["ok"] and "rolled back" in result["error"]
    assert not tools.expansion_records and tools.assembly.revision == 0
    assert not list((tools.directory / "module-expansions").glob("*.json"))
    assert not (tools.directory / "state.json").exists()


def test_restart_rejects_manifest_tampering(tools):
    result = tools.call("expand_module", dict(revision=0, expander="plate_panel.v1", parameters=parameters()))
    assert result["ok"], result
    path = tools.directory / result["result"]["manifest"]["file"]
    manifest = json.loads(path.read_text())
    manifest["internal_native_status"] = "invented"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="assets|provenance"):
        AssemblyTools(tools.directory, tools.catalog_root)


def test_cross_directory_recovery_preserves_original_manifest_and_rechecks_dependencies(tools, tmp_path_factory):
    from car2lego3d.assembly_checkpoint import copy_assets
    from car2lego3d.common import write_json
    result = tools.call("expand_module", dict(revision=0, expander="plate_panel.v1", parameters=parameters()))
    assert result["ok"], result
    state = json.loads((tools.directory / "state.json").read_text())
    original = tools.directory / result["result"]["manifest"]["file"]
    source_bytes = original.read_bytes()
    destination = tmp_path_factory.mktemp("relocated-expansion")
    migrated, evidence = copy_assets(tools.directory, destination, state)
    write_json(destination / "state.json", migrated)
    restored = AssemblyTools(destination, tools.catalog_root)
    assert restored.assembly.graph() == tools.assembly.graph()
    assert evidence["source_assets_bound"] and evidence["acceptance"] == "unverified"
    assert (destination / result["result"]["manifest"]["file"]).read_bytes() == source_bytes
    record, = restored.expansion_records.values()
    assert record["recovery_evidence"]["original_native_status"] == "historical_only"
    assert record["recovery_evidence"]["current_native_status"] == "unverified"
    assert original.read_bytes() == source_bytes


def test_failed_state_commit_removes_only_new_manifest(tools, monkeypatch):
    from car2lego3d import assembly_tools
    original = assembly_tools.write_json

    def fail_state(path, value):
        if Path(path).name == "state.json":
            raise OSError("test state commit failure")
        return original(path, value)

    monkeypatch.setattr(assembly_tools, "write_json", fail_state)
    result = tools.call("expand_module", dict(revision=0, expander="plate_panel.v1", parameters=parameters()))
    assert not result["ok"] and "state commit failure" in result["error"]
    assert tools.assembly.revision == 0 and not tools.expansion_records
    assert not list((tools.directory / "module-expansions").glob("*.json"))


def test_unrelated_catalog_queries_do_not_change_expansion_identity(tools, tmp_path):
    args = dict(revision=0, expander="plate_panel.v1", parameters=parameters())
    other = AssemblyTools(tmp_path / "other", tools.catalog_root)
    assert other.call("query_part", dict(part="3700.dat"))["ok"]
    first, second = tools.call("expand_module", args), other.call("expand_module", args)
    assert first["ok"] and second["ok"], (first, second)
    assert first["result"]["manifest"]["file"] == second["result"]["manifest"]["file"]


def test_cancellation_during_native_validation_is_atomic(tools, monkeypatch):
    from car2lego3d import assembly_catalog
    from car2lego3d.job_runtime import AssemblyCancelled
    original = assembly_catalog.validate

    def interrupted(*args, checkpoint=None, **kwargs):
        def cancel():
            raise AssemblyCancelled("test native cancellation")
        return original(*args, checkpoint=cancel, **kwargs)

    monkeypatch.setattr(assembly_catalog, "validate", interrupted)
    with pytest.raises(AssemblyCancelled, match="native cancellation"):
        tools.call("expand_module", dict(revision=0, expander="plate_panel.v1", parameters=parameters()))
    assert not tools.expansion_records and tools.assembly.revision == 0
    assert not (tools.directory / "state.json").exists()


def test_large_panel_native_validation_and_io_roundtrip(tools):
    import time
    started = time.monotonic()
    result = tools.call("expand_module", dict(revision=0, expander="plate_panel.v1",
        parameters=parameters(length_studs=64, width_studs=64, layers=8)))
    assert result["ok"], result
    assert 2000 <= result["result"]["part_count"] <= 4122
    assert len(json.dumps(result["result"])) < 3000
    exported = tools.call("export", {})
    assert exported["ok"], exported
    assert IOArchive(tools.directory / "model.io").assembly.bom() == tools.assembly.bom()
    assert time.monotonic() - started < 180
