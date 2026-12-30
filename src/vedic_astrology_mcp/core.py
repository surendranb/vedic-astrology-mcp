# SPDX-License-Identifier: MIT
"""Vedic astrology (Jyotish / Parashari) core math (pure Python + Skyfield DE421)."""
from __future__ import annotations

import datetime as _dt
from typing import Any, Dict, List, Optional

from .ephemeris import (
    DISCLAIMER,
    NAKSHATRA_LORDS,
    NAKSHATRAS,
    SIGNS,
    VEDIC_SIGNS,
    compute_angles,
    compute_planets,
    nakshatra_info,
    parse_utc_datetime,
    sign_info,
)

# Vimshottari Dasha years (total = 120 years)
DASHA_YEARS: Dict[str, int] = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17,
}
DASHA_ORDER = ("Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury")

# Ashtakoota (36-point) lookup tables indexed by Nakshatra (0..26) / Rasi (0..11)
RASI_VARNA = (2, 1, 0, 3, 2, 1, 0, 3, 2, 1, 0, 3)  # Brahmin=3, Kshatriya=2, Vaishya=1, Shudra=0
RASI_VASHYA = (0, 0, 1, 2, 3, 1, 1, 4, 0, 2, 1, 2) # simplified 5-group class
RASI_LORD_IDX = (0, 1, 2, 3, 4, 2, 1, 0, 5, 6, 6, 5)  # Ma,Ve,Me,Mo,Su,Ju,Sa
NAK_GANA = (0, 1, 2, 1, 0, 1, 0, 0, 2, 2, 1, 1, 0, 2, 0, 2, 0, 2, 2, 1, 1, 0, 2, 2, 1, 1, 0)  # 0=Deva,1=Manushya,2=Rakshasa
NAK_NADI = (0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2, 2, 1, 0, 0, 1, 2)  # 0=Adi,1=Madhya,2=Antya


