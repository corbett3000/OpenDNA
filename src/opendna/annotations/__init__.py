"""Annotation subset loaders and join helper."""
from __future__ import annotations

import json
from functools import cache
from importlib.resources import files

from opendna.models import Finding


@cache
def load_clinvar() -> dict[str, dict]:
    raw = files("opendna.annotations").joinpath("clinvar.json").read_text()
    return json.loads(raw)


@cache
def load_pharmgkb() -> dict[str, dict]:
    raw = files("opendna.annotations").joinpath("pharmgkb.json").read_text()
    return json.loads(raw)


def _carries_variant(f: Finding) -> bool:
    """True when the call is flagged, or heterozygous but tiered normal (e.g. APOE e2)."""
    if f.call_status != "called":
        return False
    if f.tier in {"warning", "risk"}:
        return True
    return f.tier == "normal" and len(set(f.genotype or "")) == 2


def annotate(
    findings: list[Finding],
    clinvar: dict[str, dict],
    pharmgkb: dict[str, dict],
) -> list[Finding]:
    """Attach ClinVar + PharmGKB entries to variant carriers (returns new list).

    Entries are keyed by rsid and describe the variant allele, so they are not
    attached to normal homozygotes or to markers without a usable call.
    """
    out: list[Finding] = []
    for f in findings:
        carrier = _carries_variant(f)
        clinvar_entry = clinvar.get(f.rsid) if carrier else None
        pgkb_entry = pharmgkb.get(f.rsid) if carrier else None
        out.append(
            f.model_copy(
                update={
                    "clinvar": clinvar_entry,
                    "pharmgkb": pgkb_entry["recommendations"] if pgkb_entry else None,
                }
            )
        )
    return out
