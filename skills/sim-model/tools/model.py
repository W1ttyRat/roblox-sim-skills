"""Builds a pet or a prop from a JSON list of simple shapes with Blender: colours it from the shared palette, checks it, draws a sheet of
pictures and writes the files for Studio.
Usage: blender -b --factory-startup --python-exit-code 1 -P model.py -- <spec.json> <palette.json> <output folder>
The spec is explained in SKILL.md of sim-model. Places, sizes and angles are given the Roblox way: X right, Y up, -Z forward, ground at 0."""
import json, math, os, pathlib, re, sys, tempfile
import bmesh, bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

VIEW = 320  # pixels of one picture on the sheet
CELLS = 8  # the palette picture has 8 x 8 colours
CELL = 64  # pixels of one colour
MESH_LIMIT = 20000  # triangles Roblox allows per mesh
SHAPES = {  # what each shape needs, and what it may have
    "ball": ({"size"}, set()),
    "box": ({"size"}, {"edge"}),
    "turned": ({"profile"}, {"sides"}),
    "plate": ({"outline", "thick"}, {"edge"}),
    "tube": ({"points"}, {"sides"}),
}
TO_BLENDER = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4()
MIRROR = Matrix.Diagonal((-1, 1, 1, 1))


def numbers(v, count, what, low=None):
    if not (isinstance(v, list) and len(v) == count and all(type(n) in (int, float) and math.isfinite(n) and (low is None or n > low) for n in v)):
        sys.exit(f"{what}: {count} numbers{'' if low is None else f' above {low}'} expected, got {v}")
    return v


def known(entry, needed, allowed, what):
    if not isinstance(entry, dict):
        sys.exit(f"{what}: must be an object, got {entry}")
    if needed - entry.keys():
        sys.exit(f"{what}: missing {', '.join(sorted(needed - entry.keys()))}")
    if entry.keys() - needed - allowed:
        sys.exit(f"{what}: unknown {', '.join(sorted(entry.keys() - needed - allowed))}")


def load(file, palette_file):
    """Reads and proves both files. Mirrored parts are written out, so that everything after this sees plain parts."""
    colors = json.loads(pathlib.Path(palette_file).read_text(encoding="utf8"))
    if not isinstance(colors, dict) or not 0 < len(colors) <= CELLS * CELLS or not all(isinstance(c, str) and re.fullmatch("#[0-9a-fA-F]{6}", c) for c in colors.values()):
        sys.exit(f"palette: 1 to {CELLS * CELLS} names with colours like #F08A3C expected")
    spec = json.loads(pathlib.Path(file).read_text(encoding="utf8"))
    known(spec, {"name", "size", "triangles", "parts"}, {"reference", "view"}, "spec")
    numbers(spec["size"], 3, "size", 0)
    numbers([spec["triangles"]], 1, "triangles", 0)
    numbers(spec.get("view", [90, 0]), 2, "view")
    if not isinstance(spec["parts"], dict) or not spec["parts"]:
        sys.exit("parts: at least one part expected")
    if "Root" in spec["parts"]:
        sys.exit("Root: is added by the tool, choose another name")
    parts = {}
    for name, p in spec["parts"].items():
        if isinstance(p, dict) and "mirror" in p:
            known(p, {"mirror"}, {"parent"}, name)
            if p["mirror"] not in parts:
                sys.exit(f"{name}: {p['mirror']} must be listed before it")
            twin = parts[p["mirror"]]
            p = {**twin, "parent": p.get("parent", twin.get("parent")), "flip": not twin.get("flip"), "joint": [-twin["joint"][0], *twin["joint"][1:]]}
        else:
            known(p, {"shapes"}, {"parent", "joint", "melt"}, name)
            p = {**p, "joint": numbers(p.get("joint", [0, 0, 0]), 3, f"{name} joint")}
            if not isinstance(p["shapes"], list) or not p["shapes"]:
                sys.exit(f"{name}: at least one shape expected")
            for i, s in enumerate(p["shapes"]):
                where = f"{name}, shape {i + 1}"
                kind = s.get("shape") if isinstance(s, dict) else None
                if kind not in SHAPES:
                    sys.exit(f"{where}: shape must be one of {' '.join(SHAPES)}, got {kind}")
                known(s, {"shape", "color"} | SHAPES[kind][0], {"at", "turn", "both"} | SHAPES[kind][1], where)
                if s["color"] not in colors:
                    sys.exit(f"{where}: {s['color']} is not in the palette")
            if "melt" in p:
                known(p["melt"], {"color", "triangles"}, set(), f"{name} melt")
                numbers([p["melt"]["triangles"]], 1, f"{name} melt", 0)
                if p["melt"]["color"] not in {s["color"] for s in p["shapes"]}:
                    sys.exit(f"{name} melt: no shape has the colour {p['melt']['color']}")
        if p.get("parent") is not None and p["parent"] not in parts:
            sys.exit(f"{name}: its parent {p['parent']} must be listed before it")
        parts[name] = p
    if not all(isinstance(n, str) and re.fullmatch("[A-Za-z_][A-Za-z0-9_]*", n) for n in (spec["name"], *parts)):
        sys.exit("names may hold only letters, digits and _")
    return spec, colors, parts


