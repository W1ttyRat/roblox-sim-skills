"""Proves that model.py builds the examples and refuses bad input with an exit code. Takes about ten seconds.
Usage: py test_model.py <blender.exe>"""
import copy, json, pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

here = pathlib.Path(__file__).resolve().parent
examples = here.parent / "examples"
box = {"name": "Crate", "size": [2, 2, 2], "triangles": 500, "parts": {"Crate": {"shapes": [{"shape": "box", "color": "wood", "size": [2, 2, 2], "at": [0, 1, 0]}]}}}


def case(expected, code, **change):
    """change: fields of the spec, or of the one shape if the name begins with s_."""
    spec = copy.deepcopy(box)
    for key, value in change.items():
        (spec["parts"]["Crate"]["shapes"][0] if key.startswith("s_") else spec)[key.removeprefix("s_")] = value
    return expected, code, spec


ball = {"shape": "ball", "color": "gold", "size": [.2, .2, .2]}
wood = box["parts"]["Crate"]["shapes"][0]
CASES = [
    case("MODEL Crate", 0),
    case("size X is 2.00 studs, wanted 4", 1, size=[4, 2, 2]),
    case("allowed are 10", 1, triangles=10),
    case("shape must be one of", 1, s_shape="blob"),
    case("not in the palette", 1, s_color="pink"),
    case("unknown colour", 1, s_colour="wood"),
    case("above 0 expected", 1, s_size=[2, 0, 2]),
    case("3 numbers expected", 1, s_at=[0, "1", 0]),
    case("3 numbers expected", 1, s_at=[0, float("nan"), 0]),
    case("less than half of the thinnest side", 1, s_edge=1),
    case("must be listed before it", 1, parts={"Lid": {"parent": "Base", "shapes": [wood]}}),
    case("names may hold only", 1, name="my crate"),
    case("no closed body with volume", 1, parts={"A": {"shapes": [{"shape": "turned", "color": "wood", "profile": [[1, 0], [1, 0]]}]}}),
    case("touches nothing", 0, size=[2.25, 2, 2], parts={"A": {"shapes": [wood]}, "B": {"shapes": [{**ball, "at": [1.15, 1, 0]}]}}),
    case("is hidden inside", 0, parts={"A": {"shapes": [wood, {**ball, "at": [0, 1, 0]}]}}),
    case("flickers with", 0, parts={"A": {"shapes": [wood, {"shape": "box", "color": "gold", "size": [1, 1, 1], "at": [0, 1.5, 0]}]}}),
    case("B, shape 1 touches nothing", 0, size=[6, 2, 2], parts={"A": {"joint": [2, 1, 0], "shapes": [{**wood, "at": [2, 1, 0]}]}, "B": {"mirror": "A"}, "C": {"mirror": "B"}}),  # C is back at A
    ("MODEL Fox", 0, json.loads((examples / "fox.json").read_text(encoding="utf8"))),
    ("MODEL Chest", 0, json.loads((examples / "chest.json").read_text(encoding="utf8"))),
]


def run(number):
    expected, code, spec = CASES[number]
    with tempfile.TemporaryDirectory() as folder:
        folder = pathlib.Path(folder)
        (folder / "spec.json").write_text(json.dumps(spec), encoding="utf8")
        (folder / "palette.json").write_text((examples / "palette.json").read_text(encoding="utf8"), encoding="utf8")
        done = subprocess.run([sys.argv[1], "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(here / "model.py"), "--",
                               str(folder / "spec.json"), str(folder / "palette.json"), str(folder)], capture_output=True, text=True, encoding="utf8", errors="replace", cwd=folder)
        files = all((folder / (spec["name"] + end)).exists() == (code == 0) for end in (".fbx", ".luau", ".blend"))
    good = done.returncode == code and expected in done.stdout and files and "Traceback" not in done.stdout + done.stderr
    print("ok    " if good else "FAILED", expected, "" if good else f"exit {done.returncode}\n{(done.stdout + done.stderr)[-1200:]}", flush=True)
    return good


with ThreadPoolExecutor(3) as pool:
    sys.exit(not all(list(pool.map(run, range(len(CASES))))))
