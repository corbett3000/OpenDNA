"""Panel keys must match GRCh37 plus-strand genotypes, as 23andMe reports them.

The reverse-complement fallback cannot repair these sites: either both homozygotes
already match a panel key directly, or the site is palindromic (A/T, C/G).
"""
import pytest

from opendna.analyzer import analyze
from opendna.models import Finding
from opendna.panels import load_panels
from opendna.summaries import build_analysis_summary


def _finding(rsid: str, genotype: str) -> Finding:
    findings = analyze({rsid: genotype}, load_panels())
    return next(f for f in findings if f.rsid == rsid)


@pytest.mark.parametrize(
    ("rsid", "genotype", "tier"),
    [
        ("rs1142345", "TT", "normal"),  # TPMT *3C: T>C on plus (c.719A>G)
        ("rs1142345", "CT", "warning"),
        ("rs1142345", "CC", "risk"),
        ("rs67376798", "TT", "normal"),  # DPYD c.2846A>T: T>A on plus
        ("rs67376798", "AT", "risk"),
        ("rs67376798", "AA", "risk"),
        ("rs2230199", "GG", "normal"),  # C3 R102G: G>C on plus
        ("rs2230199", "CC", "risk"),
        ("rs776746", "CC", "normal"),  # CYP3A5 *3/*3 non-expressor
        ("rs776746", "TT", "warning"),
    ],
)
def test_plus_strand_tiers(rsid: str, genotype: str, tier: str) -> None:
    assert _finding(rsid, genotype).tier == tier


@pytest.mark.parametrize(
    ("rsid", "genotype", "text"),
    [
        ("rs713598", "GG", "Taster"),
        ("rs713598", "CC", "Non-taster"),
        ("rs602662", "GG", "Likely secretor"),
        ("rs602662", "AA", "Likely non-secretor"),
    ],
)
def test_plus_strand_notes(rsid: str, genotype: str, text: str) -> None:
    assert _finding(rsid, genotype).note.startswith(text)


@pytest.mark.parametrize(
    ("rsid", "insight_id", "reference", "variant"),
    [("rs67376798", "dpyd", "TT", "AA"), ("rs2230199", "amd", "GG", "CC")],
)
def test_composites_count_the_variant_allele(
    rsid: str, insight_id: str, reference: str, variant: str
) -> None:
    panels = load_panels()

    def tier(genotype: str) -> str:
        summary = build_analysis_summary(analyze({rsid: genotype}, panels), panels)
        return next(i.tier for i in summary.derived_insights if i.id == insight_id)

    assert tier(reference) == "normal"
    assert tier(variant) != "normal"
