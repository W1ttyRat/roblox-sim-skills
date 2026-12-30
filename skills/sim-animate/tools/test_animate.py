"""Proves that animate.py builds an example and refuses misspelled fields with an exit code. Takes a few seconds.
Usage: py test_animate.py <blender.exe>"""
import copy, json, pathlib, subprocess, sys, tempfile

here = pathlib.Path(__file__).resolve().parent
good = json.loads((here.parent / "examples/pet_idle.json").read_text(encoding="utf8"))
CASES = [("ANIMATION PetIdle", 0, good)]
for change in (lambda s: s.update(mrkers={}), lambda s: s["parts"]["Body"].update(centre=[0, 0, 0]),
               lambda s: s["keys"][1].update(eas="snap"), lambda s: s["keys"][1]["pose"].update(Tail={"trun": [0, 30, 0]})):
    spec = copy.deepcopy(good)
    change(spec)
    CASES.append(("unknown", 1, spec))

failed = 0
for expected, code, spec in CASES:
    with tempfile.TemporaryDirectory() as folder:
        file = pathlib.Path(folder) / "spec.json"
        file.write_text(json.dumps(spec), encoding="utf8")
        done = subprocess.run([sys.argv[1], "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(here / "animate.py"), "--", str(file), folder],
                              capture_output=True, text=True, encoding="utf8", errors="replace")
    fine = done.returncode == code and expected in done.stdout and "Traceback" not in done.stdout + done.stderr
    failed += not fine
    print("ok    " if fine else "FAILED", expected, "" if fine else f"exit {done.returncode}\n{(done.stdout + done.stderr)[-1200:]}", flush=True)
sys.exit(failed > 0)
