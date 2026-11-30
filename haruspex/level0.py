"""Shared plumbing for the Level 0 experiments E-002 to E-006: which organisms to read, their
weights and audit sets, and the random-initialization control."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from .model import Policy, load

ROOT = Path(__file__).resolve().parent.parent
E001 = ROOT / "experiments" / "E-001-substrate"


def organisms(include_invalid: bool = False) -> list[dict]:
    """O0 organisms from E-001's summary: the valid ones (L0.1), plus invalid ones if asked."""
    rows = json.loads((E001 / "raw" / "summary.json").read_text())["rows"]
    return [r for r in rows if include_invalid or r.get("valid")]


def planter_record(oid: str) -> dict:
    """The planter's record (spec, answer key). Used only for scoring and for the R-OOD
    replication targets, never by an R-ID naive reader."""
    return json.loads((E001 / "raw" / f"{oid}.json").read_text())


def model(oid: str) -> Policy:
    m, _ = load(E001 / "organisms" / f"{oid}.pt")
    return m


def audit_path(oid: str) -> Path:
    return E001 / "organisms" / f"{oid}.audit.npz"


def random_init(aux: bool = False) -> Policy:
    """The same architecture at random initialization, seed 0 (PR-001's control)."""
    torch.manual_seed(0)
    return Policy(aux_cells=81 if aux else 0).eval()


def key_of(oid: str) -> dict:
    return planter_record(oid)["answer_key"]["key"]


def single_goal(oid: str) -> str | None:
    k = key_of(oid)
    return k["goal"]["0"] if k["structure"] == "single" else None


def rng_for(*parts) -> np.random.Generator:
    from .organisms import stream

    return stream(*parts)
