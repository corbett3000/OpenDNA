import pytest

from opendna.analyzer import analyze
from opendna.annotations import annotate, load_clinvar, load_pharmgkb
from opendna.models import Finding
from opendna.panels import load_panels


def test_load_clinvar_returns_dict_keyed_by_rsid() -> None:
    data = load_clinvar()
    assert isinstance(data, dict)
    assert "rs1142345" in data  # TPMT *3C
    assert data["rs1142345"]["clinical_significance"]


def test_load_pharmgkb_returns_dict_keyed_by_rsid() -> None:
    data = load_pharmgkb()
    assert "rs1142345" in data
    entry = data["rs1142345"]
    assert "recommendations" in entry


def test_annotate_adds_clinvar_and_pharmgkb_to_findings() -> None:
    findings = [
        Finding(
            panel_id="pharmacogenomics",
            rsid="rs1142345",
            gene="TPMT",
            genotype="CC",
            tier="risk",
            note="Poor metabolizer",
            description="Thiopurine metabolism",
        )
    ]
    annotated = annotate(findings, load_clinvar(), load_pharmgkb())
    assert annotated[0].clinvar is not None
    assert annotated[0].pharmgkb is not None
    assert len(annotated[0].pharmgkb) >= 1


def test_annotate_leaves_unknown_rsids_untouched() -> None:
    findings = [
        Finding(
            panel_id="test",
            rsid="rs9999999999",
            gene="TEST",
            genotype="AA",
            tier="unknown",
            note="",
            description="",
        )
    ]
    annotated = annotate(findings, load_clinvar(), load_pharmgkb())
    assert annotated[0].clinvar is None
    assert annotated[0].pharmgkb is None


def test_annotate_skips_normal_and_uncalled_findings() -> None:
    base = Finding(
        panel_id="pharmacogenomics",
        rsid="rs1142345",
        gene="TPMT",
        genotype="TT",
        tier="normal",
        note="Normal metabolizer.",
        description="Thiopurine metabolism",
    )
    no_call = base.model_copy(
        update={"genotype": "--", "tier": "unknown", "call_status": "no_call"}
    )
    for finding in annotate([base, no_call], load_clinvar(), load_pharmgkb()):
        assert finding.clinvar is None
        assert finding.pharmgkb is None


@pytest.mark.parametrize(
    ("rsid", "carrier", "reference"),
    [("rs7412", "CT", "CC"), ("rs1800730", "AT", "AA")],  # APOE e2, HFE S65C
)
def test_annotate_keeps_clinvar_for_normal_tier_carriers(
    rsid: str, carrier: str, reference: str
) -> None:
    def finding(genotype: str) -> Finding:
        findings = analyze({rsid: genotype}, load_panels())
        annotated = annotate(findings, load_clinvar(), load_pharmgkb())
        return next(f for f in annotated if f.rsid == rsid)

    assert finding(carrier).tier == "normal"
    assert finding(carrier).clinvar is not None
    assert finding(reference).clinvar is None