def rings(bm, loops):
    """Joins rings of points to a closed skin. A ring of one point is a tip."""
    loops = [[bm.verts.new(p) for p in ring] for ring in loops]
    for a, b in zip(loops, loops[1:]):
        for i in range(max(len(a), len(b))):
            corner = [a[i % len(a)], a[(i + 1) % len(a)], b[(i + 1) % len(b)], b[i % len(b)]]
            bm.faces.new(list(dict.fromkeys(corner)))
    for ring in (loops[0], loops[-1]):
        if len(ring) > 2:
            bm.faces.new(ring)


def tube(points, sides):
    """Rings along a soft curve through the points, with round ends."""
    path = []
    ends = [points[0], *points, points[-1]]
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        path += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in ((0,) if len(points) == 2 else (0, 0.5))]
    path.append(points[-1])
    out, side = [], None
    for i, p in enumerate(path):
        way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).to_3d().normalized()
        side = way.orthogonal().normalized() if side is None else (side - way * side.dot(way)).normalized()  # carried along, so it does not twist
        up, r = way.cross(side), max(p.w, 0.005)
        ring = lambda move, size: [p.to_3d() + way * move + (side * math.cos(a) + up * math.sin(a)) * size for a in (math.tau * k / sides for k in range(sides))]
        if i == 0:
            out += [[p.to_3d() - way * r], ring(-r * 0.7, r * 0.7)]
        out.append(ring(0, r))
        if i == len(path) - 1:
            out += [ring(r * 0.7, r * 0.7), [p.to_3d() + way * r]]
    return out


