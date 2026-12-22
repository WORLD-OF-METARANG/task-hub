"""WORLD-OF-METARANG Autonomous Comment-to-Milestone RCA Engine (GOV-RCA-12)."""
from __future__ import annotations

from pathlib import Path

ENGINE_VERSION = "1.0.0"
ORG_NAME = "WORLD-OF-METARANG"
HUB_REPO = "task-hub"
MAX_ESCALATIONS_PER_RUN = 3
HUB_ROOT = Path(__file__).resolve().parents[2]
ORG_ROOT = HUB_ROOT.parent

__all__ = [
    "ENGINE_VERSION",
    "ORG_NAME",
    "HUB_REPO",
    "MAX_ESCALATIONS_PER_RUN",
    "HUB_ROOT",
    "ORG_ROOT",
]
