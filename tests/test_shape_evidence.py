import json

import pytest
import trimesh

from car2lego3d.common import digest, write_json
from car2lego3d.shape_evidence import prepare


@pytest.fixture
def evidence(tmp_path):
    source = tmp_path / "shape"
    source.mkdir()
    mesh = source / "calibrated.glb"
    trimesh.creation.box(extents=[4.7, 1.9, 1.4]).export(mesh)
    specifications, references = tmp_path / "spec.json", tmp_path / "views.json"
    write_json(specifications, dict(model="Fixture"))
    write_json(references, dict(views={}))
    calibration = source / "physical-calibration.json"
    write_json(calibration, dict(glb_units="metres", vehicle_spec=dict(sha256=digest(specifications))))
    write_json(source / "reconstruction.json", dict(status="completed", backend="Hunyuan3D-2mv; four jointly conditioned views",
        frame="X-long/Z-up; front direction unverified", inputs=dict(manifest_sha256=digest(references)),
        vehicle_spec=dict(sha256=digest(specifications)),
        outputs={p.name: digest(p) for p in (mesh, calibration)}))
    return source, tmp_path / "context", specifications, references


def test_full_calibrated_geometry_has_bound_sources_and_explicit_limits(evidence):
    mission, resource, bound = prepare(*evidence)
    geometry = resource()
    assert mission["units"] == "metres" and mission["vertices"] == len(geometry["vertices"])
    assert geometry["bounds_m"][1][0] - geometry["bounds_m"][0][0] == pytest.approx(4.7)
    assert len(bound) == 6 and all(digest(path) == checksum for path, checksum in bound.items())
    assert not geometry["physical_verified"] and not geometry["appearance_accepted"]
    assert "joints" not in geometry and "ports" not in geometry


def test_planner_sees_limits_and_navigation_without_embedding_vertices(evidence, tmp_path):
    from car2lego3d.assembly_agent import AssemblyAgent, wire_json
    from car2lego3d.assembly_tools import AssemblyTools
    mission, resource, _ = prepare(*evidence)
    backend = type("Backend", (), dict(name="codex"))()
    tools = AssemblyTools(tmp_path / "assembly", tmp_path / "native")
    agent = AssemblyAgent(tools, backend, dict(shape_evidence=mission))
    tools.context_resources["shape_evidence"] = resource
    payload = agent.context([], 10)
    assert payload["shape_evidence"] == mission
    result = tools.call("context", dict(resource="shape_evidence:/triangles/0"))
    assert result["ok"] and json.loads(result["result"]["text"]) == resource()["triangles"][0]
    assert '"triangles":[' not in wire_json(payload)


@pytest.mark.parametrize("change", ["mesh", "units", "specifications", "references", "incomplete"])
def test_unbound_or_uncalibrated_evidence_is_rejected(evidence, change):
    source, _, specifications, references = evidence
    if change == "mesh":
        trimesh.creation.box().export(source / "calibrated.glb")
    elif change == "specifications":
        write_json(specifications, dict(model="Other"))
    elif change == "references":
        write_json(references, dict(views={}, changed=True))
    else:
        name = "physical-calibration.json" if change == "units" else "reconstruction.json"
        path = source / name
        data = json.loads(path.read_text())
        data.update(glb_units="mm") if change == "units" else data.update(status="failed")
        write_json(path, data)
        if change == "units":
            record = json.loads((source / "reconstruction.json").read_text())
            record["outputs"][name] = digest(path)
            write_json(source / "reconstruction.json", record)
    with pytest.raises(ValueError):
        prepare(*evidence)


def test_shape_arrays_are_converted_in_bounded_slices_without_losing_rows(evidence, monkeypatch):
    from types import SimpleNamespace
    import numpy as np
    from car2lego3d import shape_evidence as module

    converted = []

    class SlicedArray:
        def __init__(self, values):
            self.values = values

        def __len__(self):
            return len(self.values)

        def __getitem__(self, key):
            selected = self.values[key]
            assert len(selected) <= module.ARRAY_CHUNK_ROWS
            converted.append(len(selected))
            return selected

        def tolist(self):
            raise AssertionError("Complete mesh arrays must not become Python lists")

    vertices = np.arange(9000).reshape(-1, 3) / 1000
    triangles = np.arange(6000).reshape(-1, 3) % len(vertices)
    mesh = SimpleNamespace(vertices=SlicedArray(vertices), faces=SlicedArray(triangles),
        bounds=np.array([vertices.min(axis=0), vertices.max(axis=0)]))
    monkeypatch.setattr(module, "load_mesh", lambda _: mesh)
    summary, resource, _ = prepare(*evidence)
    result = resource()
    assert result["vertices"] == vertices.tolist() and result["triangles"] == triangles.tolist()
    assert result["provenance"] == summary["provenance"]
    assert sum(converted) == len(vertices) + len(triangles)


