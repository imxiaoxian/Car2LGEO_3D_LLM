"""Prepare a source-bound cabin support repair; verification is a separate phase."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

import numpy as np

from car2lego3d.assembly_checkpoint import copy_assets
from car2lego3d.assembly_graph import Assembly
from car2lego3d.assembly_mounts import semantic_node
from car2lego3d.assembly_tools import AssemblyTools
from car2lego3d.common import digest, write_json

SOURCE_STATE = "a259ad01c06bf7c3c2d9bfcfb3d0996bc06094c3bde1b43df533436ecb064208"
SUPPORT = "root/598c071f952715f4/182dd1c240dc6f97"


def prepare(source, output, native):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.exists() or source == output or source.is_relative_to(output) or output.is_relative_to(source):
        raise ValueError("Preserve existing runs; select a new independent output directory")
    state_path = source / "assembly/state.json"
    if digest(state_path) != SOURCE_STATE:
        raise ValueError("This repair is restricted to the recorded cabin revision 28")
    inputs = {path.relative_to(source).as_posix(): digest(path)
              for path in source.rglob("*") if path.is_file()}
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assembly = Assembly(state["text"], state["source_sha256"])
    assembly.revision, assembly.joints = state["revision"], deepcopy(state["joints"])
    graph = assembly.graph()
    nodes = {node["id"]: node for node in graph["instances"]}
    expected = np.eye(4)
    expected[:3, 3] = [110, -58, 10]
    if nodes[SUPPORT]["part"] != "3666.dat" or not np.allclose(nodes[SUPPORT]["local"], expected):
        raise ValueError("Cabin support no longer matches the recorded repair location")
    tools = AssemblyTools(output / "assembly", native)
    migrated, assets = copy_assets(source / "assembly", tools.directory, state)
    tools.restore_state(migrated)
    tools.protected_state = dict(instances={key: deepcopy(node) for key, node in nodes.items() if key != SUPPORT},
        joints=deepcopy(graph["joints"]), bindings={}, mounts=[])
    expected[0, 3] = 120
    result = tools.call("edit", dict(revision=tools.assembly.revision, operations=[
        dict(op="replace", instance=SUPPORT, part="3623.dat"),
        dict(op="transform", instance=SUPPORT, matrix=expected.tolist())]))
    if not result["ok"]:
        raise ValueError("Cabin repair rejected: " + result["error"])
    current = tools.assembly.graph()
    actual = {node["id"]: node for node in current["instances"]}
    if (nodes.keys() != actual.keys() or current["joints"] != graph["joints"]
            or tools.module_bindings != state.get("module_bindings", {})
            or any(semantic_node(actual[key]) != semantic_node(node)
                   for key, node in nodes.items() if key != SUPPORT)):
        raise ValueError("Repair changed geometry or joints outside its one permitted support")
    if inputs != {path.relative_to(source).as_posix(): digest(path)
                  for path in source.rglob("*") if path.is_file()}:
        raise ValueError("Original cabin run changed while preparing repair")
    record = dict(schema="cabin-support-repair.v1", source=str(source), source_files=inputs,
        asset_transfer=assets, revision=current["revision"], state_sha256=digest(tools.directory / "state.json"),
        changed_instance=SUPPORT, old_part="3666.dat", new_part="3623.dat", old_position=[110, -58, 10],
        new_position=[120, -58, 10], protected_geometry_unchanged=True, source_unchanged=True,
        native_static="unverified", ordinary_motion="unverified", linkage_motion="unverified", io="unverified",
        live_planner=False, planner_cabin_integration_pass=False, appearance="unverified", physical="unverified",
        rationale="Shorten support from X=50..170 to X=90..150 LDU, preserving native stud positions "
            "100/120/140 and the recorded seat-platform/base contacts. Full native motion must confirm clearance.")
    write_json(output / "repair.json", record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native", type=Path, default=Path("D:/lego/Studio 2.0/ldraw"))
    args = parser.parse_args()
    result = prepare(args.source, args.output, args.native)
    print(json.dumps({key: result[key] for key in ("revision", "state_sha256", "native_static", "ordinary_motion")}))


if __name__ == "__main__":
    main()
