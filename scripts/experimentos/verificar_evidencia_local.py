"""Compatibility entry point for the local evidence replay."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.evidence_cli import main, replay_joint, verify

if __name__ == '__main__':
    raise SystemExit(main())
