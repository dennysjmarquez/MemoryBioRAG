#!/usr/bin/env python3
"""Create an ignored local preview of the MemoryBioRAG-Stable candidate."""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from stable_packaging import PackagingError, REPOSITORY_ROOT, create_stage, validate_stable_tag
from stable_cut import baseline, committed_tree


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and audit a local Stable preview without changing Git's index or publishing anything.",
        epilog=(
            "Example:\n"
            "  python scripts/stage_stable.py --version v36.1\n\n"
            "Review .staging/stable/preview/report.md, manifest.json, TREE_SHA256, and tree/ before\n"
            "running release_stable.py. A completed run replaces the one current preview.\n"
            "READY exits with status 0; BLOCKED or a packaging error exits with status 2."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        required=True,
        help="Explicit target Stable tag in vX.X form. DEV metadata must agree with itself; the target may differ.",
    )
    parser.add_argument('--source-commit', help='DEV commit or ref resolved once to an immutable Git object')
    parser.add_argument('--stable-repo', type=Path, help='Local trusted clone of the public Stable repository')
    parser.add_argument('--base-tag', help='Published Stable tag to compare with the transformed candidate')
    args = parser.parse_args(argv)
    fields = (args.source_commit, args.stable_repo, args.base_tag)
    if any(fields) and not all(fields):
        parser.error('--source-commit, --stable-repo and --base-tag are required together')
    try:
        if all(fields):
            tag = validate_stable_tag(args.base_tag)
            target = validate_stable_tag(args.version)
            if tuple(map(int, target[1:].split('.'))) <= tuple(map(int, tag[1:].split('.'))):
                raise PackagingError('The target Stable version must be newer than the selected baseline.')
            base = baseline(args.stable_repo, tag)
            with committed_tree(REPOSITORY_ROOT, args.source_commit) as (source, commit, tracked):
                policy = hashlib.sha256((source / 'release_manifest.toml').read_bytes()).hexdigest()
                result = create_stage(REPOSITORY_ROOT, target, source=source, tracked=tracked,
                    provenance=dict(commit=commit, policy_sha256=policy), base=base)
        else:
            result = create_stage(REPOSITORY_ROOT, args.version)
    except (PackagingError, OSError) as exc:
        print(f"STAGE FAILED: {exc}", file=sys.stderr)
        return 2
    print(f"Stage status: {result['status'].upper()}")
    print(f"Version: {result['version']}")
    print(f"Preview: {result['stage_directory']}")
    print(f"Tree SHA-256: {result['tree_sha256']}")
    print(f"Included/generated files: {sum(item['decision'] in {'included', 'generated'} for item in result['files'])}")
    print(f"Excluded/deleted paths: {sum(item['decision'] in {'excluded', 'deleted'} for item in result['files'])}")
    print(f"Blockers: {len(result['blockers'])}; warnings: {len(result['warnings'])}")
    print("Review report: " + str(Path(result["stage_directory"]) / "report.md"))
    print("No commit, tag, push, merge, upload, or publication was performed.")
    return 0 if result["status"] == "ready" else 2


if __name__ == "__main__":
    raise SystemExit(main())
