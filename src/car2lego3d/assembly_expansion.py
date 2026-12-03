"""Host-owned module expansion; planners specify dimensions, never every leaf pose."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from jsonschema import Draft202012Validator
import numpy as np

from .assembly_graph import Assembly, reference, reference_line, rigid
from .assembly_protocol import I, obj

VERSION = "native-module-expansion.v7"
POSITIVE = dict(type="integer", minimum=1, maximum=128)
CUTOUT = obj({key: POSITIVE if key in {"length", "width"} else I
              for key in ("x", "z", "length", "width")}, ["x", "z", "length", "width"])
PARAMETERS = obj(dict(length_studs=POSITIVE, width_studs=POSITIVE,
    layers=dict(type="integer", minimum=1, maximum=8), color=I,
    cutouts=dict(type="array", items=CUTOUT, maxItems=32)),
    ["length_studs", "width_studs", "layers", "color"])
WHEEL_PARAMETERS = obj(dict(rim_color=I, tyre_color=I, pin_color=I),
    ["rim_color", "tyre_color", "pin_color"])


def expanders():
    from .assembly_vehicle_recipes import contracts
    return dict(schema=VERSION, module_plans=dict(tool="apply_module_plan",
        schema="native-object-module-plan.v1", contract_resource="guide:/module_plan"),
        expanders=[dict(id="plate_panel.v1", parameters=PARAMETERS,
        purpose="Flat multilayer floor/panel with rectangular through-openings, not a vehicle or mechanism.",
        frame="LDraw/LDU; centered X/Z; underside Y=0; layers extend upward (-Y). One stud=20 LDU, plate=8 LDU.",
        native_parts="Existing rectangular plate packer palette; no scaled parts or silent dimension changes.",
        limits=dict(max_cells=131072, max_parts=20000),
        acceptance="Requires connected native geometry internally; mount, motion, semantics and appearance need separate checks."),
        dict(id="wheel_axle_pin.v1", parameters=WHEEL_PARAMETERS,
            purpose="Fixed native wheel/rim/axle-pin module; not a complete axle, steering system or vehicle.",
            frame="LDraw/LDU; rim/tyre center at origin, axle along Z, mounting pin toward +Z. No size scaling.",
            native_parts=["55982.dat", "89201.dat", "3749.dat"],
            supported_size="Only the native 14 x 18 rim and 14/26 x 18 tyre pairing. Query actual geometry/ports for mounting.",
            limits=dict(max_parts=3),
            acceptance="Native static checks mandatory; a rolling joint, motion, axial retention, load and appearance remain unverified."),
        *contracts()])


def _panel_tiles(cells, length, width, layers, pattern, checkpoint):
    from .lego import pack
    plates = []
    for layer in range(layers):
        if checkpoint:
            checkpoint()
        transpose = layer % 2 == 1
        layer_cells = {(z, x, 0) if transpose else (x, z, 0): color
                       for (x, z, k), color in cells.items() if k == layer}
        dx, dz, rotate_core, rotate_border, rotate_base = pattern
        cut_x, cut_z = (min(dx, width - 1), min(dz, length - 1)) if transpose else (0, 0)
        core = {point: value for point, value in layer_cells.items()
                if point[0] >= cut_x and point[1] >= cut_z}
        border = {point: value for point, value in layer_cells.items() if point not in core}
        packed = [*pack(core, allow_rotated=rotate_core if transpose else rotate_base, checkpoint=checkpoint),
                  *pack(border, allow_rotated=rotate_border, checkpoint=checkpoint)]
        for plate in packed:
            plates.append(replace(plate, z=layer, **dict(x=plate.y, y=plate.x,
                width=plate.depth, depth=plate.width,
                rotated=not plate.rotated if plate.width != plate.depth else False))
                if transpose else replace(plate, z=layer))
    return plates


def _panel_components(plates, checkpoint):
    owners, parents = {}, list(range(len(plates)))

    def root(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for index, plate in enumerate(plates):
        if checkpoint:
            checkpoint()
        for x, z, layer in plate.cells():
            below = owners.get((x, z, layer - 1))
            if below is not None:
                parents[root(index)] = root(below)
            owners[x, z, layer] = index
    return len({root(index) for index in range(len(plates))})


def compile_panel(parameters, checkpoint=None):
    Draft202012Validator(PARAMETERS).validate(parameters)
    length, width, layers, color = (parameters[k] for k in ("length_studs", "width_studs", "layers", "color"))
    if length * width * layers > 131072:
        raise ValueError("Module cell budget exceeded")
    holes = set()
    for hole in parameters.get("cutouts", []):
        x, z, dx, dz = (hole[k] for k in ("x", "z", "length", "width"))
        if x + dx > length or z + dz > width:
            raise ValueError("Cutout extends outside requested module")
        holes.update((a, b) for a in range(x, x + dx) for b in range(z, z + dz))
    cells = {(x, z, layer): color for layer in range(layers)
             for x in range(length) for z in range(width) if (x, z) not in holes}
    if not cells:
        raise ValueError("Module has no occupied cells")
    if checkpoint:
        checkpoint()
    # Select a connected discrete covering before the independent native check.
    patterns = [(1, 1, False, False, False), *[(dx, dz, rotate, True, base)
        for base in (True, False) for dx, dz in ((0, 1), (1, 0), (1, 1), (0, 0), (1, 3))
        for rotate in (True, False)]]
    for pattern in patterns:
        plates = _panel_tiles(cells, length, width, layers, pattern, checkpoint)
        if _panel_components(plates, checkpoint) == 1 or layers == 1:
            break
    if len(plates) > 20000:
        raise ValueError("Expanded part budget exceeded")
    lines, layer = ["0 FILE expanded.ldr"], None
    for plate in plates:
        if checkpoint:
            checkpoint()
        if plate.z != layer:
            lines.append("0 STEP")
            layer = plate.z
        matrix = np.eye(4)
        if plate.rotated:
            matrix[:3, :3] = [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]
        matrix[:3, 3] = [(plate.x + (plate.width - length) / 2) * 20,
                        -(plate.z + 1) * 8, (plate.y + (plate.depth - width) / 2) * 20]
        lines.append(reference_line(dict(name=plate.part + ".dat", color=color, matrix=matrix)))
    lines.append("0 NOFILE")
    return Assembly("\n".join(lines) + "\n"), dict(cells=len(cells), requested=deepcopy(parameters))


def compile_wheel(parameters, checkpoint=None):
    """Fixed native mating arrangement; dimensions are not adjustable by a planner."""
    Draft202012Validator(WHEEL_PARAMETERS).validate(parameters)
    lines = ["0 FILE expanded.ldr"]
    for part, color, rotation, position in (
        ("55982.dat", parameters["rim_color"], np.eye(3), [0, 0, 0]),
        ("89201.dat", parameters["tyre_color"], np.eye(3), [0, 0, 0]),
        ("3749.dat", parameters["pin_color"], [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], [0, 0, 20])):
        if checkpoint:
            checkpoint()
        matrix = np.eye(4)
        matrix[:3, :3], matrix[:3, 3] = rotation, position
        lines.append(reference_line(dict(name=part, color=color, matrix=matrix)))
    lines.append("0 NOFILE")
    return Assembly("\n".join(lines) + "\n"), dict(requested=deepcopy(parameters),
        fixed_native_pairing=True, axis="Z", rolling_joint="not_declared", retention="unverified")


class ModuleExpansionError(ValueError):
    def __init__(self, diagnostic):
        self.diagnostic = diagnostic
        super().__init__("Module expansion native check failed: " + json.dumps(diagnostic))


def native_failure(tools, report, stage, graph=None):
    from .assembly_requirements import identity
    from .common import write_json
    full = dict(stage=stage, report=report, graph=graph)
    key = identity(full)
    resource = "expansion-diagnostic:" + key
    tools.context_resources[resource] = full
    path = tools.directory / "module-expansion-failures" / (key + ".json")
    write_json(path, full)
    return ModuleExpansionError(dict(
        stage=stage, status=report["status"], gates=report["gates"],
        components=len(report["components"]), collisions=report["collisions"][:4],
        unknown=report["unknown"][:4], resource=resource, file=str(path.relative_to(tools.directory))))


def portable_evidence(records, catalog):
    roots = [*catalog.packages, catalog.root]
    result = []
    for row in records:
        path = Path(row["file"])
        logical = next(("native/" + path.relative_to(root.resolve()).as_posix()
                        for root in roots if path.is_relative_to(root.resolve())),
                       "implementation/" + path.name)
        result.append(dict(file=logical, sha256=row["sha256"]))
    return sorted(result, key=lambda row: (row["file"], row["sha256"] or ""))


def expand(tools, revision, expander, parameters, matrix=None, parent="root", strict=True):
    """Compile a module, then commit its occurrence and all leaves in one revision."""
    from .assembly_catalog import validate
    from .assembly_catalog import NativeCatalog
    from .assembly_evidence import files_current, snapshot_files
    from . import lego
    from .assembly_materials import palette, rgba
    from .assembly_inspection import part_bounds
    from .assembly_requirements import identity
    from .assembly_vehicle_recipes import COMPILERS

    if revision != tools.assembly.revision:
        raise ValueError("Stale assembly revision")
    compilers = {"plate_panel.v1": compile_panel, "wheel_axle_pin.v1": compile_wheel, **COMPILERS}
    if expander not in compilers:
        raise ValueError("Unknown module expander; query_expanders lists implemented contracts")
    matrix = np.eye(4).tolist() if matrix is None else matrix
    if not rigid(matrix):
        raise ValueError("Module placement must be rigid; native parts cannot be resized")
    module, packing = compilers[expander](parameters, tools.checkpoint)
    # A fresh resolver scopes provenance to this expansion, not previous searches.
    catalog = NativeCatalog(tools.catalog_root, tools.catalog.packages)
    palette_inputs = snapshot_files([tools.catalog_root / "LDConfig.ldr",
        tools.catalog_root.parent / "data/StudioColorDefinition.txt"])
    colors = palette(tools.catalog_root)
    if any(rgba(row["color"], colors) is None for row in module.bom()):
        raise ValueError("Unknown native color")
    selected, inputs = [], []
    for row in module.bom():
        if tools.checkpoint:
            tools.checkpoint()
        name = row["part"]
        native = catalog.part(name)
        if native["status"] != "pass":
            raise ValueError("Expander requires complete native evidence: " + name)
        bounds = part_bounds(catalog, name)
        if expander == "plate_panel.v1":
            w, d = lego.PARTS[name.removesuffix(".dat")]
            if not np.allclose(np.asarray(bounds["dimensions"])[[0, 2]], [w * 20, d * 20], atol=.1):
                raise ValueError("Native footprint disagrees with packer: " + name)
            low, high = np.asarray(bounds["bounds"])
            if not (np.allclose(low[[0, 2]], [-w * 10, -d * 10], atol=.1)
                    and np.allclose(high[[0, 2]], [w * 10, d * 10], atol=.1)
                    and abs(high[1] - 8) <= .1 and -4.1 <= low[1] <= .1):
                raise ValueError("Native plate origin/body height disagrees with packer: " + name)
        selected.append(dict(part=name, color=row["color"], quantity=row["quantity"], hashes=native["hashes"]))
        inputs.extend(native["evidence_sources"].values())
    consumed = catalog.library.dependency_record()["files"]
    inputs.extend(item["file"] for item in consumed)
    inputs.extend(item["file"] for item in palette_inputs)
    inputs.extend(Path(__file__).with_name(name) for name in (
        "assembly_expansion.py", "assembly_vehicle_recipes.py", "lego.py", "assembly_catalog.py", "part_library.py",
        "native_ports.py", "assembly_materials.py", "assembly_graph.py", "ldraw_document.py",
        "assembly_tools.py", "assembly_motion.py"))
    dependencies = snapshot_files(inputs)
    expected = {row["file"]: row["sha256"] for row in [*consumed, *palette_inputs]}
    for part in selected:
        native = catalog.part(part["part"])
        if native["hashes"] != part["hashes"]:
            raise ValueError("Native part evidence changed during expansion")
        expected.update({str(Path(path).resolve()): part["hashes"][kind]
                         for kind, path in native["evidence_sources"].items()})
    if any(row["file"] in expected and row["sha256"] != expected[row["file"]] for row in dependencies):
        raise ValueError("Consumed expansion evidence changed")
    internal = validate(module.graph(), catalog, checkpoint=tools.checkpoint)
    if internal["status"] != "pass":
        raise native_failure(tools, internal, "internal", module.graph())
    if not files_current(dependencies):
        raise ValueError("Module expansion evidence changed")
    before = deepcopy(tools.assembly)
    try:
        identity_evidence = portable_evidence(dependencies, catalog)
        key = identity(dict(expander=expander, parameters=parameters, evidence=identity_evidence))
        name = "expanded-" + key + ".ldr"
        names = {section: name if section == module.root else "expanded-" + key + "-"
                 + sha256(section.encode("utf-8")).hexdigest()[:16] + ".ldr" for section in module.sections}
        for section, rows in module.sections.items():
            copied = deepcopy(rows)
            for row in copied:
                ref = reference(row["line"])
                if ref and ref["name"] in names:
                    ref["name"] = names[ref["name"]]
                    row["line"] = reference_line(ref)
            if names[section] in tools.assembly.sections and tools.assembly.sections[names[section]] != copied:
                raise ValueError("Generated module definition already differs")
            tools.assembly.sections[names[section]] = copied
        result = tools.assembly.transact(revision, [dict(op="add", part=name, parent=parent,
            color=16, matrix=matrix, alias="module")])
        root = result["aliases"]["module"]
        joints = []
        for request in packing.get("joint_requests", []):
            arguments = deepcopy(request)
            for field in ("instance", "source", "target"):
                arguments[field] = root + arguments[field].removeprefix("root")
            joint = tools.tool_articulate(tools.assembly.revision, **arguments)
            joints.append(dict(instance=joint["instance"], joint=joint["joint"], contact=joint["contact"]))
        # Joint declarations and leaf creation are one externally visible transaction.
        tools.assembly.revision = revision + 1
        check = validate(tools.assembly.graph(), catalog, checkpoint=tools.checkpoint) if strict else None
        if check is not None and check["status"] != "pass":
            raise native_failure(tools, check, "installation", tools.assembly.graph())
        if tools.checkpoint:
            tools.checkpoint()
        if not files_current(dependencies):
            raise ValueError("Module expansion evidence changed before commit")
        manifest = dict(schema=VERSION, expander=expander, parameters=deepcopy(parameters), packing=packing,
            generated_text_sha256=sha256(module.text().encode("utf-8")).hexdigest(),
            generated_text=module.text(), section=name, native_parts=selected, evidence_files=dependencies,
            identity_evidence=identity_evidence,
            sections=names,
            internal_native_status=internal["status"], acceptance="provisional_digital_only")
        path = tools.directory / "module-expansions" / (key + ".json")
        previous = tools.expansion_records.get(key, {})
        tools.expansion_records[key] = dict(manifest=manifest, file=str(path.relative_to(tools.directory)),
            occurrences=[*previous.get("occurrences", []), root],
            joint_installations={**previous.get("joint_installations", {}), root: joints})
        return dict(revision=tools.assembly.revision, instance=result["aliases"]["module"],
            expander=expander, part_count=sum(row["quantity"] for row in selected), bom=module.bom(),
            joint_count=len(joints),
            parameters=deepcopy(parameters),
            manifest=dict(file=str(path.relative_to(tools.directory)), content_sha256=identity(manifest)),
            module_resource="module_expansions", module_pointer="/" + key,
            internal_native_status="pass", installation_status=check["status"] if check else "unverified",
            motion="unverified", semantic_roles="unverified", appearance="unverified", physical="unverified",
            graph_resource="graph", leaf_poses="Host-generated; inspect graph/instances for exact poses.")
    except Exception:
        tools.assembly = before
        raise
