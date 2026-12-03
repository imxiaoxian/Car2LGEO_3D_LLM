"""Cache and input-integrity checks; mocked renders do not certify real pixels."""
from contextlib import nullcontext
import json
from pathlib import Path

import pytest

from car2lego3d import assembly_presentation as presentation
from car2lego3d.common import write_json


@pytest.fixture
def renderer(tmp_path, monkeypatch):
    script = tmp_path / "scripts/render_assembly_delivery.py"
    script.parent.mkdir()
    script.write_text("delivery-renderer")
    host, binary, glb = (tmp_path / name for name in ("host.py", "blender.exe", "assembly.glb"))
    for path in (host, binary, glb):
        path.write_bytes(path.name.encode())
    monkeypatch.setattr(presentation, "ROOT", tmp_path)
    monkeypatch.setattr(presentation, "__file__", str(host))
    monkeypatch.setattr(presentation, "blender_binary", lambda _: binary)
    monkeypatch.setattr(presentation, "GPULock", lambda **kwargs: nullcontext())
    calls = []
    mutate = []

    def run(command, **kwargs):
        output = Path(command[-1])
        calls.append(output)
        images = []
        for index in range(14):
            name = str(index) + ".png"
            (output / name).write_bytes(b"mocked-output")
            images.append(dict(file=name))
        (output / "assembly.blend").write_bytes(b"mocked-blend")
        write_json(output / "presentation.json", dict(images=images))
        for path in mutate:
            path.write_bytes(b"changed during rendering")

    monkeypatch.setattr(presentation.subprocess, "run", run)
    return dict(glb=glb, binary=binary, host=host, script=script, calls=calls, mutate=mutate,
                output=tmp_path / "output")


def test_delivery_reuses_only_complete_unchanged_evidence(renderer):
    first = presentation.render(renderer["glb"], renderer["output"])
    assert presentation.render(renderer["glb"], renderer["output"]) == first
    assert len(renderer["calls"]) == 1
    assert first["appearance"] == first["physical"] == "unverified"


@pytest.mark.parametrize("asset", ["glb", "binary", "host", "script", "blend", "image"])
def test_delivery_rejects_cache_when_an_input_or_delivered_asset_changes(renderer, asset):
    presentation.render(renderer["glb"], renderer["output"])
    path = (renderer["output"] / {"blend": "assembly.blend", "image": "0.png"}[asset]
            if asset in {"blend", "image"} else renderer[asset])
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="different or incomplete evidence"):
        presentation.render(renderer["glb"], renderer["output"])
    assert len(renderer["calls"]) == 1


@pytest.mark.parametrize("asset", ["glb", "binary", "host", "script"])
def test_delivery_refuses_to_bind_results_to_inputs_changed_during_render(renderer, asset):
    renderer["mutate"].append(renderer[asset])
    with pytest.raises(ValueError, match="inputs changed while rendering"):
        presentation.render(renderer["glb"], renderer["output"])
    manifest = json.loads((renderer["output"] / "presentation.json").read_text())
    assert "inputs" not in manifest and "blend_sha256" not in manifest


@pytest.mark.parametrize("asset", ["glb", "binary", "host", "script"])
def test_preview_refuses_changed_inputs_before_committing_manifest(renderer, monkeypatch, asset):
    from PIL import Image
    preview_script = renderer["script"].with_name("render_assembly_preview.py")
    preview_script.write_text("preview-renderer")
    changed = preview_script if asset == "script" else renderer[asset]

    def run(command, **kwargs):
        output = Path(command[-1])
        images = []
        for view in ("front", "back", "left", "right", "top", "isometric"):
            name = view + ".png"
            Image.new("RGB", (480, 360), "white").save(output / name)
            images.append(dict(view=view, file=name, camera=dict(complete_geometry_in_frame=True)))
        write_json(output / "views.json", dict(images=images))
        changed.write_bytes(b"changed while rendering")

    monkeypatch.setattr(presentation.subprocess, "run", run)
    with pytest.raises(ValueError, match="Preview inputs changed while rendering"):
        presentation.preview(renderer["glb"], renderer["output"])
    assert not list(renderer["output"].rglob("preview.json"))
