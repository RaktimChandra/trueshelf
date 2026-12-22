"""Assemble the GitHub Pages proof site into ./site (pushed to the gh-pages branch).

site/
  index.html            proof page (proof/index.html)
  app/                  the live prototype (copy of web/)
  app.html              redirect to app/ for old links
  bundle.json           source served to the in-browser verification and code viewer
  tests.json            latest pytest results
  evidence.json         every number, from scripts/build_data.py
  slide-NN.png, deck PDF, video.mp4, r2-*.png, qr.svg
"""
import json, pathlib, shutil, subprocess, sys, xml.etree.ElementTree as ET
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def tests_json():
    xmlp = ROOT / "site" / "_junit.xml"
    subprocess.run([sys.executable, "-m", "pytest", "-q", f"--junitxml={xmlp}"], cwd=ROOT, check=False)
    root = ET.parse(xmlp).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    tests = []
    for tc in suite.iter("testcase"):
        ok = tc.find("failure") is None and tc.find("error") is None
        tests.append({"file": tc.get("classname").split(".")[-1], "name": tc.get("name"), "time": float(tc.get("time")), "ok": ok})
    xmlp.unlink()
    return {"total": len(tests), "passed": sum(t["ok"] for t in tests), "time": round(float(suite.get("time")), 1),
            "timestamp": datetime.now(timezone.utc).isoformat(), "tests": tests}


def bundle(vendor_from):
    b = {}
    for p in sorted((ROOT / "trueshelf").rglob("*.py")):
        b[str(p.relative_to(ROOT))] = p.read_text()
    b["tests/test_units.py"] = (ROOT / "tests" / "test_units.py").read_text()
    b["verify.py"] = (ROOT / "proof" / "verify.py").read_text()
    old = json.loads(pathlib.Path(vendor_from).read_text())
    b.update({k: v for k, v in old.items() if k.startswith("vendor/")})
    return b


def main(assets: str, vendor_bundle: str):
    assets = pathlib.Path(assets)
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    shutil.copy(ROOT / "proof" / "index.html", SITE / "index.html")
    shutil.copytree(ROOT / "web", SITE / "app")
    (SITE / "app.html").write_text('<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=app/"><a href="app/">Open the prototype</a>\n')
    (SITE / "bundle.json").write_text(json.dumps(bundle(vendor_bundle)))
    shutil.copy(ROOT / "data" / "evidence.json", SITE / "evidence.json")
    for f in assets.iterdir():
        shutil.copy(f, SITE / f.name)
    (SITE / ".nojekyll").write_text("")
    (SITE / "tests.json").write_text(json.dumps(tests_json(), indent=0))
    print("site ready:", sorted(p.name for p in SITE.iterdir()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
