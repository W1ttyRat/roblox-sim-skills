"""Draws particle flipbooks with Blender: 4x4 grey pictures with transparent ground, coloured later by the emitter.
Usage: blender -b --factory-startup --python-exit-code 1 -P flipbook.py -- <puff|ring|shards|slash|star> <file.png> [seed] [size of the sheet, 1024 or 512]
Play once over a particle's life: FlipbookLayout Grid4x4, FlipbookMode OneShot."""
import math, os, pathlib, random, sys, tempfile
import bpy
import numpy as np
from mathutils import Euler, Vector

SIDE = 4  # pictures per row
HALF = 1.15  # half the width the camera sees; shapes stay inside 1, the rest keeps neighbours from bleeding in


def material(name, tones):
    """Flat grey without light, or hard steps from shadow to light when there is more than one tone."""
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    tree = made.node_tree
    tree.nodes.clear()
    glow, out = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(glow.outputs[0], out.inputs["Surface"])
    grey = lambda t: (t ** 2.2,) * 3 + (1,)
    glow.inputs["Color"].default_value = grey(tones[0])
    if len(tones) > 1:
        normal, dot, ramp = (tree.nodes.new(n) for n in ("ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeValToRGB"))
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = Vector((-.45, .75, .5)).normalized()
        ramp.color_ramp.interpolation = "CONSTANT"
        steps = ramp.color_ramp.elements
        for i, tone in enumerate(tones):
            step = steps[i] if i < 2 else steps.new(1)
            step.position, step.color = (0, .12, .55)[i], grey(tone)
        tree.links.new(normal.outputs["Normal"], dot.inputs[0])
        tree.links.new(dot.outputs["Value"], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], glow.inputs["Color"])
    return made


def flat(points, faces, tone, height):
    """A shape cut from paper, lying at a height above the ground (higher covers lower)."""
    mesh = bpy.data.meshes.new("flat")
    mesh.from_pydata([(x, y, height) for x, y in points], [], faces)
    mesh.materials.append(tone)
    bpy.context.collection.objects.link(bpy.data.objects.new("flat", mesh))


def arc(radius, start, length, width, tone, height, belly=.8):
    """A stroke along a circle, thin at both ends. Belly above 1 puts the widest place later."""
    steps, points = 64, []
    for i in range(steps + 1):
        u = i / steps
        a, w = start + length * u, width * math.sin(math.pi * u ** belly) / 2
        points += [((radius + s * w) * math.cos(a), (radius + s * w) * math.sin(a)) for s in (1, -1)]
    flat(points, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(steps)], tone, height)


def out(t, power=3):
    return 1 - (1 - min(max(t, 0), 1)) ** power


def puff(t, rnd, tones):
    """A cloud that swells at once, then breaks into balls that shrink one after another."""
    for i in range(16):
        a, far, big, end = rnd.random() * math.tau, rnd.random() ** .5, rnd.uniform(.22, .42), rnd.uniform(.6, 1)
        size = big * out(t * 4 + .35) * (1 - max(0, (t - .25) / (end - .25)) ** 1.5 if t < end else 0)
        if size > .01:
            place = (.22 + .78 * out(t)) * far * .62
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=size, location=(math.cos(a) * place, math.sin(a) * place + .1 * t, rnd.uniform(-.3, .3)))
            bpy.ops.object.shade_smooth()
            bpy.context.object.data.materials.append(tones["round"])


def ring(t, rnd, tones):
    """A shock wave of broken strokes that runs out and gets thin."""
    for i in range(7):
        start, length, near, end = i * math.tau / 7 + rnd.uniform(-.3, .3), rnd.uniform(1, 1.9), rnd.uniform(.82, .93), rnd.uniform(.7, 1)
        width = .34 * (1 - t / end) * out(t * 5 + .3) if t < end else 0
        if width > .008:
            radius = near * (.18 + .82 * out(t))
            width = min(width, radius * .3)
            arc(radius, start + t * .5, length, min(width, 2 * (1 - radius)), tones["dark"], 0)
            arc(radius + width * .1, start + t * .5 + length * .12, length * .72, width * .45, tones["white"], .1)


def shards(t, rnd, tones):
    """Splinters that burst out, turn over and shrink."""
    for i in range(15):
        a, far, big, end = i * math.tau / 15 + rnd.uniform(-.2, .2), rnd.uniform(.45, .84), rnd.uniform(.16, .32), rnd.uniform(.6, 1)
        turn = [rnd.uniform(-5, 5) for _ in range(3)]
        size = big * (1 - (t / end) ** 2) if t < end else 0
        if size > .01:
            place = far * out(t + .06, 4)
            bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=size * .6, depth=size * 1.9, location=(math.cos(a) * place, math.sin(a) * place, 0),
                                            rotation=Euler((turn[0] * t, math.pi / 2 + turn[1] * t, a + turn[2] * t)))
            bpy.context.object.data.materials.append(tones["round"])


