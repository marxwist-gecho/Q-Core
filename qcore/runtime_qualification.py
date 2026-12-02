"""Fail-closed preflight for optional Stim/PyMatching execution."""
from __future__ import annotations

import importlib
import importlib.metadata
import json
import platform
from typing import Any


def runtime_preflight() -> dict[str, Any]:
    packages = ("stim", "pymatching", "numpy")
    versions = {}
    missing = []
    import_errors = {}
    for package in packages:
        try:
            module = importlib.import_module(package)
            versions[package] = importlib.metadata.version(package)
        except (ImportError, importlib.metadata.PackageNotFoundError) as exc:
            missing.append(package)
            import_errors[package] = str(exc)
    return {
        "qualification": "READY" if not missing else "BLOCKED_MISSING_DEPENDENCIES",
        "python_version": platform.python_version(),
        "packages": versions,
        "missing_packages": missing,
        "import_errors": import_errors,
        "benchmark_executed": False,
        "evidence_note": (
            "Preflight only. READY means dependencies import; it does not mean "
            "the benchmark has executed or passed."
        ),
    }


def main():
    print(json.dumps(runtime_preflight(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
