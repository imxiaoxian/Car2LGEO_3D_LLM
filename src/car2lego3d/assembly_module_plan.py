"""Execute bounded object-level module plans with native interfaces and one commit."""
from copy import deepcopy
from collections import Counter
from graphlib import CycleError, TopologicalSorter

from jsonschema import Draft202012Validator
import numpy as np

from .assembly_graph import rigid
from .assembly_protocol import M, S, V, obj
from .assembly_requirements import identity

VERSION = "native-object-module-plan.v1"
NAME = dict(type="string", pattern="^[A-Za-z][A-Za-z0-9_-]{0,63}$")
BOUNDS = dict(type="array", items=V, minItems=2, maxItems=2)
INTERFACE = obj(dict(position_ldu=V, direction=V,
    kind=dict(enum=["stud", "hole", "axle", "fixed", "hinge"]), part=S),
    ["position_ldu", "direction", "kind"])
SOURCE = {"oneOf": [
    obj(dict(kind=dict(const="expand"), expander=S, parameters=dict(type="object")), ["kind", "expander", "parameters"]),
    obj(dict(kind=dict(const="clone"), instance=S), ["kind", "instance"]),
    obj(dict(kind=dict(const="graft"), module_id=S), ["kind", "module_id"])]}
MOUNT = obj(dict(source=NAME, target_module=NAME, target=NAME), ["source", "target_module", "target"])
MODULE = obj(dict(id=NAME, source=SOURCE, matrix=M, parent=S,
    dependencies=dict(type="array", items=NAME, maxItems=64, uniqueItems=True),
    interfaces=dict(type="object", propertyNames=NAME, additionalProperties=INTERFACE, maxProperties=32),
    mount=MOUNT, envelope_ldu=BOUNDS), ["id", "source", "matrix", "dependencies", "interfaces", "envelope_ldu"])
PLAN = obj(dict(schema=dict(const=VERSION),
    frame=obj(dict(unit=dict(const="LDU"), axes=dict(const="X_length_Y_down_Z_width"), envelope_ldu=BOUNDS),
        ["unit", "axes", "envelope_ldu"]),
    modules=dict(type="array", items=MODULE, minItems=1, maxItems=64)), ["schema", "frame", "modules"])


def contract():
    from .assembly_vehicle_recipes import compact_vehicle_plan
    return dict(schema=VERSION, plan=PLAN, max_parts=20000,
        automotive_example=dict(status="unverified_integration_candidate", plan=compact_vehicle_plan(),
            scope="Common native size/frame for chassis, cabin and two compact doors; no body, steering-wheel transmission or inherited motion pass."),
        start="Submit revision,plan,strict. Plan contains schema,frame,modules. Each module has id,source,matrix,"
            "dependencies,interfaces,envelope_ldu; optional parent,mount. Sources: expand(expander,parameters),"
            "clone(instance),graft(module_id). Interface fields: position_ldu,direction,kind,part?. "
            "Native checks do not certify motion or appearance.",
        interfaces="Positions/directions are module-local native connector anchors, not invented leaf coordinates. "
            "Only a unique observed native port with matching kind, direction and position (0.25 LDU) is accepted.",
        scale="All modules use one LDraw frame. Both local module and whole-object native bounds must fit declared envelopes. "
            "Native parts are never scaled. Interface seating can change a module placement and is remeasured.",
        reuse="clone keeps descendant joints, omits its root joint; graft has no inferred kinematic acceptance. "
            "Moving interfaces must be articulated and checked separately. parent and clone.instance may use "
            "$module_id for an earlier declared dependency; other values are actual existing instance IDs.",
        acceptance="Atomic assembly revision; native static pass only. Candidates, role semantics, full motion, pixels, "
            "Studio and physical checks remain separate. strict=false permits incomplete installation only.")