def slash(t, rnd, tones):
    """A crescent that sweeps round, white on its outer edge, then tears into thin strokes."""
    head, tail = out(t * 3.2, 2), max(0, t - .12) / .88
    end = 2.9 - 4 * head  # the blade runs clockwise, its widest place just behind the tip
    length = 4 * head * (1 - tail ** .8)
    if length > .04:
        thin = (1 - tail) ** .8 * min(1, length)
        arc(.7, end, length, .44 * thin, tones["grey"], 0, .55)
        arc(.8, end + length * .03, length * .8, .2 * thin, tones["white"], .1, .55)
        for i in range(4):
            arc(.62 - .09 * i, end + rnd.uniform(.1, .5) * length, length * rnd.uniform(.4, .7), .07 * thin, tones["dark"], .05 + i * .01, .6)


def star(t, rnd, tones):
    """A flash of four long and four short points that pops and gets thin."""
    size, thick, turn = .96 * min(1, .5 + t * 6) * (1 - t ** 3), .3 * (1 - t) ** 1.6, .12 * t + rnd.uniform(-.1, .1)
    for scale, tone, height in ((1, "grey", 0), (.72, "white", .1)):
        points = [(0, 0)]
        for i in range(16):
            r = scale * size * ((1, thick, .5 * (1 - t), thick)[i % 4])
            points.append((r * math.sin(i * math.tau / 16 + turn), r * math.cos(i * math.tau / 16 + turn)))
        flat(points, [(0, i + 1, (i + 1) % 16 + 1) for i in range(16)], tones[tone], height)


KINDS = {f.__name__: f for f in (puff, ring, shards, slash, star)}


def main(kind, file, seed="1", size="1024"):
    if kind not in KINDS or int(size) not in (512, 1024):
        sys.exit(f"kind must be one of {' '.join(KINDS)}, size 512 or 1024")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, cell = bpy.context.scene, int(size) // SIDE
    tones = {"round": material("round", (.45, .72, 1)), "white": material("white", (1,)), "grey": material("grey", (.7,)), "dark": material("dark", (.45,))}
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"  # keeps the greys as they are written here
    scene.render.resolution_x = scene.render.resolution_y = cell
    camera = scene.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type, camera.data.ortho_scale, camera.location = "ORTHO", 2 * HALF, (0, 0, 5)
    sheet, cover = np.zeros((cell * SIDE, cell * SIDE, 4), np.float32), []
    with tempfile.TemporaryDirectory() as folder:
        for i in range(SIDE * SIDE):
            for old in list(bpy.data.objects):
                if old is not camera:
                    bpy.data.objects.remove(old)
            KINDS[kind]((i + .3) / SIDE ** 2, random.Random(int(seed)), tones)  # same chance in every picture, so shapes keep their place
            if camera.name not in scene.collection.objects:
                scene.collection.objects.link(camera)
            scene.render.filepath = str(pathlib.Path(folder) / f"{i}.png")
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(scene.render.filepath)
            data = np.empty(cell * cell * 4, np.float32)
            image.pixels.foreach_get(data)
            data = data.reshape(cell, cell, 4)
            alpha = data[..., 3]
            if max(alpha[0].max(), alpha[-1].max(), alpha[:, 0].max(), alpha[:, -1].max()) > .02:
                sys.exit(f"picture {i} touches its edge and would bleed into the next one")
            cover.append(round(float(alpha.mean()) * 100))
            row, column = SIDE - 1 - i // SIDE, i % SIDE  # Blender counts lines from below, the emitter from above
            sheet[row * cell:(row + 1) * cell, column * cell:(column + 1) * cell] = data
    sheet[..., :3][sheet[..., 3] == 0] = 1  # white under clear pixels, or small versions get dark edges
    result = bpy.data.images.new("sheet", cell * SIDE, cell * SIDE, alpha=True)
    result.alpha_mode = "CHANNEL_PACKED"
    result.pixels.foreach_set(sheet.ravel())
    pathlib.Path(file).resolve().parent.mkdir(parents=True, exist_ok=True)
    result.filepath_raw, result.file_format = str(pathlib.Path(file).resolve()), "PNG"
    result.save()
    look = np.ones_like(sheet)
    look[..., :3] = sheet[..., :3] * sheet[..., 3:] + .12 * (1 - sheet[..., 3:])
    result.pixels.foreach_set(look.ravel())
    result.filepath_raw = str(pathlib.Path(file).resolve().with_suffix("")) + "_look.png"  # on dark ground, for eyes only
    result.save()
    print(f"FLIPBOOK {kind}: percent covered per picture {cover}")
    if cover[-1] > max(cover) / 4:
        print("LOOK AT the last picture: still large, it will vanish with a jump")


if __name__ == "__main__":
    try:
        main(*sys.argv[sys.argv.index("--") + 1:])
    except SystemExit as stop:  # Blender would report success
        print("FAILED", stop, flush=True)
        os._exit(1)
