"""Native automotive recipes; all coordinates and part choices belong to the host."""
from copy import deepcopy

from jsonschema import Draft202012Validator
import numpy as np

from .assembly_graph import Assembly
from .assembly_protocol import I, obj

RY = [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]
RY_BACK = [[0, 0, -1], [0, 1, 0], [1, 0, 0]]
TURN = [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]
RZ = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
CHASSIS = obj(dict(structure_color=I, rim_color=I, tyre_color=I),
    ["structure_color", "rim_color", "tyre_color"])
CABIN = obj(dict(seat_color=I, trim_color=I), ["seat_color", "trim_color"])
DOOR = obj(dict(panel_color=I, mount_color=I,
    length_studs=dict(type="integer", enum=[4, 6, 8]), side=dict(enum=["left", "right"])),
    ["panel_color", "mount_color", "length_studs", "side"])


def contracts():
    return [dict(id="compact_linked_chassis.v1", parameters=CHASSIS,
        purpose="20-part four-wheel chassis with two steering carriers, a closed tie bar and four rolling subtrees.",
        frame="LDU; X front-to-rear, Y down, Z width. Front/rear axle planes X=40/160; wheel centers Z=+/-90.",
        supported_size="Fixed 120 LDU wheelbase and 180 LDU wheel-center track; no dimensional scaling.",
        limits=dict(max_parts=20),
        acceptance="Seven joints are derived again from native contacts. Static, ordinary/linked motion, retention and load require current checks."),
        dict(id="compact_two_seat_cabin.v1", parameters=CABIN,
            purpose="Eight-part fixed two-seat cabin with dashboard and steering wheel, using a shortened support.",
            frame="Same compact chassis LDU frame; native mount pin at [170,-40,0], toward +X.",
            supported_size="Fixed two-seat arrangement for the 120 LDU wheelbase; no steering-wheel transmission or dimensions inferred.",
            limits=dict(max_parts=8),
            acceptance="New shortened support is unverified until combined ordinary/linked motion; no inherited cabin acceptance."),
        dict(id="compact_scissor_door.v1", parameters=DOOR,
            purpose="Brick-built door and fixed hinge support with a native transverse axle contact.",
            frame="LDU; mount brick at origin; panel extends +X, outward -Z/+Z for left/right. Both open upward.",
            supported_size="4, 6 or 8 stud long native plate/brick panel; 4 studs fits an 80 LDU length envelope.",
            limits=dict(max_parts=9),
            acceptance="One native-derived 0..90 (left) or -90..0 (right) degree door joint; full motion and appearance require checks.")]


class Recipe:
    def __init__(self, checkpoint):
        self.assembly = Assembly("0 FILE expanded.ldr\n0 Host automotive recipe\n0 NOFILE\n")
        self.checkpoint, self.ids, self.joints = checkpoint, {}, []

    def add(self, name, part, position=(0, 0, 0), rotation=None, *, parent=None, color=16, module=False):
        if self.checkpoint:
            self.checkpoint()
        matrix = np.eye(4)
        matrix[:3, 3] = position
        if rotation is not None:
            matrix[:3, :3] = rotation
        result = self.assembly.transact(self.assembly.revision, [dict(
            op="module" if module else "add", **({"name": part} if module else {"part": part}),
            parent=self.ids[parent] if parent else "root", matrix=matrix.tolist(), color=color, alias="new")])
        self.ids[name] = result["aliases"]["new"]

    def joint(self, moving, source, source_port, target, target_port, limits, purpose):
        self.joints.append(dict(instance=self.ids[moving], source=self.ids[source], source_port=source_port,
            target=self.ids[target], target_port=target_port, limits=limits, purpose=purpose))

    def finish(self, parameters, sources):
        return self.assembly, dict(requested=deepcopy(parameters), joint_requests=self.joints,
            named_instances=deepcopy(self.ids), recipe_sources=sources,
            native_dimensions="unscaled", acceptance="unverified")


def compile_chassis(parameters, checkpoint=None):
    Draft202012Validator(CHASSIS).validate(parameters)
    r = Recipe(checkpoint)
    structure, rim, tyre = (parameters[key] for key in ("structure_color", "rim_color", "tyre_color"))
    r.add("frame", "64178.dat", [100, -40, 0], RY, color=structure)

    def wheel(name, parent, position, rotation):
        r.add(name, name + ".ldr", position, rotation, parent=parent, module=True)
        r.add(name + "_pin", "11214.dat", [0, 10, -20], RY, parent=name, color=structure)
        r.add(name + "_rim", "55982.dat", [0, 10, -50], parent=name, color=rim)
        r.add(name + "_tyre", "89201.dat", [0, 10, -50], parent=name, color=tyre)

    for side, z in (("left", 40), ("right", -40)):
        support = "rear_" + side
        r.add(support, "4261.dat", [160, -30, z], RY_BACK, color=structure)
        rolling = support + "_rolling"
        wheel(rolling, None, [160, -30, z], TURN if side == "left" else None)
        r.joint(rolling, rolling + "_pin", "1", support, "2", [0, 360], "rolling")
    for side, z, frame_port in (("left", 40, "24"), ("right", -40, "17")):
        carrier = "front_" + side
        r.add(carrier, carrier + ".ldr", [40, -30, z], module=True)
        r.add(carrier + "_arm", "4261.dat", rotation=RY_BACK, parent=carrier, color=structure)
        rolling = carrier + "_rolling"
        wheel(rolling, carrier, [0, 0, 0], TURN if side == "left" else None)
        r.add(carrier + "_tie_pin", "11214.dat", [-40, -10, 0], RZ, parent=carrier, color=structure)
        r.joint(carrier, carrier + "_arm", "1", "frame", frame_port, [-30, 30], "steering")
        r.joint(rolling, rolling + "_pin", "1", carrier + "_arm", "2", [0, 360], "rolling")
    r.add("tie", "tie.ldr", [-40, -30, -40], parent="front_left", module=True)
    r.add("tie_beam", "32316.dat", parent="tie", color=structure)
    r.joint("tie", "tie_beam", "0", "front_left_tie_pin", "1", [-60, 60], "steering")
    return r.finish(parameters, [dict(
        file="runs/car-modules-20261030/autonomous-linkage-live-v2/assembly/state.json",
        sha256="54338210abfdf1e8317d2fe43668ba3d49dc9eb96907b095895402d3b6367ea5",
        scope="Original native part arrangements and contact ports; no old motion acceptance inherited")])


