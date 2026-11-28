"""Read-only structural check of an existing PlayGTA5 data directory."""
import argparse
import json
from pathlib import Path
import stat
import sys

VERSION = "1791169379-5814"
SAFE_JS_INTEGER = 2**53 - 1


def read_manifest(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("files"), list) or not data["files"]:
        raise ValueError("expected an object with a nonempty files array")
    return data


def check(root, reference=None):
    root = root.resolve(strict=True)
    manifest = (root / "manifest.json").resolve(strict=True)
    if not manifest.is_relative_to(root) or not manifest.is_file():
        raise ValueError("manifest.json must be a regular file inside data/")
    data = read_manifest(manifest)

    issues = []
    if data.get("version") != VERSION:
        issues.append(f"manifest version differs from {VERSION}")
    for name in ("common", "x64"):
        directory = root / name
        if not directory.resolve().is_relative_to(root) or not directory.is_dir():
            issues.append(f"{name}/ is missing or outside data/")

    if reference is not None:
        expected = read_manifest(reference)
        if expected.get("version") != VERSION or expected.get("mount") != "/game/":
            raise ValueError("reference must have the expected version and mount")
        if any(not isinstance(row, list) or len(row) < 2 for row in expected["files"]):
            raise ValueError("reference entries must contain path and size")
        if data.get("mount") != expected["mount"]:
            issues.append("manifest mount differs from reference")
        if len(data["files"]) != len(expected["files"]):
            issues.append("manifest entry count differs from reference")
        for index, (entry, baseline) in enumerate(zip(data["files"], expected["files"])):
            if not isinstance(entry, list) or entry[:2] != baseline[:2]:
                issues.append(f"files[{index}]: path or size differs from reference at this ID")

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
        "reference_comparison_performed": reference is not None,
        "files": len(data["files"]),
        "declared_bytes": total,
        "rpf_entries": archives,
        "issue_count": len(issues),
        "issues": issues[:25],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--reference", type=Path, help="compare mount and ordered path/size pairs")
    args = parser.parse_args()
    try:
        report = check(args.data, args.reference)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Cannot inspect data directory: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["structural_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
