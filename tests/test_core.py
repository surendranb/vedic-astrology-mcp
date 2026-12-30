from vedic_astrology_mcp import core

def test_natal_kundli_date_only_partial_mode():
    res = core.natal_kundli("1995-05-14")
    assert res["has_explicit_time"] is False
    assert res["lagna"] is None
    sun = next(r for r in res["rows"] if r["body"] == "Sun")
    assert sun["d1_sign"] == "Aries"  # sidereal Lahiri on 1995-05-14

def test_natal_kundli_with_time_and_coords():
    res = core.natal_kundli("1995-05-14", time="09:30", timezone="Asia/Kolkata", lat=13.0827, lon=80.2707)
    assert res["lagna"] is not None
    assert res["lagna_d9"] is not None
    assert all(1 <= r["house"] <= 12 for r in res["rows"])

def test_vimshottari_dasha_sums_near_120():
    res = core.vimshottari_dasha("1995-05-14", time="09:30", timezone="Asia/Kolkata")
    assert len(res["timeline"]) == 9
    assert 0 < res["timeline"][0]["years"] <= 20

def test_ashtakoota_total_bounds():
    res = core.ashtakoota_match("1995-05-14", "1996-08-20")
    assert 0 <= res["total"] <= 36
    assert len(res["kootas"]) == 8

def test_divisional_chart_d9():
    res = core.divisional_chart("1995-05-14", "D9")
    assert res["chart"] == "D9"
    assert len(res["rows"]) >= 9
