from vedic_astrology_mcp import server
def test_all_server_tools_no_time_shadow():
    assert "Vedic Sky" in server.sky_today()
    assert "Vedic Natal Kundli" in server.natal_kundli("1985-03-22", timezone="Asia/Kolkata")
    assert "Vedic Natal Kundli" in server.natal_kundli("1985-03-22", time="09:30", timezone="Asia/Kolkata", lat=10.7725, lon=79.6366)
    assert "D9 Divisional Chart" in server.divisional_chart("1985-03-22", "D9")
    assert "Vimshottari Dasha" in server.vimshottari_dasha("1985-03-22", timezone="Asia/Kolkata")
    assert "Ashtakoota Match" in server.ashtakoota_match("1985-03-22", "1986-05-10")
    assert "Traditional Pattern Check" in server.detect_doshas("1985-03-22", timezone="Asia/Kolkata")
