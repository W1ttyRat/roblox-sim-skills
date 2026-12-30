"""Turns a JSON list of poses into a smooth Roblox animation with Blender: eases the curves, checks them, draws a sheet of pictures
and writes Luau that builds the KeyframeSequence in Studio.
Usage: blender -b --factory-startup --python-exit-code 1 -P animate.py -- <spec.json> <output folder>
The spec is explained in SKILL.md of sim-animate. Angles and offsets are given the Roblox way: X right, Y up, -Z forward."""
import json, math, os, pathlib, sys, tempfile
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

FPS = 30
VIEW = 240  # pixels of one picture on the sheet
# part: parent, joint in the space of the parent's joint, centre of the box from its own joint, size. The usual R15 block body
R15 = {
    "HumanoidRootPart": (None, (0, 0, 0), (0, 0, 0), (2, 2, 1)),
    "LowerTorso": ("HumanoidRootPart", (0, -1, 0), (0, .2, 0), (2, .4, 1)),
    "UpperTorso": ("LowerTorso", (0, .4, 0), (0, .8, 0), (2, 1.6, 1)),
    "Head": ("UpperTorso", (0, 1.6, 0), (0, .6, 0), (1.2, 1.2, 1.2)),
}
for side, x in (("Right", 1), ("Left", -1)):
    R15 |= {
        side + "UpperArm": ("UpperTorso", (x, 1.363, 0), (.5 * x, -.394, 0), (1, 1.169, 1)),
        side + "LowerArm": (side + "UpperArm", (.5 * x, -.728, 0), (0, -.259, 0), (1, 1.052, 1)),
        side + "Hand": (side + "LowerArm", (0, -.76, 0), (0, -.125, 0), (1, .3, 1)),
        side + "UpperLeg": ("LowerTorso", (.5 * x, 0, 0), (0, -.421, 0), (1, 1.217, 1)),
        side + "LowerLeg": (side + "UpperLeg", (0, -.822, 0), (0, -.379, 0), (1, 1.193, 1)),
        side + "Foot": (side + "LowerLeg", (0, -.926, 0), (0, -.102, 0), (1, .3, 1)),
    }
# how to arrive at a key: (interpolation, easing) of Blender
EASE = {
    "smooth": ("BEZIER", "AUTO"), "linear": ("LINEAR", "AUTO"), "hold": ("CONSTANT", "AUTO"),
    "in": ("CUBIC", "EASE_IN"), "out": ("CUBIC", "EASE_OUT"), "snap": ("EXPO", "EASE_OUT"),
    "overshoot": ("BACK", "EASE_OUT"), "windup": ("BACK", "EASE_IN"), "spring": ("ELASTIC", "EASE_OUT"), "bounce": ("BOUNCE", "EASE_OUT"),
}


def blender(v):
    """Roblox axes to Blender axes. Works for places and for the three angles alike."""
    return Vector((v[0], -v[2], v[1]))


def triple(v, what):
    if not (isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(n, (int, float)) and math.isfinite(n) for n in v)):
        sys.exit(f"{what}: three numbers expected, got {v}")
    return v


def known(entry, allowed, what):
    if not isinstance(entry, dict):
        sys.exit(f"{what}: must be an object, got {entry}")
    if entry.keys() - allowed:
        sys.exit(f"{what}: unknown {', '.join(sorted(entry.keys() - allowed))}")


