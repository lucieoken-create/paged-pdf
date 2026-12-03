#!/usr/bin/env python3
"""Prove the checks check something.

A check that has never failed is a check you cannot trust. This builds every
book in the repo and asserts what each must do:

  looks/san-luis/           thirteen pages. Every check passes.
  looks/london/             four pages of a second look. Every check passes.
  looks/spain/              four pages of a third. Every check passes.
  fixtures/rejected-draft/  the draft a person rejected on sight. The layout
                            lint and the consistency check must fail, and for
                            the reasons named below.

    python3 scripts/selftest.py
"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MUST_FLAG = ["clipped", "uneven-rows", "off-centre", "double-rule", "under 60% full"]


def run(folder):
    d = ROOT / folder
    subprocess.run([sys.executable, "build.py"], cwd=d, check=True,
                   stdout=subprocess.DEVNULL)
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "check.py"), "check.json"],
                       cwd=d, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    ok = True

    for look in ("san-luis", "london", "spain"):
        code, out = run(f"looks/{look}")
        good = code == 0 and "ALL CHECKS PASSED" in out
        print(f"{'ok  ' if good else 'FAIL'}  looks/{look}/ passes every check")
        if not good:
            print(out[-1500:])
        ok &= good

    code, out = run("fixtures/rejected-draft")
    good = code != 0
    print(f"{'ok  ' if good else 'FAIL'}  fixtures/rejected-draft/ is rejected")
    ok &= good
    for needle in MUST_FLAG:
        hit = needle in out
        print(f"{'ok  ' if hit else 'FAIL'}    ...and the report names: {needle}")
        ok &= hit
    for passes in ("no page overflows", "one x per axis", "every source word appears"):
        hit = passes in out
        print(f"{'ok  ' if hit else 'FAIL'}    ...while still passing: {passes}")
        ok &= hit

    print("\n" + ("selftest passed" if ok else "selftest FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
