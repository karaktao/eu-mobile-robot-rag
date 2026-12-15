"""Independent English queries for source selection and coverage boundaries."""
from datetime import date
from types import SimpleNamespace

import pytest

from rag_app.coverage import reference_gap
from rag_app.ranking import preferred_sources, structural_label
from rag_app.references import matches_act, requested_acts


@pytest.mark.parametrize("series,edition", [
    ("ISO 10218", "ISO 10218-2:2025"),
    ("IEC 62443", "IEC 62443-4-2:2019"),
])
def test_series_is_not_a_specific_edition(series, edition):
    assert matches_act(edition, series)
    assert not matches_act(edition, series + ":2011")
    assert not matches_act(edition, series + "-9")
    assert not matches_act(edition, edition.split(":")[0] + ":2011")
    assert not reference_gap("Search " + series, [SimpleNamespace(act_id=edition)], date.today())


def test_citation_target_versus_second_request():
    assert requested_acts("Where does ISO 3691-4 refer to ISO 14120?") == {"ISO 3691-4"}
    assert requested_acts("Compare ISO 3691-4 and ISO 14120.") == {"ISO 3691-4", "ISO 14120"}
    assert requested_acts("Does ISO 3691-4 cite ISO 14120? Quote ISO 14120.") == {"ISO 3691-4", "ISO 14120"}


def test_ranking_hints_are_not_explicit_references():
    q = "compare both eu machinery acts on conformity"
    assert preferred_sources(q) == {"2006/42/EC", "2023/1230"}
    assert not requested_acts(q)
    assert structural_label("see table b.2 for details") == "table b.2"