def load(file):
    """Reads the spec. Gives it back with the rig and, per part, a list of (time, angles, offset, ease)."""
    spec = json.loads(pathlib.Path(file).read_text(encoding="utf8"))
    known(spec, {"name", "seconds", "loop", "priority", "rig", "model", "parts", "plant", "markers", "keys"}, "spec")
    rig = dict(R15) if spec.get("rig", "r15") == "r15" else {}
    if "model" in spec:
        if rig or "parts" in spec:
            sys.exit("a model brings its own parts: set rig to own and leave parts out")
        rig = from_model(spec["model"])
    for name, p in spec.get("parts", {}).items():
        known(p, {"parent", "joint", "center", "size"}, name)
        rig[name] = (p.get("parent"), triple(p.get("joint", [0, 0, 0]), name), triple(p.get("center", [0, 0, 0]), name), triple(p["size"], name))
    done = set()
    for name, (parent, *_) in rig.items():
        if parent is not None and parent not in done:
            sys.exit(f"{name}: its parent {parent} must be listed before it")
        done.add(name)
    if [p[0] for p in rig.values()].count(None) != 1:
        sys.exit("exactly one part must have no parent")
    planted = spec.get("plant", [])
    if planted and (spec.get("rig", "r15") != "r15" or not set(planted) <= {"Right", "Left"}):
        sys.exit("plant needs the r15 rig and holds Right, Left or both")
    seconds, tracks, last = spec["seconds"], {}, -1
    for key in spec["keys"]:
        known(key, {"t", "ease", "pose"}, "key")
        t, ease = key["t"], key.get("ease", "smooth")
        if not last < t <= seconds or ease not in EASE:
            sys.exit(f"key at {t}: times must rise from 0 to {seconds}, ease must be one of {' '.join(EASE)}")
        last = t
        for part, pose in key["pose"].items():
            if part not in rig or rig[part][0] is None:
                sys.exit(f"key at {t}: {part} is no moving part of this rig")
            if part in [side + leg for side in planted for leg in ("UpperLeg", "LowerLeg")]:
                sys.exit(f"key at {t}: {part} follows its planted foot, move the foot instead")
            pose = pose if isinstance(pose, dict) else {"turn": pose}
            known(pose, {"turn", "move"}, f"key at {t}: {part}")
            track = tracks.setdefault(part, [])
            if not track and t > 0:
                track.append((0, (0, 0, 0), (0, 0, 0), "smooth"))
            before = track[-1] if track else (0, (0, 0, 0), (0, 0, 0))
            track.append((t, triple(pose.get("turn", before[1]), part), triple(pose.get("move", before[2]), part), ease))
    if not tracks:
        sys.exit("no pose in the spec")
    if spec.get("loop"):
        for track in tracks.values():
            if track[-1][0] < seconds:
                track.append((seconds, *track[0][1:3], "smooth"))
    for name, t in spec.get("markers", {}).items():
        if not 0 <= t <= seconds:
            sys.exit(f"marker {name}: outside of the animation")
    return spec, rig, tracks


def from_model(file):
    """Parts, joints and sizes from the .blend that model.py of sim-model writes. Its meshes stay loaded for the pictures."""
    if not pathlib.Path(file).is_file():
        sys.exit(f"{file} not found: build the model first and start from the project folder")
    with bpy.data.libraries.load(str(pathlib.Path(file).resolve())) as (there, here):
        here.objects = there.objects
    rig = {"Root": (None, (0, 0, 0), (0, 0, 0), (.02, .02, .02))}
    left = [o for o in here.objects if o.type == "MESH"]
    while left:  # parents first
        for o in [o for o in left if o.parent not in left]:
            low, high = (Vector(f(c[i] for c in o.bound_box) for i in range(3)) for f in (min, max))
            roblox = lambda v: (v[0], v[2], -v[1])
            size = high - low
            rig[o.name] = (o.parent.name if o.parent else "Root", roblox(o.location), roblox((low + high) / 2), (size.x, size.z, size.y))
            left.remove(o)
    return rig


def build(rig, model):
    joints, boxes = {}, {}
    for name, (parent, joint, center, size) in rig.items():
        empty = joints[name] = bpy.data.objects.new("joint " + name, None)
        empty.parent, empty.location = joints.get(parent), blender(joint)
        if model and name != "Root":
            skin = boxes[name] = bpy.data.objects[name]
            bpy.context.collection.objects.link(skin)
            bpy.context.collection.objects.link(empty)
            skin.parent, skin.location = empty, (0, 0, 0)
            continue
        bpy.ops.mesh.primitive_cube_add(size=1)
        box = boxes[name] = bpy.context.object
        box.parent, box.location, box.scale = empty, blender(center), (size[0], size[2], size[1])
        box.color = (1, .45, .12, 1) if name.startswith("Right") else (.15, .45, 1, 1) if name.startswith("Left") else (.75, .75, .75, 1)
        bevel = box.modifiers.new("edge", "BEVEL")
        bevel.width = .04
        bpy.context.collection.objects.link(empty)
    if model or "HumanoidRootPart" in boxes:
        boxes["Root" if model else "HumanoidRootPart"].hide_render = True
    return joints, boxes


