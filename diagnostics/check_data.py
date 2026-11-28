"""Read-only structural check of an existing PlayGTA5 data directory."""
import argparse
import json
from pathlib import Path
import stat
import sys

VERSION = "1791169379-5814"
SAFE_JS_INTEGER = 2**53 - 1


def check(root):
    root = root.resolve(strict=True)
    manifest = (root / "manifest.json").resolve(strict=True)
    if not manifest.is_relative_to(root) or not manifest.is_file():
        raise ValueError("manifest.json must be a regular file inside data/")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("files"), list) or not data["files"]:
        raise ValueError("expected an object with a nonempty files array")

    issues = []
    if data.get("version") != VERSION:
        issues.append(f"manifest version differs from {VERSION}")
    for name in ("common", "x64"):
        directory = root / name
        if not directory.resolve().is_relative_to(root) or not directory.is_dir():
            issues.append(f"{name}/ is missing or outside data/")

    paths = set()
    archives = 0
    total = 0
    for index, entry in enumerate(data["files"]):
        if not isinstance(entry, list) or len(entry) < 2:
            issues.append(f"files[{index}]: expected [path, size, ...]")
            continue
        name, size = entry[:2]
        if (not isinstance(name, str) or any(c in name for c in ("\\", ":", "\x00"))
                or any(part in ("", ".", "..") for part in name.split("/"))):
            issues.append(f"files[{index}]: invalid relative path")
            continue
        if name in paths:
            issues.append(f"files[{index}]: duplicate path {name!r}")
            continue
        paths.add(name)
        if type(size) is not int or not 0 <= size <= SAFE_JS_INTEGER:
            issues.append(f"files[{index}]: invalid size")
            continue
        total += size
        archives += name.lower().endswith(".rpf")
        try:
            target = (root / name).resolve(strict=True)
            if not target.is_relative_to(root):
                issues.append(f"{name!r}: points outside data/")
                continue
            info = target.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_size != size:
                issues.append(f"{name!r}: expected regular file of {size} bytes")
        except (OSError, RuntimeError) as error:
            issues.append(f"{name!r}: {error}")
    return {
        "structural_checks_passed": not issues,
        "runtime_compatibility_verified": False,
        "files": len(data["files"]),
        "declared_bytes": total,
        "rpf_entries": archives,
        "issue_count": len(issues),
        "issues": issues[:25],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    args = parser.parse_args()
    try:
        report = check(args.data)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Cannot inspect data directory: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["structural_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