def form(s, where, big):
    """One shape as bmesh, in Roblox axes at its place in the model."""
    bm, kind = bmesh.new(), s["shape"]
    sides = s.get("sides", 10 if kind == "tube" else 16)
    if type(sides) is not int or not 3 <= sides <= 48:
        sys.exit(f"{where}: sides must be 3 to 48")
    if kind in ("ball", "box"):
        size = numbers(s["size"], 3, f"{where} size", 0)
    if kind == "ball":
        part = max(size) / big  # small balls need fewer triangles
        around = 20 if part > 0.4 else 14 if part > 0.2 else 10 if part > 0.1 else 8
        bmesh.ops.create_uvsphere(bm, u_segments=around, v_segments=around // 2, radius=0.5, matrix=Matrix.Diagonal((*size, 1)) @ TO_BLENDER.inverted())
    elif kind == "box":
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    elif kind == "turned":
        if not isinstance(s["profile"], list) or len(s["profile"]) < 2:
            sys.exit(f"{where}: profile needs two or more [radius, height]")
        profile = [numbers(p, 2, f"{where} profile") for p in s["profile"]]
        if any(r < 0 for r, _ in profile):
            sys.exit(f"{where}: a radius is below 0")
        if any(r == 0 for r, _ in profile[1:-1]):
            sys.exit(f"{where}: only the first and last radius may be 0")
        rings(bm, [[(0, y, 0)] if r == 0 else [(r * math.cos(a), y, r * math.sin(a)) for a in (math.tau * k / sides for k in range(sides))] for r, y in profile])
    elif kind == "plate":
        if not isinstance(s["outline"], list) or len(s["outline"]) < 3:
            sys.exit(f"{where}: outline needs three or more [x, y]")
        half = numbers([s["thick"]], 1, f"{where} thick", 0)[0] / 2
        outline = [numbers(p, 2, f"{where} outline") for p in s["outline"]]
        rings(bm, [[(x, y, z) for x, y in outline] for z in (-half, half)])
    else:
        if not isinstance(s["points"], list) or len(s["points"]) < 2:
            sys.exit(f"{where}: a tube needs two or more [x, y, z, radius]")
        points = [Vector(numbers(p, 4, f"{where} points")) for p in s["points"]]
        if any(p.w < 0 for p in points) or any((a - b).to_3d().length < 1e-4 for a, b in zip(points, points[1:])):
            sys.exit(f"{where}: a radius is below 0 or two points are the same")
        rings(bm, tube(points, sides))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if kind in ("box", "plate"):
        edge = s.get("edge", 0.08 * min(size) if kind == "box" else 0.16 * half)
        if type(edge) not in (int, float) or not 0 <= edge < (min(size) if kind == "box" else 2 * half) / 2:
            sys.exit(f"{where}: edge must be 0 or more and less than half of the thinnest side")
        if edge:
            sharp = [e for e in bm.edges if e.calc_face_angle(0) > 0.6]
            bmesh.ops.bevel(bm, geom=sharp, offset=edge, segments=2 if edge > 0.02 * big else 1, profile=0.5, affect="EDGES")
    turn = numbers(s.get("turn", [0, 0, 0]), 3, f"{where} turn")
    # the same order of angles as CFrame.Angles in Roblox: X, then Y, then Z
    turned = Matrix.Rotation(math.radians(turn[0]), 4, "X") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[2]), 4, "Z")
    bm.transform(Matrix.Translation(numbers(s.get("at", [0, 0, 0]), 3, f"{where} at")) @ turned)
    if bm.calc_volume() < 1e-6 or any(len(e.link_faces) != 2 for e in bm.edges):
        sys.exit(f"{where}: no closed body with volume")
    return bm


def flipped(bm):
    twin = bm.copy()
    twin.transform(MIRROR)
    bmesh.ops.reverse_faces(twin, faces=twin.faces)
    return twin