def animate(joints, rig, tracks, loop):
    for part, track in tracks.items():
        empty, rest = joints[part], blender(rig[part][1])
        for t, turn, move, _ in track:
            empty.rotation_euler = [math.radians(a) for a in blender(turn)]
            empty.location = rest + blender(move)
            empty.keyframe_insert("rotation_euler", frame=t * FPS)
            empty.keyframe_insert("location", frame=t * FPS)
        data = empty.animation_data
        for curve in data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves:
            if loop:
                curve.modifiers.new("CYCLES")  # makes the curve run through the seam without a stop
            for point, (_, _, _, ease) in zip(curve.keyframe_points, track[1:]):  # Blender stores the way to the next key
                point.interpolation, point.easing = EASE[ease]
            for point in curve.keyframe_points:
                point.handle_left_type = point.handle_right_type = "AUTO_CLAMPED"
            curve.update()


def show(frame, joints, rig, spec, tracks):
    """Goes to a frame and bends the legs so that planted feet stay where the spec puts them. Gives back what cannot reach."""
    bpy.context.scene.frame_set(frame)
    short = []
    for side in spec.get("plant", []):
        upper, lower, foot = (side + p for p in ("UpperLeg", "LowerLeg", "Foot"))
        step, turn = Vector(), Matrix.Identity(3)
        if foot in tracks:  # its track is a step in the world here, not a turn in the ankle
            step, turn = joints[foot].matrix_basis.translation - blender(rig[foot][1]), joints[foot].matrix_basis.to_3x3()
        ankle = sum((blender(rig[p][1]) for p in (foot, lower, upper, "LowerTorso")), step)
        body = joints["LowerTorso"].matrix_world
        hip = body @ blender(rig[upper][1])
        one, two, way = blender(rig[lower][1]).length, blender(rig[foot][1]).length, ankle - hip
        if way.length > one + two + .02:
            short.append(f"{side} leg is {way.length - one - two:.2f} studs too short")
        far = min(way.length, one + two - 1e-4)
        side_axis = way.cross(body.to_3x3() @ Vector((0, 1, 0))).normalized()  # knees bend to where the hips look
        bend = math.acos(max(-1, min(1, (one * one + far * far - two * two) / (2 * one * far))))
        thigh = Matrix.Rotation(bend, 3, side_axis) @ way.normalized()
        shin = (way.normalized() * far - thigh * one).normalized()
        before = body.to_3x3().normalized()
        for part, line in ((upper, thigh), (lower, shin), (foot, None)):
            world = turn if line is None else Matrix((side_axis, (-line).cross(side_axis), -line)).transposed()
            joints[part].rotation_euler = (before.transposed() @ world).to_euler()
            joints[part].location = blender(rig[part][1])
            before = world
    bpy.context.view_layer.update()
    return short


def corners(box):
    """The corners of a box. The meshes of a model have more than 8 corners, there every one counts."""
    points = [v.co for v in box.data.vertices] if len(box.data.vertices) > 8 else box.bound_box
    return [box.matrix_world @ Vector(c) for c in points]


def sample(joints, boxes, rig, spec, tracks, frames):
    """Per frame: offset and quaternion of each moving part in Roblox axes, and the outer corners of the body."""
    poses, clouds, short = [], [], {}
    moving = list(dict.fromkeys([*tracks, *(side + p for side in spec.get("plant", []) for p in ("UpperLeg", "LowerLeg", "Foot"))]))
    for frame in range(frames):
        for note in show(frame, joints, rig, spec, tracks):
            short.setdefault(note.split(" leg")[0], f"{note} at {frame / FPS:.2f} s, lower the body or step closer")
        row = {}
        for part in moving:
            m = joints[part].matrix_basis
            v, q = m.translation - blender(rig[part][1]), m.to_quaternion()
            row[part] = (v.x, v.z, -v.y, q.x, q.z, -q.y, q.w)
        prove(row, rig, joints)
        poses.append(row)
        clouds.append([(c, name) for name, box in boxes.items() if not box.hide_render for c in corners(box)])
    return poses, clouds, list(short.values())