def validate_plan(plan):
    Draft202012Validator(PLAN).validate(plan)
    modules = {row["id"]: row for row in plan["modules"]}
    if len(modules) != len(plan["modules"]):
        raise ValueError("Module plan IDs must be unique")
    for bounds in [plan["frame"]["envelope_ldu"], *[row["envelope_ldu"] for row in modules.values()]]:
        if not np.isfinite(bounds).all() or np.any(np.asarray(bounds[0]) >= bounds[1]):
            raise ValueError("Module plan envelopes need finite increasing bounds")
    for name, row in modules.items():
        if not rigid(row["matrix"]):
            raise ValueError("Module plan placement must be rigid; scale the design, never native parts")
        if name in row["dependencies"] or not set(row["dependencies"]) <= modules.keys():
            raise ValueError("Module plan has self or unknown dependencies")
        references = [row.get("parent", "root")]
        if row["source"]["kind"] == "clone":
            references.append(row["source"]["instance"])
        if any(value.startswith("$") and value[1:] not in row["dependencies"] for value in references):
            raise ValueError("Module parent/clone references need declared dependencies")
        for port in row["interfaces"].values():
            if not np.isfinite(port["position_ldu"]).all() or not np.isclose(np.linalg.norm(port["direction"]), 1):
                raise ValueError("Module interface needs a finite position and unit direction")
        if "mount" in row:
            mount = row["mount"]
            if mount["target_module"] not in row["dependencies"]:
                raise ValueError("Mount target must be a declared module dependency")
            if (mount["source"] not in row["interfaces"] or mount["target"] not in
                    modules[mount["target_module"]]["interfaces"]):
                raise ValueError("Mount references an undeclared native interface")
    try:
        order = list(TopologicalSorter({name: row["dependencies"] for name, row in modules.items()}).static_order())
    except CycleError as error:
        raise ValueError("Module plan dependencies contain a cycle") from error
    return modules, order


def native_interface(tools, root, selector):
    from .assembly_catalog import world_ports
    graph = tools.assembly.graph()
    nodes = {node["id"]: node for node in graph["instances"]}
    if root not in nodes:
        raise ValueError("Native interface module root is missing")
    frame = np.linalg.inv(np.asarray(nodes[root]["world"]))
    members = [node for node in nodes.values() if node["kind"] == "part"
               and (node["id"] == root or node["id"].startswith(root + "/"))]
    ports, unknown = world_ports(members, tools.catalog, tools.checkpoint)
    if unknown:
        raise ValueError("Module interfaces require complete native connector evidence")
    matches = []
    for index, (instance, port, position, direction, _) in enumerate(ports):
        if tools.checkpoint and index % 1024 == 0:
            tools.checkpoint()
        if (port.kind != selector["kind"] or (port.kind in {"stud", "hole"}
                and (port.area < 4 or port.altitude in {0, -1}))):
            continue
        if selector.get("part") and nodes[instance]["part"] != selector["part"]:
            continue
        local = (frame @ [*position, 1])[:3]
        if (np.linalg.norm(local - selector["position_ldu"]) <= .25
                and (frame[:3, :3] @ direction) @ selector["direction"] >= .9999):
            matches.append(dict(instance=instance, port=port.id))
    if len(matches) != 1:
        raise ValueError(f"Module interface must identify one actual native port; found {len(matches)}")
    return matches[0]


def native_bounds(tools, root=None, *, local=False):
    from .assembly_inspection import part_bounds
    graph = tools.assembly.graph()
    nodes = {node["id"]: node for node in graph["instances"]}
    frame = np.linalg.inv(np.asarray(nodes[root]["world"])) if local else np.eye(4)
    bounds, cache = [], {}
    for node in nodes.values():
        if node["kind"] != "part" or (root and node["id"] != root and not node["id"].startswith(root + "/")):
            continue
        if tools.checkpoint:
            tools.checkpoint()
        part = node["part"]
        if part not in cache:
            low, high = part_bounds(tools.catalog, part)["bounds"]
            cache[part] = np.array([[x, y, z] for x in (low[0], high[0])
                for y in (low[1], high[1]) for z in (low[2], high[2])])
        matrix = frame @ node["world"]
        points = cache[part] @ matrix[:3, :3].T + matrix[:3, 3]
        bounds.extend([points.min(axis=0), points.max(axis=0)])
    if not bounds:
        raise ValueError("Module plan cannot contain empty geometry")
    return np.array([np.min(bounds, axis=0), np.max(bounds, axis=0)])


def fits(actual, envelope):
    low, high = np.asarray(envelope)
    return np.all(actual[0] >= low - .1) and np.all(actual[1] <= high + .1)