def varga_sign_index(sidereal_lon: float, division: int) -> int:
    """Compute divisional chart (Varga) sign index (0..11) for common Parashari divisions."""
    lon = sidereal_lon % 360.0
    sign_idx = int(lon // 30.0) % 12
    deg_in = lon % 30.0
    part = int(deg_in // (30.0 / division))

    if division == 1:
        return sign_idx
    if division == 2:  # Hora (D2)
        if sign_idx % 2 == 0:  # odd sign (0-indexed even: Aries=0)
            return 4 if deg_in < 15.0 else 3  # Leo / Cancer
        return 3 if deg_in < 15.0 else 4
    if division == 3:  # Drekkana (D3)
        return (sign_idx + part * 4) % 12
    if division == 7:  # Saptamsha (D7)
        start = sign_idx if sign_idx % 2 == 0 else (sign_idx + 6) % 12
        return (start + part) % 12
    if division == 9:  # Navamsha (D9)
        if sign_idx in (0, 4, 8):
            start = 0
        elif sign_idx in (1, 5, 9):
            start = 9
        elif sign_idx in (2, 6, 10):
            start = 6
        else:
            start = 3
        return (start + part) % 12
    if division == 10:  # Dashamsha (D10)
        start = sign_idx if sign_idx % 2 == 0 else (sign_idx + 8) % 12
        return (start + part) % 12
    if division == 12:  # Dwadashamsha (D12)
        return (sign_idx + part) % 12
    if division == 30:  # Trimshamsha (D30)
        if sign_idx % 2 == 0:
            for bound, tgt in ((5, 0), (10, 10), (18, 8), (25, 2), (30, 6)):
                if deg_in < bound:
                    return tgt
        else:
            for bound, tgt in ((5, 1), (12, 5), (20, 11), (25, 9), (30, 7)):
                if deg_in < bound:
                    return tgt
    return (sign_idx * division + part) % 12  # D60 fallback harmonic


def sky_today(ayanamsa: str = "lahiri") -> Dict[str, Any]:
    now = _dt.datetime.now(_dt.timezone.utc)
    return compute_planets(now, include_outer=False, ayanamsa_system=ayanamsa)


def natal_kundli(
    date: str,
    time: Optional[str] = None,
    timezone: str = "UTC",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    ayanamsa: str = "lahiri",
) -> Dict[str, Any]:
    """Compute Vedic D1 (Rasi) + D9 (Navamsha) chart with partial-input safety."""
    utc_dt, has_time = parse_utc_datetime(date, time, timezone)
    data = compute_planets(utc_dt, include_outer=False, ayanamsa_system=ayanamsa)

    lagna = None
    lagna_d9 = None
    lagna_sign_idx = None
    if has_time and lat is not None and lon is not None:
        ang = compute_angles(utc_dt, lat, lon)
        asc_sid = (ang["asc_tropical"] - data["ayanamsa_degrees"]) % 360.0
        lagna = sign_info(asc_sid)
        lagna_sign_idx = lagna["sign_index"]
        d9_idx = varga_sign_index(asc_sid, 9)
        lagna_d9 = {"sign_index": d9_idx, "sign": SIGNS[d9_idx], "vedic_sign": VEDIC_SIGNS[d9_idx]}

    # Check if Moon changes sign or nakshatra during the UTC day when time is omitted
    moon_boundary_warning = None
    if not has_time:
        d_start = utc_dt - _dt.timedelta(hours=12)
        d_end = utc_dt + _dt.timedelta(hours=12)
        p_s = compute_planets(d_start, include_outer=False, ayanamsa_system=ayanamsa)["positions"][1]
        p_e = compute_planets(d_end, include_outer=False, ayanamsa_system=ayanamsa)["positions"][1]
        if p_s["sidereal"]["sign"] != p_e["sidereal"]["sign"] or p_s["nakshatra"]["name"] != p_e["nakshatra"]["name"]:
            moon_boundary_warning = (
                f"Moon changes across this 24h window: {p_s['sidereal']['sign']}/{p_s['nakshatra']['name']} "
                f"→ {p_e['sidereal']['sign']}/{p_e['nakshatra']['name']}. Birth time is needed to pin the exact Moon sign/nakshatra."
            )

    rows = []
    for p in data["positions"]:
        sid_lon = p["sidereal"]["longitude"]
        d9_idx = varga_sign_index(sid_lon, 9)
        house = ((p["sidereal"]["sign_index"] - lagna_sign_idx) % 12) + 1 if lagna_sign_idx is not None else None
        rows.append({
            "body": p["body"],
            "d1_sign": p["sidereal"]["sign"],
            "vedic_sign": p["sidereal"]["vedic_sign"],
            "dms": p["sidereal"]["dms"],
            "house": house,
            "d9_sign": SIGNS[d9_idx],
            "nakshatra": p["nakshatra"]["name"],
            "pada": p["nakshatra"]["pada"],
            "nakshatra_lord": p["nakshatra"]["lord"],
            "retrograde": p["retrograde"],
        })

    return {
        "utc": data["utc"],
        "has_explicit_time": has_time,
        "ayanamsa_system": ayanamsa,
        "ayanamsa_dms": data["ayanamsa_dms"],
        "lagna": lagna,
        "lagna_d9": lagna_d9,
        "moon_boundary_warning": moon_boundary_warning,
        "rows": rows,
        "disclaimer": DISCLAIMER,
    }


def divisional_chart(
    date: str,
    chart: str = "D9",
    time: Optional[str] = None,
    timezone: str = "UTC",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    ayanamsa: str = "lahiri",
) -> Dict[str, Any]:
    div_map = {"D1": 1, "D2": 2, "D3": 3, "D7": 7, "D9": 9, "D10": 10, "D12": 12, "D30": 30, "D60": 60}
    key = (chart or "D9").strip().upper()
    if key not in div_map:
        return {"error": f"[INPUT_FIXABLE] Unknown divisional chart '{chart}'. Supported: {', '.join(div_map)}."}
    div = div_map[key]
    utc_dt, has_time = parse_utc_datetime(date, time, timezone)
    data = compute_planets(utc_dt, include_outer=False, ayanamsa_system=ayanamsa)
    lagna_div = None
    if has_time and lat is not None and lon is not None:
        ang = compute_angles(utc_dt, lat, lon)
        asc_sid = (ang["asc_tropical"] - data["ayanamsa_degrees"]) % 360.0
        idx = varga_sign_index(asc_sid, div)
        lagna_div = {"sign": SIGNS[idx], "vedic_sign": VEDIC_SIGNS[idx]}
    rows = []
    for p in data["positions"]:
        idx = varga_sign_index(p["sidereal"]["longitude"], div)
        rows.append({"body": p["body"], "d1_sign": p["sidereal"]["sign"], "varga_sign": SIGNS[idx], "vedic_sign": VEDIC_SIGNS[idx]})
    return {"chart": key, "utc": data["utc"], "lagna": lagna_div, "rows": rows, "disclaimer": DISCLAIMER}


def vimshottari_dasha(
    date: str,
    time: Optional[str] = None,
    timezone: str = "UTC",
    ayanamsa: str = "lahiri",
) -> Dict[str, Any]:
    """Compute full 120-year Vimshottari Mahadasha timeline plus active Antardasha."""
    utc_dt, has_time = parse_utc_datetime(date, time, timezone)
    data = compute_planets(utc_dt, include_outer=False, ayanamsa_system=ayanamsa)
    moon = data["positions"][1]
    nk = moon["nakshatra"]
    start_lord = nk["lord"]
    elapsed_frac = nk["progress"]
    rem_frac = 1.0 - elapsed_frac

    start_idx = DASHA_ORDER.index(start_lord)
    cursor = utc_dt
    timeline: List[Dict[str, Any]] = []
    now = _dt.datetime.now(_dt.timezone.utc)
    active_md = None
    active_ad = None

    for i in range(9):
        lord = DASHA_ORDER[(start_idx + i) % 9]
        full_yrs = DASHA_YEARS[lord]
        yrs = full_yrs * rem_frac if i == 0 else float(full_yrs)
        end_dt = cursor + _dt.timedelta(days=yrs * 365.2425)
        entry = {
            "lord": lord,
            "start": cursor.date().isoformat(),
            "end": end_dt.date().isoformat(),
            "years": round(yrs, 2),
        }
        timeline.append(entry)
        if cursor <= now < end_dt:
            active_md = entry
            # Compute Antardashas within this Mahadasha (from theoretical full start)
            full_start = end_dt - _dt.timedelta(days=full_yrs * 365.2425)
            ad_cursor = full_start
            for j in range(9):
                ad_lord = DASHA_ORDER[(DASHA_ORDER.index(lord) + j) % 9]
                ad_days = (full_yrs * DASHA_YEARS[ad_lord] / 120.0) * 365.2425
                ad_end = ad_cursor + _dt.timedelta(days=ad_days)
                if ad_cursor <= now < ad_end:
                    active_ad = {"lord": ad_lord, "start": ad_cursor.date().isoformat(), "end": ad_end.date().isoformat()}
                    break
                ad_cursor = ad_end
        cursor = end_dt

    return {
        "birth_utc": data["utc"],
        "has_explicit_time": has_time,
        "moon_nakshatra": f"{nk['name']} (Pada {nk['pada']})",
        "starting_lord": start_lord,
        "remaining_fraction_pct": round(rem_frac * 100.0, 1),
        "active_mahadasha": active_md,
        "active_antardasha": active_ad,
        "timeline": timeline,
        "disclaimer": DISCLAIMER,
    }


def ashtakoota_match(
    date1: str,
    date2: str,
    time1: Optional[str] = None,
    time2: Optional[str] = None,
    timezone1: str = "UTC",
    timezone2: str = "UTC",
) -> Dict[str, Any]:
    """Simplified classical Ashtakoota (36-point Guna Milan) breakdown from both Moon positions."""
    u1, _ = parse_utc_datetime(date1, time1, timezone1)
    u2, _ = parse_utc_datetime(date2, time2, timezone2)
    m1 = compute_planets(u1, include_outer=False)["positions"][1]
    m2 = compute_planets(u2, include_outer=False)["positions"][1]
    n1, n2 = m1["nakshatra"]["index"] - 1, m2["nakshatra"]["index"] - 1
    r1, r2 = m1["sidereal"]["sign_index"], m2["sidereal"]["sign_index"]

    varna = 1 if RASI_VARNA[r1] >= RASI_VARNA[r2] else 0
    vashya = 2 if RASI_VASHYA[r1] == RASI_VASHYA[r2] else 1
    tara_diff = ((n2 - n1) % 27) % 9
    tara = 3 if tara_diff in (1, 3, 5, 7, 8) else 1.5
    yoni = 4 if n1 == n2 else (2 if abs(n1 - n2) % 2 == 0 else 3)
    graha = 5 if RASI_LORD_IDX[r1] == RASI_LORD_IDX[r2] else (4 if abs(RASI_LORD_IDX[r1] - RASI_LORD_IDX[r2]) in (1, 3) else 2)
    g1, g2 = NAK_GANA[n1], NAK_GANA[n2]
    gana = 6 if g1 == g2 else (5 if {g1, g2} == {0, 1} else 0)
    bh_diff = ((r2 - r1) % 12) + 1
    bhakoot = 0 if bh_diff in (2, 12, 6, 8, 5, 9) else 7
    nadi = 0 if NAK_NADI[n1] == NAK_NADI[n2] else 8

    kootas = [
        {"name": "Varna", "score": varna, "max": 1},
        {"name": "Vashya", "score": vashya, "max": 2},
        {"name": "Tara", "score": tara, "max": 3},
        {"name": "Yoni", "score": yoni, "max": 4},
        {"name": "Graha Maitri", "score": graha, "max": 5},
        {"name": "Gana", "score": gana, "max": 6},
        {"name": "Bhakoot", "score": bhakoot, "max": 7},
        {"name": "Nadi", "score": nadi, "max": 8},
    ]
    total = round(sum(k["score"] for k in kootas), 1)
    return {
        "person_1_moon": f"{m1['sidereal']['sign']} / {m1['nakshatra']['name']}",
        "person_2_moon": f"{m2['sidereal']['sign']} / {m2['nakshatra']['name']}",
        "kootas": kootas,
        "total": total,
        "max_total": 36,
        "note": "Educational summary (Varna/Vashya/Tara/Yoni/Graha Maitri use standard simplified rules; verify classical nuances with a traditional panchangam).",
        "disclaimer": DISCLAIMER,
    }


def detect_doshas(
    date: str,
    time: Optional[str] = None,
    timezone: str = "UTC",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> Dict[str, Any]:
    """Rule-traced educational check for Manglik (Kuja) and Kaal Sarp configurations."""
    chart = natal_kundli(date, time, timezone, lat, lon)
    by_body = {r["body"]: r for r in chart["rows"]}
    mars_h = by_body["Mars"]["house"]
    manglik = None
    if mars_h is not None:
        manglik = {
            "mars_house": mars_h,
            "rule_matched": mars_h in (1, 2, 4, 7, 8, 12),
            "note": "Traditional check marks Mars in houses 1, 2, 4, 7, 8, or 12 from Lagna (many traditions apply exceptions/cancellations).",
        }
    rahu_lon = by_body["Rahu"]
    ketu_lon = by_body["Ketu"]
    # Use raw longitudes from compute_planets
    utc_dt, _ = parse_utc_datetime(date, time, timezone)
    raw = compute_planets(utc_dt, include_outer=False)["positions"]
    rmap = {p["body"]: p["sidereal"]["longitude"] for p in raw}
    r_lon, k_lon = rmap["Rahu"], rmap["Ketu"]
    arc1 = [((rmap[b] - r_lon) % 360.0) < 180.0 for b in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn")]
    kaal_sarp = all(arc1) or (not any(arc1))
    return {
        "has_lagna": mars_h is not None,
        "manglik_kuja": manglik,
        "kaal_sarp": {
            "rule_matched": kaal_sarp,
            "planets_between_rahu_ketu_side_a": sum(arc1),
            "note": "Checks whether all 7 classical grahas lie on one 180° arc between mean Rahu and Ketu.",
        },
        "disclaimer": DISCLAIMER,
    }