def prove(row, rig, joints):
    """Puts the body together again the way Roblox does it, and stops if a joint lands elsewhere than in Blender."""
    world = {}
    for name, (parent, joint, *_) in rig.items():
        x, y, z, *turn, w = row.get(name, (0, 0, 0, 0, 0, 0, 1))
        here = Matrix.Translation(Vector(joint) + Vector((x, y, z))) @ Quaternion((w, *turn)).to_matrix().to_4x4()
        world[name] = world[parent] @ here if parent else here
        for point in (Vector((0, 0, 0)), Vector((1, 2, 3))):
            if (blender(world[name] @ point) - joints[name].matrix_world @ blender(point)).length > .01:
                sys.exit(f"{name}: the pose for Roblox differs from the one in Blender")


def check(spec, poses, clouds, floor):
    """Numbers that find what a small picture hides."""
    notes = []
    deep, frame, part = min((c.z - floor, i, name) for i, cloud in enumerate(clouds) for c, name in cloud)
    if deep < -.1:
        notes.append(f"{part} sinks {-deep:.2f} studs into the floor at {frame / FPS:.2f} s")
    lowest = [min(c.z for c, _ in cloud) - floor for cloud in clouds]
    if spec.get("rig", "r15") == "r15" and min(map(abs, lowest)) > .05:
        notes.append(f"never touches the floor, closest {min(map(abs, lowest)):.2f} studs")
    for part in poses[0]:
        turns = [2 * math.degrees(math.acos(min(1, abs(sum(a * b for a, b in zip(p[part][3:], q[part][3:])))))) for p, q in zip(poses, poses[1:])]
        if max(turns, default=0) > 120:
            notes.append(f"{part} turns {max(turns):.0f} degrees in one frame at {turns.index(max(turns)) / FPS:.2f} s")
        if spec.get("loop") and max(abs(a - b) for a, b in zip(poses[0][part][:3], poses[-1][part][:3])) > .02:
            notes.append(f"{part}: start and end of the loop are at different places")
        if spec.get("loop") and abs(sum(a * b for a, b in zip(poses[0][part][3:], poses[-1][part][3:]))) < .9998:
            notes.append(f"{part}: start and end of the loop are turned differently")
    return notes


def draw(spec, clouds, floor, file, pose):
    """One row from behind the shoulder as in the game, one from the side. Same camera for all pictures."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "TEXTURE" if "model" in spec else "OBJECT"
    scene.display.shading.show_cavity = scene.display.shading.show_shadows = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = scene.render.resolution_y = VIEW
    everything = [c for cloud in clouds for c, _ in cloud]
    low, high = (Vector(f(c[i] for c in everything) for i in range(3)) for f in (min, max))
    middle, size = (low + high) / 2, (high - low).length
    bpy.ops.mesh.primitive_plane_add(size=size * 3, location=(middle.x, middle.y, floor - .01))
    bpy.context.object.color = (.35, .4, .35, 1)
    camera = scene.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    last = len(clouds) - 1
    frames = sorted({round(last * i / 7) for i in range(8)} | {round(k["t"] * FPS) for k in spec["keys"]})
    if len(frames) > 10:
        frames = sorted({round(last * i / 9) for i in range(10)})
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        for look in (Vector((-1, 1.4, -.7)), Vector((-1, 0, -.1))):
            turn = look.to_track_quat("-Z", "Y")
            seen = [turn.inverted() @ c for c in everything]  # as the camera sees it: x right, y up
            (left, right), (down, up) = ((min(c[i] for c in seen), max(c[i] for c in seen)) for i in (0, 1))
            camera.location = turn @ Vector(((left + right) / 2, (down + up) / 2, max(c.z for c in seen) + size))
            camera.rotation_euler = turn.to_euler()
            camera.data.ortho_scale = max(right - left, up - down) * 1.08
            row = []
            for frame in frames:
                pose(frame)
                scene.render.filepath = str(pathlib.Path(folder) / f"{len(rows)}_{frame}.png")
                bpy.ops.render.render(write_still=True)
                row.append(pixels(scene.render.filepath))
            rows.append(np.concatenate(row, 1))
    sheet = np.concatenate(rows[::-1], 0)  # Blender counts lines from below
    image = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
    image.pixels.foreach_set(sheet.astype(np.float32).ravel())
    image.filepath_raw, image.file_format = str(file), "PNG"
    image.save()
    return [f"{f / FPS:.2f}" for f in frames]


def pixels(file):
    image = bpy.data.images.load(file)
    data = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(data)
    data = data.reshape(image.size[1], image.size[0], 4)
    bpy.data.images.remove(image)
    return data


def luau(spec, rig, poses):
    """Every frame is written out, so Studio shows exactly the curves of Blender."""
    chain = [name for name in rig if any(name == p or name in parents(rig, p) for p in poses[0])]
    number = lambda n: f"{n:.4f}".rstrip("0").rstrip(".").replace("-0", "0", 1) if abs(n) < 5e-5 else f"{n:.4f}".rstrip("0").rstrip(".")
    frames = ",\n".join("\t{ " + ", ".join(f"{p} = CFrame.new({', '.join(map(number, v))})" for p, v in row.items()) + " }" for row in poses)
    order = ", ".join("{ " + json.dumps(n) + ", " + json.dumps(rig[n][0] or "") + " }" for n in chain)
    if not all(p.isidentifier() for p in poses[0]):
        sys.exit("names of parts may hold only letters, digits and _")
    marks = ", ".join(f"{{ {round(t * FPS) + 1}, {json.dumps(n)} }}" for n, t in spec.get("markers", {}).items())
    return f"""-- Made by animate.py of sim-animate from Blender curves. Do not edit, change the spec instead. Run in Edit mode.