def apply(tools, revision, plan, strict=True):
    from .assembly_catalog import validate
    from .assembly_expansion import expand, native_failure
    modules, order = validate_plan(plan)
    if revision != tools.assembly.revision:
        raise ValueError("Stale assembly revision")
    previous_parts = {node["id"] for node in tools.assembly.graph()["instances"] if node["kind"] == "part"}
    roots, installed = {}, {}
    for name in order:
        if tools.checkpoint:
            tools.checkpoint()
        row = modules[name]
        source = row["source"]
        parent = row.get("parent", "root")
        parent = roots[parent[1:]] if parent.startswith("$") else parent
        if source["kind"] == "expand":
            result = expand(tools, tools.assembly.revision, source["expander"], source["parameters"],
                matrix=row["matrix"], parent=parent, strict=False)
            root = result["instance"]
            generation = dict(expander=source["expander"], resource=result["module_resource"],
                              pointer=result["module_pointer"])
        elif source["kind"] == "clone":
            instance = source["instance"]
            instance = roots[instance[1:]] if instance.startswith("$") else instance
            result = tools.tool_edit(tools.assembly.revision, [dict(op="clone", alias="module",
                source=instance, parent=parent, matrix=row["matrix"])])
            root = result["aliases"]["module"]
            generation = None
        else:
            previous = {node["id"] for node in tools.assembly.graph()["instances"]}
            tools.tool_graft(tools.assembly.revision, source["module_id"], row["matrix"], parent=parent)
            root, = [node["id"] for node in tools.assembly.graph()["instances"]
                     if node["id"] not in previous and node["parent"] == parent]
            generation = None
        roots[name] = root
        if sum(item["quantity"] for item in tools.assembly.bom()) > 20000:
            raise ValueError("Module plan exceeds the 20,000 part budget")
        # Installation can remain incomplete, but a generator/reused module must be internally valid.
        graph = tools.assembly.graph()
        scoped = dict(graph, instances=[node for node in graph["instances"]
            if node["id"] == root or node["id"].startswith(root + "/")])
        checked = validate(scoped, tools.catalog, checkpoint=tools.checkpoint)
        if checked["status"] != "pass":
            raise native_failure(tools, checked, "plan-module-" + name, scoped)
        if "mount" in row:
            mount = row["mount"]
            a = native_interface(tools, root, row["interfaces"][mount["source"]])
            target_name = mount["target_module"]
            b = native_interface(tools, roots[target_name], modules[target_name]["interfaces"][mount["target"]])
            tools.tool_snap(tools.assembly.revision, a["instance"], a["port"], b["instance"], b["port"], moving=root)
        interfaces = {key: native_interface(tools, root, selector) for key, selector in row["interfaces"].items()}
        actual = native_bounds(tools, root, local=True)
        if not fits(actual, row["envelope_ldu"]):
            raise ValueError("Module exceeds its common-scale envelope: " + name)
        installed[name] = dict(instance=root, bounds_ldu=actual.tolist(), interfaces=interfaces)
        if generation:
            installed[name]["generation"] = generation
    # Later children can change a prerequisite's bounds or introduce ambiguous anchors.
    for name in order:
        row, root = modules[name], roots[name]
        actual = native_bounds(tools, root, local=True)
        if not fits(actual, row["envelope_ldu"]):
            raise ValueError("Installed module exceeds its final common-scale envelope: " + name)
        installed[name].update(bounds_ldu=actual.tolist(), interfaces={
            key: native_interface(tools, root, selector) for key, selector in row["interfaces"].items()})
    actual = native_bounds(tools)
    if not fits(actual, plan["frame"]["envelope_ldu"]):
        raise ValueError("Combined assembly exceeds the common object-scale envelope")
    checked = validate(tools.assembly.graph(), tools.catalog, checkpoint=tools.checkpoint)
    if strict and checked["status"] != "pass":
        raise native_failure(tools, checked, "plan-installation", tools.assembly.graph())
    tools.assembly.revision = revision + 1
    key = identity(dict(plan=plan, base_revision=revision, source=tools.assembly.source_hash))
    parts = Counter(node["part"] for node in tools.assembly.graph()["instances"]
                    if node["kind"] == "part" and node["id"] not in previous_parts)
    bom = [dict(part=part, quantity=quantity) for part, quantity in sorted(parts.items())]
    tools.module_plans[key] = dict(plan=deepcopy(plan), modules=installed, revision=revision + 1,
        native_status=checked["status"], bom=bom, acceptance="provisional_digital_only")
    return dict(revision=revision + 1, plan_id=key,
        modules={name: dict(instance=roots[name]) for name in order[:12]},
        modules_omitted=max(0, len(order) - 12), resource="module_plans", pointer="/" + key,
        native_bom=bom[:32], native_bom_omitted=max(0, len(bom) - 32),
        part_count=sum(item["quantity"] for item in tools.assembly.bom()),
        native_status=checked["status"], bounds_ldu=actual.tolist(),
        motion="unverified", semantic_roles="unverified", appearance="unverified", physical="unverified")
