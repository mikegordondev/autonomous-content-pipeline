from src.audit.econ_validity_checker import check_content_pillar, check_value_prop_pillar


def test_content_pillar_catches_partisan_and_slot_traps():
    segments = [
        (0.0, 5.0, "The incompetent minister caused this crisis."),
        (5.0, 12.0, "In September 2026 inflation data points show 0.6 percent."),
    ]
    findings = check_content_pillar("W2-2", segments)
    severities = [f.severity for f in findings]
    assert "FAIL" in severities
    assert any("September 2026" in f.message for f in findings)
    assert any("Partisan" in f.message for f in findings)


def test_content_pillar_passes_clean_educational_segment():
    segments = [
        (0.0, 6.0, "According to the CBTT Monetary Policy Report, headline inflation was 0.6 percent."),
        (6.0, 12.0, "This content is for educational and informational purposes only and is not financial advice."),
    ]
    findings = check_content_pillar("W2-2", segments)
    assert all(f.severity == "PASS" for f in findings)


def test_value_prop_pillar_flags_friday_ledger_table_build():
    vp = check_value_prop_pillar("W2-5", [])
    assert vp.feasibility == "NEEDS_ASSET_BUILD"
    assert "15-island" in vp.promised_give