local ServerStorage = game:GetService("ServerStorage")
local PARTS = {{ {order} }} -- part and its parent, parents first
local MARKERS = {{ {marks} }} :: {{ {{ any }} }}
local FRAMES: {{ {{ [string]: CFrame }} }} = {{
{frames},
}}
local folder = ServerStorage:FindFirstChild("Animations") or Instance.new("Folder")
folder.Name = "Animations"
folder.Parent = ServerStorage
local old = folder:FindFirstChild({json.dumps(spec["name"])})
if old then
	old:Destroy()
end
local sequence = Instance.new("KeyframeSequence")
sequence.Name = {json.dumps(spec["name"])}
sequence.Loop = {str(bool(spec.get("loop"))).lower()}
sequence.Priority = Enum.AnimationPriority.{spec.get("priority", "Action")}
for i, frame in FRAMES do
	local key = Instance.new("Keyframe")
	key.Time = (i - 1) / {FPS}
	local made: {{ [string]: Pose }} = {{}}
	for _, part in PARTS do
		local pose = Instance.new("Pose")
		pose.Name = part[1]
		pose.EasingStyle = Enum.PoseEasingStyle.Linear
		pose.CFrame = frame[part[1]] or CFrame.identity
		pose.Weight = if frame[part[1]] then 1 else 0 -- parts without a pose stay free for other animations
		made[part[1]] = pose
		if made[part[2]] then
			made[part[2]]:AddSubPose(pose)
		else
			key:AddPose(pose)
		end
	end
	for _, mark in MARKERS do
		if mark[1] == i then
			local marker = Instance.new("KeyframeMarker")
			marker.Name = mark[2]
			key:AddMarker(marker)
		end
	end
	sequence:AddKeyframe(key)
end
sequence.Parent = folder
return `{{sequence:GetFullName()}}: {{#sequence:GetKeyframes()}} frames`
"""


def parents(rig, name):
    while rig[name][0]:
        name = rig[name][0]
        yield name


def main(file, folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec, rig, tracks = load(file)
    folder = pathlib.Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.fps = FPS
    joints, boxes = build(rig, "model" in spec)
    bpy.context.view_layer.update()
    floor = min(c.z for box in boxes.values() for c in corners(box))
    animate(joints, rig, tracks, spec.get("loop"))
    poses, clouds, short = sample(joints, boxes, rig, spec, tracks, round(spec["seconds"] * FPS) + 1)
    (folder / f"{spec['name']}.luau").write_text(luau(spec, rig, poses), encoding="utf8", newline="\n")
    times = draw(spec, clouds, floor, folder / f"{spec['name']}.png", lambda frame: show(frame, joints, rig, spec, tracks))
    print(f"ANIMATION {spec['name']}: {len(poses)} frames, pictures at {' '.join(times)}")
    for note in short + check(spec, poses, clouds, floor):
        print("LOOK AT", note)


if __name__ == "__main__":
    try:
        main(*sys.argv[sys.argv.index("--") + 1:])
    except SystemExit as stop:  # Blender would report success
        print("FAILED", stop, flush=True)
        os._exit(1)