@pytest.mark.parametrize("existing", [False, True])
def test_shape_limit_failure_preserves_previous_resource_and_removes_temporary(evidence, monkeypatch, existing):
    from car2lego3d import shape_evidence as module

    destination = evidence[1] / "shape-evidence.json"
    destination.parent.mkdir()
    previous = b'{"previous":"keep"}'
    if existing:
        destination.write_bytes(previous)
    monkeypatch.setattr(module, "MAX_SHAPE_BYTES", 100)
    with pytest.raises(ValueError, match="resource size limit"):
        prepare(*evidence)
    assert destination.read_bytes() == previous if existing else not destination.exists()
    assert not list(destination.parent.glob("*.tmp"))


def test_shape_byte_limit_includes_utf8_and_final_delimiters(tmp_path, monkeypatch):
    import numpy as np
    from car2lego3d import shape_evidence as module

    destination = tmp_path / "shape.json"
    values = np.array([[0, 1, 2]])
    metadata = dict(label="\u8f66", provenance=dict(source="ok"))
    module._write_geometry(destination, metadata, values, values)
    original = destination.read_bytes()
    monkeypatch.setattr(module, "MAX_SHAPE_BYTES", len(original))
    module._write_geometry(destination, metadata, values, values)
    assert destination.read_bytes() == original
    monkeypatch.setattr(module, "MAX_SHAPE_BYTES", len(original) - 1)
    with pytest.raises(ValueError, match="resource size limit"):
        module._write_geometry(destination, metadata, values, values)
    assert destination.read_bytes() == original
    assert json.loads(original) == dict(metadata, vertices=values.tolist(), triangles=values.tolist())


@pytest.mark.parametrize("stage", ["load", "write"])
@pytest.mark.parametrize("changed", ["mesh", "record", "calibration", "specifications", "references"])
def test_source_drift_before_commit_preserves_resource(evidence, monkeypatch, stage, changed):
    from car2lego3d import shape_evidence as module

    source, output, specifications, references = evidence
    output.mkdir()
    destination = output / "shape-evidence.json"
    previous = b'{"previous":"verified resource"}'
    destination.write_bytes(previous)
    paths = dict(mesh=source / "calibrated.glb", record=source / "reconstruction.json",
        calibration=source / "physical-calibration.json", specifications=specifications, references=references)
    original_load, original_write = module.load_mesh, module._write_geometry
    snapshots = []

    def change():
        if changed == "mesh":
            trimesh.creation.box(extents=[2, 2, 2]).export(paths[changed])
        else:
            data = json.loads(paths[changed].read_bytes())
            data["changed_during_preparation"] = True
            write_json(paths[changed], data)

    def load(path):
        snapshots.append(path)
        assert path != paths["mesh"] and digest(path) == digest(paths["mesh"])
        mesh = original_load(path)
        if stage == "load":
            change()
        return mesh

    def write(*args, before_replace, **kwargs):
        def before_commit():
            change()
            before_replace()
        return original_write(*args, before_replace=before_commit, **kwargs)

    monkeypatch.setattr(module, "load_mesh", load)
    if stage == "write":
        monkeypatch.setattr(module, "_write_geometry", write)
    with pytest.raises(ValueError, match="input changed during preparation"):
        prepare(*evidence)
    assert destination.read_bytes() == previous
    assert snapshots and not snapshots[0].exists()
    assert not list(output.glob("*.tmp"))


def test_parser_cannot_mutate_snapshot_and_bind_different_geometry(evidence, monkeypatch):
    from car2lego3d import shape_evidence as module

    original = module.load_mesh
    snapshots = []

    def load(path):
        snapshots.append(path)
        mesh = original(path)
        trimesh.creation.box(extents=[2, 2, 2]).export(path)
        return mesh

    monkeypatch.setattr(module, "load_mesh", load)
    with pytest.raises(ValueError, match="snapshot changed during loading"):
        prepare(*evidence)
    assert not (evidence[1] / "shape-evidence.json").exists()
    assert not snapshots[0].exists()
