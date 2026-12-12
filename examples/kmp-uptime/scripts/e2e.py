#!/usr/bin/env python3
"""End-to-end test: natigen -> .def -> Gradle -> native executable -> uptime assertion.

1. Generate the mach_time .def with natigen (scripts/generate_def.py); fail if generation fails.
2. Compare it with the checked-in .def. A difference is reported; it only fails with --strict-drift,
   because the .def contains the local SDK path.
3. Build the macOS arm64 executable with Gradle, using the freshly generated .def.
4. Run it, parse the uptime_seconds=<n> line, and require a positive integer that also agrees (within
   a minute) with an independent reading from the sysctl command line tool.
Optional: --cross also builds the linuxX64 and mingwX64 stub executables.
"""
import argparse
import difflib
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_def  # noqa: E402

EXAMPLE_DIR = generate_def.EXAMPLE_DIR
WORK = EXAMPLE_DIR / ".build" / "e2e"
EXECUTABLE = EXAMPLE_DIR / "build" / "bin" / "macosArm64" / "debugExecutable" / "kmp-uptime.kexe"
LINE = re.compile(r"^uptime_seconds=(\d+)$", re.MULTILINE)
# Allowed difference between the program and the independent reading. mach_continuous_time and kern.boottime use different clocks, so allow for clock adjustments.
TOLERANCE_SECONDS = 60


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def step(title: str) -> None:
    print(f"\n=== {title}", flush=True)


def independent_uptime() -> int:
    out = subprocess.check_output(["sysctl", "-n", "kern.boottime"], text=True)
    match = re.search(r"sec = (\d+)", out)
    if not match:
        fail(f"cannot parse sysctl output: {out!r}")
    return int(time.time()) - int(match.group(1))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--natigen", type=Path, help="existing natigen 0.1.0 binary (default: pinned release download)")
    parser.add_argument("--strict-drift", action="store_true", help="fail when the generated .def differs from the checked-in one")
    parser.add_argument("--cross", action="store_true", help="also build the linuxX64 and mingwX64 stub executables")
    args = parser.parse_args()
    if sys.platform != "darwin":
        fail("the end-to-end test runs on macOS only")

    step("1. generate the .def with natigen")
    natigen = generate_def.ensure_natigen(generate_def.DEFAULT_CACHE, args.natigen)
    fresh = WORK / "machtime.def"
    fresh.unlink(missing_ok=True)
    try:
        generate_def.generate(natigen, fresh)
    except (subprocess.CalledProcessError, SystemExit) as error:
        fail(f"natigen generation failed: {error}")
    text = fresh.read_text() if fresh.is_file() else ""
    if f"package = {generate_def.PACKAGE}" not in text or "headers = mach/mach_time.h" not in text:
        fail("generated .def lacks the expected package/headers lines")
    print(f"generated {fresh} ({len(text.splitlines())} lines)")

    step("2. compare with the checked-in .def")
    committed = generate_def.DEFAULT_OUTPUT.read_text()
    if committed == text:
        print("checked-in .def is identical to the fresh one")
    else:
        diff = "".join(difflib.unified_diff(committed.splitlines(True), text.splitlines(True), "checked-in", "fresh", n=0))
        print("checked-in .def differs (expected when the SDK path or SDK version differs):")
        print(diff[:2000])
        if args.strict_drift:
            fail("generated .def differs from the checked-in one")

    step("3. build the macOS arm64 executable with the fresh .def")
    gradle = [str(EXAMPLE_DIR / "gradlew"), "--console=plain", "--no-daemon", f"-Puptime.def={fresh}"]
    tasks = [":linkDebugExecutableMacosArm64"]
    if args.cross:
        tasks += [":linkDebugExecutableLinuxX64", ":linkDebugExecutableMingwX64"]
    result = subprocess.run([*gradle, *tasks], cwd=EXAMPLE_DIR)
    if result.returncode != 0:
        fail(f"gradle build failed with exit code {result.returncode}")
    if not EXECUTABLE.is_file():
        fail(f"executable not found: {EXECUTABLE}")

    step("4. run it and assert the uptime")
    before = independent_uptime()
    run = subprocess.run([str(EXECUTABLE)], capture_output=True, text=True, timeout=60)
    after = independent_uptime()
    print(run.stdout, end="")
    if run.returncode != 0:
        fail(f"executable exited with {run.returncode}: {run.stderr.strip()}")
    matches = LINE.findall(run.stdout)
    if len(matches) != 1:
        fail(f"expected exactly one uptime_seconds=<n> line, got {len(matches)}")
    seconds = int(matches[0])
    if seconds <= 0:
        fail(f"uptime must be positive, got {seconds}")
    if not (before - TOLERANCE_SECONDS <= seconds <= after + TOLERANCE_SECONDS):
        fail(f"uptime {seconds}s disagrees with sysctl kern.boottime ({before}..{after}s)")
    print(f"independent reading via sysctl: {before}..{after}s")
    print(f"PASS: uptime_seconds={seconds}")


if __name__ == "__main__":
    main()
