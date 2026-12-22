"""S1 at parser level: the agreed charge-sheet format (SPEC §4.1)."""
from app.charge_sheet import REQUIRED_FIELDS, validate


def test_default_charge_sheet_is_valid(panel):
    result = validate(panel.default_charge_sheet)
    assert result.ok, result.errors
    assert result.fields["Case ID"] == "TRB-JS-001"


def test_every_missing_field_is_named(panel):
    text = panel.default_charge_sheet.replace("## Defendant", "## Removed A").replace("## Question", "## Removed B")
    result = validate(text)
    assert not result.ok
    assert "Missing or empty field: Defendant" in result.errors
    assert "Missing or empty field: Question" in result.errors


def test_empty_field_is_refused(panel):
    text = panel.default_charge_sheet.replace(
        "## Deceased\nDaenerys Targaryen", "## Deceased\n"
    )
    assert "Missing or empty field: Deceased" in validate(text).errors


def test_empty_text_lists_all_required_fields():
    result = validate("")
    assert len(result.errors) == len(REQUIRED_FIELDS)


def test_allowed_verdicts_cannot_be_changed(panel):
    text = panel.default_charge_sheet.replace("JUSTIFIED or NOT JUSTIFIED", "GUILTY or NOT GUILTY")
    assert any("Allowed verdicts" in e for e in validate(text).errors)


def test_panel_is_2_defence_2_prosecution_3_judges(panel):
    assert [a.side for a in panel.advocates].count("defence") == 2
    assert [a.side for a in panel.advocates].count("prosecution") == 2
    assert len(panel.judges) == 3
