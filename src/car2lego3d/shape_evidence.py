"""Bind calibrated reconstruction geometry as appearance evidence for native planners."""
import json
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import NamedTemporaryFile, TemporaryDirectory

from .common import digest
from .lego import load_mesh
from .vehicle_assembly_trials import document_resource

MAX_SHAPE_BYTES = 128 * 2**20
ARRAY_CHUNK_ROWS = 1024


def _write_geometry(destination, metadata, vertices, triangles, *, before_replace=None):
    """Bound conversion and disk usage before replacing the current resource."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    encoder = json.JSONEncoder(ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    try:
        with NamedTemporaryFile(dir=destination.parent, prefix=destination.name + ".", suffix=".tmp",
                               mode="wb", delete=False) as stream:
            temporary = Path(stream.name)
            written = 0
            checksum = sha256()

            def put(text):
                nonlocal written
                data = text.encode("utf-8")
                if written + len(data) > MAX_SHAPE_BYTES:
                    raise ValueError("Shape evidence exceeds planner resource size limit")
                stream.write(data)
                checksum.update(data)
                written += len(data)

            # Stream metadata too, then convert only a bounded slice of each array.
            put("{")
            for index, (name, value) in enumerate(metadata.items()):
                if index:
                    put(",")
                put(encoder.encode(name) + ":")
                for token in encoder.iterencode(value):
                    put(token)
            arrays = (("vertices", vertices), ("triangles", triangles))
            for index, (name, values) in enumerate(arrays, start=len(metadata)):
                put(("," if index else "") + encoder.encode(name) + ":[")
                for start in range(0, len(values), ARRAY_CHUNK_ROWS):
                    if start:
                        put(",")
                    put(encoder.encode(values[start:start + ARRAY_CHUNK_ROWS].tolist())[1:-1])
                put("]")
            put("}")
        if before_replace:
            before_replace()
        temporary.replace(destination)
        return dict(sha256=checksum.hexdigest(), bytes=written)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def prepare(directory, output, specifications, references):
    directory, output = Path(directory).resolve(), Path(output)
    mesh_path = directory / "calibrated.glb"
    reconstruction = directory / "reconstruction.json"
    calibration = directory / "physical-calibration.json"
    record_bytes, physical_bytes = reconstruction.read_bytes(), calibration.read_bytes()
    record, physical = json.loads(record_bytes), json.loads(physical_bytes)
    if record.get("status") != "completed" or not str(record.get("backend", "")).startswith("Hunyuan3D-2mv"):
        raise ValueError("Shape evidence requires a completed Hunyuan multiview reconstruction")
    outputs = record.get("outputs", {})
    physical_hash = sha256(physical_bytes).hexdigest()
    if outputs.get(calibration.name) != physical_hash:
        raise ValueError("Shape evidence output checksum mismatch: " + calibration.name)
    if physical.get("glb_units") != "metres":
        raise ValueError("Shape evidence must use calibrated metres")
    spec_hash = digest(specifications)
    if any(item.get("sha256") != spec_hash for item in (physical.get("vehicle_spec", {}), record.get("vehicle_spec", {}))):
        raise ValueError("Shape evidence specifications differ from planner inputs")
    reference_hash = digest(references)
    if record.get("inputs", {}).get("manifest_sha256") != reference_hash:
        raise ValueError("Shape evidence references differ from planner inputs")
    source_hashes = {mesh_path: outputs.get(mesh_path.name), reconstruction: sha256(record_bytes).hexdigest(),
        calibration: physical_hash, Path(specifications).resolve(): spec_hash,
        Path(references).resolve(): reference_hash}

    def verify_sources():
        try:
            if any(digest(path) != expected for path, expected in source_hashes.items()):
                raise ValueError("Shape evidence input changed during preparation")
        except OSError as error:
            raise ValueError("Shape evidence input changed during preparation") from error

    verify_sources()
    destination = output / "shape-evidence.json"
    with TemporaryDirectory(prefix="car2lego-shape-") as temporary:
        frozen = Path(temporary) / mesh_path.name
        copyfile(mesh_path, frozen)
        if digest(frozen) != source_hashes[mesh_path]:
            raise ValueError("Shape evidence source snapshot checksum mismatch")
        mesh = load_mesh(frozen)
        if digest(frozen) != source_hashes[mesh_path]:
            raise ValueError("Shape evidence source snapshot changed during loading")
        geometry = dict(schema="shape-evidence.v1", units="metres", source="Hunyuan3D-2mv",
            frame=record.get("frame"), bounds_m=mesh.bounds.tolist(),
            provenance={path.name: source_hashes[path] for path in (mesh_path, reconstruction, calibration)},
            limitations=["Synthetic image reconstruction; front orientation is unverified.",
                "Bounding-box calibration is not measured shape accuracy.",
                "Appearance evidence only; no native ports, joints, retention or load evidence."],
            appearance_accepted=False, physical_verified=False)
        written = _write_geometry(destination, geometry, mesh.vertices, mesh.faces, before_replace=verify_sources)
    summary = dict(**written, storage="verified_json_file",
        units="metres", vertices=len(mesh.vertices), triangles=len(mesh.faces), bounds_m=geometry["bounds_m"],
        frame=geometry["frame"], limitations=geometry["limitations"], resource="shape_evidence",
        provenance=geometry["provenance"])
    bound = {str(path): checksum for path, checksum in source_hashes.items()}
    bound[str(destination.resolve())] = written["sha256"]
    return summary, document_resource(destination, summary["sha256"], limit=MAX_SHAPE_BYTES), bound