def compile_cabin(parameters, checkpoint=None):
    Draft202012Validator(CABIN).validate(parameters)
    r = Recipe(checkpoint)
    seat, trim = parameters["seat_color"], parameters["trim_color"]
    for side, z in (("left", -40), ("right", 40)):
        r.add(side + "_seat", "4079.dat", [130, -74, z], RY, color=seat)
    r.add("dashboard", "3037.dat", [100, -90, 0], RY, color=trim)
    r.add("handwheel", "30663.dat", [100, -98, -30], RY, color=trim)
    r.add("mount", "2458.dat", [140, -50, 0], RY_BACK, color=trim)
    r.add("support", "3623.dat", [120, -58, 10], color=trim)
    for name, x in (("rear_platform", 130), ("front_platform", 90)):
        r.add(name, "3795.dat", [x, -66, 0], RY, color=trim)
    return r.finish(parameters, [dict(
        file="runs/car-modules-20261031/cabin-support-repair-v2/assembly/state.json",
        sha256="0ef3ba70a3fc34a8fc421d3b3cee503e9e179de7aa71b1d339592e3e636c91fa",
        scope="Shortened support candidate; original static/motion acceptance unverified")])


def compile_door(parameters, checkpoint=None):
    Draft202012Validator(DOOR).validate(parameters)
    r = Recipe(checkpoint)
    length, color, mount = (parameters[key] for key in ("length_studs", "panel_color", "mount_color"))
    left = parameters["side"] == "left"
    z = -20 if left else 20
    r.add("mount", "3700.dat", rotation=None if left else TURN, color=mount)
    r.add("moving", "door.ldr", module=True)
    r.add("pin", "3749.dat", [0, 10, z / 2], RY if left else RY_BACK, parent="moving", color=mount)
    r.add("hinge_brick", "3700.dat", [0, 0, z], parent="moving", color=mount)
    plate = {4: "3710.dat", 6: "3666.dat", 8: "3460.dat"}[length]
    center = (length - 2) * 10
    for name, y in (("lower", -8), ("upper", -40)):
        r.add(name, plate, [center, y, z], parent="moving", color=color)
    for index in range(length // 2):
        r.add("panel_" + str(index), "3004.dat", [index * 40, -32, z], parent="moving", color=color)
    r.joint("moving", "pin", "1", "mount", "2", [0, 90] if left else [-90, 0], "door")
    return r.finish(parameters, [dict(scope="New compact native plate/brick door design; not a copy of the 220 LDU Countach panel")])


COMPILERS = {"compact_linked_chassis.v1": compile_chassis,
    "compact_two_seat_cabin.v1": compile_cabin, "compact_scissor_door.v1": compile_door}


def compact_vehicle_plan():
    """Reviewable common-scale integration candidate, not a whole-car success fixture."""
    def port(position, direction, kind, part):
        return dict(position_ldu=position, direction=direction, kind=kind, part=part)

    def module(name, expander, parameters, envelope, dependencies=(), interfaces=None, mount=None):
        row = dict(id=name, source=dict(kind="expand", expander=expander, parameters=parameters),
            matrix=np.eye(4).tolist(), dependencies=list(dependencies),
            interfaces=interfaces or {}, envelope_ldu=envelope)
        if mount:
            row["mount"] = mount
        return row

    chassis = module("chassis", "compact_linked_chassis.v1",
        dict(structure_color=71, rim_color=71, tyre_color=0), [[-10, -75, -110], [210, 15, 110]],
        interfaces=dict(cabin=port([170, -40, 0], [1, 0, 0], "axle", "64178.dat")))
    cabin = module("cabin", "compact_two_seat_cabin.v1", dict(seat_color=4, trim_color=0),
        [[60, -120, -65], [190, -25, 65]], dependencies=["chassis"],
        interfaces=dict(chassis=port([170, -40, 0], [1, 0, 0], "axle", "2458.dat"),
            door_left=port([80, -66, -50], [0, 1, 0], "stud", "3795.dat"),
            door_right=port([80, -66, 50], [0, 1, 0], "stud", "3795.dat")),
        mount=dict(source="chassis", target_module="chassis", target="cabin"))
    modules = [chassis, cabin]
    for side in ("left", "right"):
        left = side == "left"
        door = module("door_" + side, "compact_scissor_door.v1",
            dict(panel_color=15, mount_color=0, length_studs=4, side=side),
            [[-20, -44, -30 if left else -10], [60, 24, 10 if left else 30]],
            dependencies=["cabin"],
            interfaces=dict(cabin=port([-10, 24, 0], [0, 1, 0], "hole", "3700.dat")),
            mount=dict(source="cabin", target_module="cabin", target="door_" + side))
        door["matrix"][0][3], door["matrix"][1][3], door["matrix"][2][3] = 90, -90, -50 if left else 50
        modules.append(door)
    return dict(schema="native-object-module-plan.v1",
        frame=dict(unit="LDU", axes="X_length_Y_down_Z_width",
                   envelope_ldu=[[-20, -145, -120], [220, 15, 120]]), modules=modules)