def melted(pieces, triangles):
    """Grows shapes together to one soft skin, as if made of clay."""
    mesh = bpy.data.meshes.new("melt")
    whole = bmesh.new()
    for bm in pieces:
        bm.to_mesh(mesh)
        whole.from_mesh(mesh)
    whole.to_mesh(mesh)
    thing = bpy.data.objects.new("melt", mesh)
    bpy.context.collection.objects.link(thing)
    remesh = thing.modifiers.new("skin", "REMESH")
    remesh.mode, remesh.voxel_size = "VOXEL", max(thing.dimensions) / 48
    smooth = thing.modifiers.new("soft", "SMOOTH")
    smooth.factor, smooth.iterations = 0.5, 6
    full = thing.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    full.calc_loop_triangles()
    reduce = thing.modifiers.new("fewer", "DECIMATE")
    reduce.ratio = min(1, triangles / len(full.loop_triangles))
    done = bmesh.new()
    done.from_mesh(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
    bpy.data.objects.remove(thing)
    return done


def build(spec, colors, parts):
    """Makes one object per part, its origin in the joint. Gives back the objects and every single shape for the checks."""
    big, order, shapes, pieces = max(spec["size"]), list(colors), [], {}
    for name, p in parts.items():
        made = []
        for i, s in enumerate(p["shapes"]):
            where = f"{name}, shape {i + 1}"
            bm = form(s, where, big)
            made.append((where, s["color"], bm, s["shape"]))
            if s.get("both"):
                made.append((where + " (other side)", s["color"], flipped(bm), s["shape"]))
        if p.get("flip"):
            made = [(where, color, flipped(bm), kind) for where, color, bm, kind in made]
        shapes += made
        soft = p.get("melt", {}).get("color")
        pieces[name] = [(color, bm, kind) for _, color, bm, kind in made if color != soft]
        if soft:
            pieces[name].append((soft, melted([bm for _, color, bm, _ in made if color == soft], p["melt"]["triangles"]), "melt"))
    heights = [v.co.y for bits in pieces.values() for _, bm, _ in bits for v in bm.verts]
    low, high = min(heights), max(heights)
    material = bpy.data.materials.new("Palette")
    objects = {}
    for name, bits in pieces.items():
        whole, mesh = bmesh.new(), bpy.data.meshes.new(name)
        flat = []
        for color, bm, kind in bits:
            uv = bm.loops.layers.uv.new("UVMap")
            bm.normal_update()
            cell = order.index(color)
            for face in bm.faces:
                for loop in face.loops:  # light above, dark below and on undersides: a soft shadow without a texture of its own
                    light = 0.6 * (loop.vert.co.y - low) / max(high - low, 1e-6) + 0.4 * (loop.vert.normal.y + 1) / 2
                    loop[uv].uv = ((cell % CELLS + 0.5) / CELLS, 1 - (cell // CELLS + 0.9 - 0.8 * light) / CELLS)
            bm.to_mesh(mesh)
            flat += range(len(whole.verts), len(whole.verts) + len(bm.verts)) if kind in ("box", "plate") else []
            whole.from_mesh(mesh)
        joint = Vector(parts[name]["joint"])
        whole.transform(TO_BLENDER @ Matrix.Translation(-joint))
        bmesh.ops.triangulate(whole, faces=[f for f in whole.faces if len(f.verts) > 4])
        whole.to_mesh(mesh)
        mesh.materials.append(material)
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(50))
        thing = objects[name] = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(thing)
        if flat:
            thing.vertex_groups.new(name="flat").add(flat, 1, "REPLACE")
            normals = thing.modifiers.new("flat faces stay flat", "WEIGHTED_NORMAL")
            normals.keep_sharp, normals.vertex_group = True, "flat"
        parent = parts[name].get("parent")
        thing.parent = objects.get(parent)
        thing.location = TO_BLENDER @ (joint - Vector(parts[parent]["joint"] if parent else (0, 0, 0)))
    bpy.context.view_layer.update()
    return objects, shapes, material


def paint(colors, file, material):
    """The palette picture: one square per name, light at the top and darker, a little bluer at the bottom. New names go last."""
    size = CELLS * CELL
    picture = np.ones((size, size, 4), np.float32)
    for i, code in enumerate(colors.values()):
        base = np.array([int(code[k:k + 2], 16) / 255 for k in (1, 3, 5)])
        top, bottom = np.minimum(base * 1.06 + 0.02, 1), base * (0.6, 0.58, 0.7)
        y, x = size - (i // CELLS + 1) * CELL, i % CELLS * CELL  # Blender counts lines from below
        picture[y:y + CELL, x:x + CELL, :3] = (bottom + (top - bottom) * np.linspace(0, 1, CELL)[:, None])[:, None]
    image = save(picture, file)
    nodes = material.node_tree
    node = nodes.nodes.new("ShaderNodeTexImage")
    node.image = image
    nodes.links.new(node.outputs["Color"], next(n for n in nodes.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    nodes.nodes.active = node


def save(picture, file):
    image = bpy.data.images.new(pathlib.Path(file).stem, picture.shape[1], picture.shape[0])
    image.pixels.foreach_set(picture.astype(np.float32).ravel())
    image.filepath_raw, image.file_format = str(file), "PNG"
    image.save()
    return image


def pixels(file):
    image = bpy.data.images.load(str(file))
    data = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(data)
    data = data.reshape(image.size[1], image.size[0], 4)
    bpy.data.images.remove(image)
    return data


def count(thing):
    thing.data.calc_loop_triangles()
    return len(thing.data.loop_triangles)


def bounds(objects):
    """Lowest and highest corner in Roblox axes."""
    back = TO_BLENDER.inverted()
    points = [back @ (o.matrix_world @ v.co) for o in objects for v in o.data.vertices]
    return tuple(Vector(f(p[i] for p in points) for i in range(3)) for f in (min, max))


def check(spec, objects, shapes):
    """Gives back what must be fixed before the export, and what somebody has to look at."""
    wrong, notes = [], []
    total = 0
    for name, thing in objects.items():
        triangles = count(thing)
        total += triangles
        if triangles > MESH_LIMIT:
            wrong.append(f"{name} has {triangles} triangles, Roblox allows {MESH_LIMIT} per mesh")
        bm = bmesh.new()
        bm.from_mesh(thing.data)
        if any(len(e.link_faces) != 2 for e in bm.edges):
            wrong.append(f"{name} has open edges")
    if total > spec["triangles"]:
        wrong.append(f"{total} triangles, allowed are {spec['triangles']}")
    low, high = bounds(objects.values())
    for axis, is_, want in zip("XYZ", high - low, spec["size"]):
        if abs(is_ - want) > 0.1 * want:
            wrong.append(f"size {axis} is {is_:.2f} studs, wanted {want}")
    if abs(low.y) > 0.05:
        notes.append(f"lowest point is at {low.y:.2f}, the ground is at 0")
    if max(abs(low.x + high.x), abs(low.z + high.z)) > 0.4 * max(spec["size"]):
        notes.append("the model stands far from the middle, 0 should be between its feet")

    trees = [BVHTree.FromBMesh(bm) for _, _, bm, _ in shapes]
    points = [[v.co for v in bm.verts] + [f.calc_center_median() for f in bm.faces] for _, _, bm, _ in shapes]

    def deep(tree, point):  # how far a point lies inside, below 0 is outside
        place, normal, _, far = tree.find_nearest(point)
        return far if (point - place).dot(normal) < 0 else -far

    group = list(range(len(shapes)))
    for a in range(len(shapes)):
        for b in range(len(shapes)):
            if a == b:
                continue
            inside = [deep(trees[b], p) for p in points[a]]
            if min(inside) > 0:
                notes.append(f"{shapes[a][0]} is hidden inside {shapes[b][0]}")
            if group[a] != group[b] and (max(inside) > -0.02 or trees[a].overlap(trees[b])):
                group = [group[a] if g == group[b] else g for g in group]
            if shapes[a][1] != shapes[b][1]:
                for face in shapes[a][2].faces:
                    middle = face.calc_center_median()
                    place, normal, _, far = trees[b].find_nearest(middle)
                    if far < 0.008 and normal.dot(face.normal) > 0.999:
                        notes.append(f"{shapes[a][0]} flickers with {shapes[b][0]} at {[round(n, 2) for n in middle]}: move one by 0.02")
                        break
    main = max(set(group), key=group.count)
    notes += [f"{shapes[i][0]} touches nothing" for i, g in enumerate(group) if g != main]
    return total, high - low, wrong, notes


def outline(alpha):
    """Cuts a black and white shape to its edges and brings it to 200 lines, so that place and scale do not count."""
    rows, columns = np.flatnonzero(alpha.any(1)), np.flatnonzero(alpha.any(0))
    if not len(rows):
        sys.exit("reference: no subject found, it needs a plain or transparent background")
    cut = alpha[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
    wide = max(1, round(200 * cut.shape[1] / cut.shape[0]))
    small = cut[np.ix_(np.arange(200) * cut.shape[0] // 200, np.arange(wide) * cut.shape[1] // wide)]
    out = np.zeros((200, 800), bool)
    wide = min(wide, 800)
    out[:, 400 - wide // 2:400 - wide // 2 + wide] = small[:, :wide]
    return out


def compare(reference, mine):
    """The outline of the reference against the model from the same side: grey both, blue only the reference, orange only the model."""
    corner = reference[-1, 0]
    subject = reference[:, :, 3] > 0.5 if reference[:, :, 3].min() < 0.5 else np.abs(reference - corner)[:, :, :3].max(2) > 0.12
    a, b = outline(subject), outline(mine)
    picture = np.ones((200, 800, 4), np.float32)
    picture[a & b], picture[a & ~b], picture[b & ~a] = (.6, .6, .6, 1), (.2, .45, 1, 1), (1, .5, .1, 1)
    return (a & b).sum() / (a | b).sum(), fit(picture[:, 200:600])


def fit(picture):
    """Any picture into one tile, white around it."""
    high, wide = picture.shape[:2]
    scale = VIEW / max(high, wide)
    h, w = max(1, int(high * scale)), max(1, int(wide * scale))
    small = picture[np.ix_(np.arange(h) * high // h, np.arange(w) * wide // w)]
    tile = np.ones((VIEW, VIEW, 4), np.float32)
    tile[(VIEW - h) // 2:(VIEW - h) // 2 + h, (VIEW - w) // 2:(VIEW - w) // 2 + w] = small * small[:, :, 3:] + 1 - small[:, :, 3:]
    return tile


def draw(spec, objects, file):
    """Top row: front corner, side, back corner, above. Below: front, black shape, beside a player, small as from far away."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_cavity, scene.display.shading.show_specular_highlight = True, False
    scene.display.render_aa = "16"
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = scene.render.resolution_y = VIEW
    camera = scene.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    low, high = bounds(objects.values())
    middle, size = TO_BLENDER @ ((low + high) / 2), (high - low).length
    avatar = []
    for place, box in (((0, 2.9, 0), (2, 2, 1)), ((0, 1, 0), (1.9, 2, 1)), ((0, 4.5, 0), (1.2, 1.2, 1.2)), ((1.5, 2.9, 0), (.9, 2, 1)), ((-1.5, 2.9, 0), (.9, 2, 1))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=TO_BLENDER @ Vector((place[0] + low.x - 3, *place[1:])))
        bpy.context.object.scale = (box[0], box[2], box[1])
        bpy.context.object.hide_render = True
        avatar.append(bpy.context.object)

    def shot(turn, tilt, zoom=1.02):
        """turn 0 looks at the front, 90 at the right side of the model."""
        a, e = math.radians(turn), math.radians(tilt)
        way = TO_BLENDER.to_3x3() @ Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
        camera.location, camera.rotation_euler = middle + way * size * 4, (-way).to_track_quat("-Z", "Y").to_euler()
        camera.data.clip_end = size * 20
        camera.data.ortho_scale = size * zoom
        with tempfile.TemporaryDirectory() as folder:
            scene.render.filepath = str(pathlib.Path(folder) / "shot.png")
            bpy.ops.render.render(write_still=True)
            return pixels(scene.render.filepath)

    def ground(picture):
        cover = picture[:, :, 3:]
        return np.concatenate([np.minimum(picture[:, :, :3] * 1.45, 1) * cover +  # the light of Workbench is dimmer than a day in Roblox
                               np.array((.80, .87, .92)) * (1 - cover), np.ones_like(cover)], 2)

    top = [ground(shot(35, 15)), ground(shot(90, 0)), ground(shot(215, 25)), ground(shot(35, 60))]
    black = shot(90, 0)
    black[:, :, :3] = 0
    below = [ground(shot(0, 0)), ground(black)]
    for box in avatar:
        box.hide_render = False
    middle, near = TO_BLENDER @ Vector(((low.x - 5 + high.x) / 2, max(5.1, high.y) / 2, 0)), middle
    below.append(ground(shot(0, 5, max(high.x - low.x + 6, high.y, 5.5) * 1.05 / size)))
    for box in avatar:
        box.hide_render = True
    middle = near
    below.append(ground(shot(35, 25, 7)))
    alike = None
    if "reference" in spec:
        reference = pixels(pathlib.Path(spec["reference"]).resolve())
        alike, picture = compare(reference, shot(*spec.get("view", [90, 0]))[:, :, 3] > 0.5)
        top.append(fit(reference))
        below.append(picture)
    save(np.concatenate([np.concatenate(below, 1), np.concatenate(top, 1)], 0), file)
    return alike


def luau(spec, parts, objects, palette_id):
    """Puts the imported meshes together in Studio. It takes places from the import itself, so a turned or scaled import does no harm."""
    back = TO_BLENDER.inverted()
    rows = []
    for name, thing in objects.items():
        low, high = bounds([thing])
        vector = lambda v: ", ".join(f"{n:.4f}" for n in v)
        rows.append(f"\t{{ name = {json.dumps(name)}, parent = {json.dumps(parts[name].get('parent') or 'Root')}, "
                    f"joint = Vector3.new({vector(back @ thing.matrix_world.translation)}), middle = Vector3.new({vector((low + high) / 2)}), size = Vector3.new({vector(high - low)}) }},")
    return RIG.replace("@NAME@", spec["name"]).replace("@TEXTURE@", palette_id).replace("@PARTS@", "\n".join(rows))


RIG = """-- Made by model.py of sim-model. Do not edit, change the spec instead. Import the .fbx first, then run this in Edit mode.
-- Joins the imported meshes with Motor6D joints, sets the palette, and puts the finished model into ServerStorage.Models.
local ServerStorage = game:GetService("ServerStorage")
local NAME = "@NAME@"
local TEXTURE = "@TEXTURE@"
local PARTS = {
@PARTS@
}
local source: Instance? = workspace:FindFirstChild(NAME)
assert(source, NAME .. " is not in Workspace: import the .fbx first")
local meshes: { [string]: MeshPart } = {}
for _, thing in { source, table.unpack(source:GetDescendants()) } do
	if thing:IsA("MeshPart") then
		meshes[if #PARTS == 1 then PARTS[1].name else thing.Name] = thing
	end
end
for _, part in PARTS do
	assert(meshes[part.name], "the import has no mesh " .. part.name)
end
local first = PARTS[1]
-- the import may be scaled or turned to another side: find out how from the places of the parts
local scale = meshes[first.name].Size.Y / first.size.Y
local frame: CFrame? = nil
for _, angle in { 0, 180, 90, 270 } do
	local turn = CFrame.Angles(0, math.rad(angle), 0)
	local try = CFrame.new(meshes[first.name].Position) * turn * CFrame.new(-first.middle * scale)
	local fits = true
	for _, part in PARTS do
		local mesh = meshes[part.name]
		local size = if angle % 180 == 0 then part.size else Vector3.new(part.size.Z, part.size.Y, part.size.X)
		if (try * (part.middle * scale) - mesh.Position).Magnitude > 0.05 * scale or (mesh.Size - size * scale).Magnitude > 0.05 * scale then
			fits = false
		end
	end
	if fits and not frame then
		frame = try
	end
end
assert(frame, "the import does not match the spec: import again with Merge Meshes off, World Forward Front, World Up Top")
local model = Instance.new("Model")
model.Name = NAME
local root = Instance.new("Part")
root.Name = "Root"
root.Size = Vector3.new(1, 0.2, 1)
root.Transparency = 1
root.Anchored = true
root.CanCollide = false
root.CanTouch = false
root.CanQuery = false
root.CFrame = CFrame.new()
root.Parent = model
model.PrimaryPart = root
local made: { [string]: BasePart } = { Root = root }
for _, part in PARTS do
	local mesh = meshes[part.name]:Clone()
	mesh:ClearAllChildren()
	local place = frame:ToObjectSpace(mesh.CFrame)
	mesh.Name = part.name
	mesh.Size /= scale
	mesh.CFrame = place.Rotation + place.Position / scale
	mesh.TextureID = TEXTURE
	mesh.Color = Color3.new(1, 1, 1)
	mesh.Material = Enum.Material.SmoothPlastic
	mesh.CollisionFidelity = Enum.CollisionFidelity.Box
	mesh.Anchored = #PARTS == 1
	mesh.CanCollide = #PARTS == 1
	mesh.Massless = true
	mesh.Parent = model
	made[part.name] = mesh
	if #PARTS > 1 then
		local motor = Instance.new("Motor6D")
		motor.Name = part.name
		motor.Part0 = made[part.parent]
		motor.Part1 = mesh
		-- both sides meet in the joint, unturned in the model, so poses mean the same as in Blender
		motor.C0 = made[part.parent].CFrame:ToObjectSpace(CFrame.new(part.joint))
		motor.C1 = mesh.CFrame:ToObjectSpace(CFrame.new(part.joint))
		motor.Parent = mesh
	end
end
if #PARTS > 1 then
	local controller = Instance.new("AnimationController")
	Instance.new("Animator").Parent = controller
	controller.Parent = model
end
local folder = ServerStorage:FindFirstChild("Models") or Instance.new("Folder")
folder.Name = "Models"
folder.Parent = ServerStorage
local old = folder:FindFirstChild(NAME)
if old then
	old:Destroy()
end
model.Parent = folder
source:Destroy()
return `{model:GetFullName()}: {#PARTS} parts, import scale {scale}{if TEXTURE == "" then ", NO TEXTURE YET" else ""}`
"""


def export(objects, file):
    bpy.ops.object.select_all(action="DESELECT")
    kept = {o: o.matrix_world.copy() for o in objects.values()}
    parents = {o: o.parent for o in objects.values()}
    for o, place in kept.items():  # the file holds plain meshes side by side, the joints are made in Studio
        o.parent, o.matrix_world = None, place
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(file), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, bake_anim=False, add_leaf_bones=False, use_mesh_modifiers=True)
    for o, parent in parents.items():
        o.parent, o.matrix_world = parent, kept[o]
    # read it back: a file that Blender itself cannot read the same way is no use
    before = {o.name: bounds([o]) for o in kept}
    known_ = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(file))
    bpy.context.view_layer.update()
    fresh = [o for o in bpy.data.objects if o not in known_]
    after = {o.name.split(".")[0]: bounds([o]) for o in fresh}
    if before.keys() != after.keys() or any((a - b).length > 0.01 for n in before for a, b in zip(before[n], after[n])):
        sys.exit("the exported file does not hold the same model")
    for o in fresh:
        bpy.data.objects.remove(o)


def main(file, palette, folder):
    spec, colors, parts = load(file, palette)
    folder, palette = pathlib.Path(folder).resolve(), pathlib.Path(palette).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    name = spec["name"]
    for old in (".fbx", ".luau", ".blend"):  # nothing old is left to import if a check fails
        (folder / (name + old)).unlink(missing_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objects, shapes, material = build(spec, colors, parts)
    paint(colors, palette.with_suffix(".png"), material)
    alike = draw(spec, objects, folder / f"{name}.png")
    total, size, wrong, notes = check(spec, objects, shapes)
    print(f"MODEL {name}: {total} triangles, {size.x:.2f} x {size.y:.2f} x {size.z:.2f} studs, " + ", ".join(f"{n} {count(o)}" for n, o in objects.items()))
    if alike is not None:
        print(f"REFERENCE outline {alike:.0%} the same")
    for note in notes:
        print("LOOK AT", note)
    if wrong:
        sys.exit("; ".join(wrong))
    book = pathlib.Path("assets.json")
    palette_id = json.loads(book.read_text(encoding="utf8")).get(f"models/{palette.stem}", "") if book.exists() else ""
    if not palette_id:
        print(f"LOOK AT no id for models/{palette.stem} in assets.json yet, the model stays white in Studio")
    export(objects, folder / f"{name}.fbx")
    (folder / f"{name}.luau").write_text(luau(spec, parts, objects, palette_id), encoding="utf8", newline="\n")
    for extra in [o for o in bpy.data.objects if o not in objects.values()]:
        bpy.data.objects.remove(extra)
    bpy.data.images[palette.stem].pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"{name}.blend"), compress=True)


if __name__ == "__main__":
    try:
        main(*sys.argv[sys.argv.index("--") + 1:])
    except SystemExit as stop:  # Blender would report success
        print("FAILED", stop, flush=True)
        os._exit(1)
