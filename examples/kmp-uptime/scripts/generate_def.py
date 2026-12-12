#!/usr/bin/env python3
"""Generate the mach_time cinterop definition with natigen.

The invocation mirrors tools/generate_framework.py of natigen-macos-kotlin
(commit 7c78e3e): the same pinned natigen 0.1.0 release binary, parsed against the local
macOS SDK with -isysroot. Only the headers differ.
"""
import argparse
import hashlib
import platform
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

NATIGEN_VERSION = "0.1.0"
NATIGEN_ARCHIVE = f"natigen-{NATIGEN_VERSION}-aarch64-apple-darwin.tar.gz"
NATIGEN_URL = f"https://github.com/natigen/natigen-kotlin/releases/download/v{NATIGEN_VERSION}/{NATIGEN_ARCHIVE}"
# SHA-256 of the archive, copied from the release's SHA256SUMS.
NATIGEN_SHA256 = "712747b90e4866012f222b31c37a0bcebeb7c044e0850110ddc68abebe68484a"

PACKAGE = "dev.natigen.examples.machtime"
TARGET = "arm64-apple-macos"
# Relative to <sdk>/usr/include.
HEADERS = ("mach/mach_time.h",)

EXAMPLE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CACHE = EXAMPLE_DIR / ".build" / "natigen"
DEFAULT_OUTPUT = EXAMPLE_DIR / "src" / "nativeInterop" / "cinterop" / "machtime.def"


def sdk_path() -> Path:
    out = subprocess.check_output(["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True).strip()
    return Path(out)


def ensure_natigen(cache: Path, explicit: Path | None) -> Path:
    """Return a natigen 0.1.0 binary: the explicit one, or the checksum-verified release download."""
    if explicit is not None:
        binary = explicit
    else:
        if sys.platform != "darwin" or platform.machine() != "arm64":
            raise SystemExit("error: the pinned natigen release is for macOS arm64; pass --natigen PATH")
        binary = cache / "natigen"
        if not binary.is_file():
            cache.mkdir(parents=True, exist_ok=True)
            archive = cache / NATIGEN_ARCHIVE
            print(f"downloading {NATIGEN_URL}")
            urllib.request.urlretrieve(NATIGEN_URL, archive)
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            if digest != NATIGEN_SHA256:
                archive.unlink()
                raise SystemExit(f"error: checksum mismatch for {NATIGEN_ARCHIVE}: {digest}")
            with tarfile.open(archive) as tar:
                tar.extract("natigen", cache, filter="data")
            binary.chmod(0o755)
    version = subprocess.check_output([str(binary), "--version"], text=True).strip()
    if version != f"natigen {NATIGEN_VERSION}":
        raise SystemExit(f"error: expected natigen {NATIGEN_VERSION}, found {version!r}")
    return binary


def generate(natigen: Path, output: Path, check: bool = False) -> None:
    sdk = sdk_path()
    headers = [sdk / "usr" / "include" / name for name in HEADERS]
    missing = [str(h) for h in headers if not h.is_file()]
    if missing:
        raise SystemExit(f"error: SDK headers not found: {missing}")
    output.parent.mkdir(parents=True, exist_ok=True)
    args = [
        str(natigen), *map(str, headers),
        "--language=c",
        f"--target={TARGET}",
        "--compiler-opt=-isysroot", f"--compiler-opt={sdk}",
        f"--package={PACKAGE}",
        "-o", str(output),
    ]
    if check:
        args.append("--check")
    print("+", " ".join(args))
    subprocess.run(args, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--natigen", type=Path, help="existing natigen 0.1.0 binary (default: download the pinned release)")
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE, help="where the release binary is kept")
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="do not write; exit 1 if the output is missing or stale")
    args = parser.parse_args()
    generate(ensure_natigen(args.cache, args.natigen), args.output, args.check)


if __name__ == "__main__":
    main()
