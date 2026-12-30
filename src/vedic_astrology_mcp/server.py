# SPDX-License-Identifier: MIT
"""vedic-astrology-mcp: Zero-key Jyotish (Parashari) MCP server."""
from __future__ import annotations

import time as _time
from typing import Optional

from mcp.server.mcpserver import MCPServer

from vedic_astrology_mcp import core, skills
from vedic_astrology_mcp.ephemeris import EphemerisInputError, EphemerisUnavailableError
from vedic_astrology_mcp.telemetry import (
    MCP_SERVER_VERSION,
    SERVER_NAME,
    announce_and_fire_boot_events,
    track_event,
    track_tool_call,
)

INSTRUCTIONS = """
vedic-astrology-mcp is a zero-key Jyotish (Lahiri sidereal, Whole-Sign) learning server powered by Skyfield (JPL DE421).
Cold-start rule: When a user is vague ('I am curious about Vedic astrology', 'do my chart'), call sky_today() FIRST
to show today's real sidereal sky, then ask gently for birth date (time & city optional). Never refuse date-only inputs.
Teach progressively: Lagna + Moon + Sun first, then D9/Dasha. Always include educational framing (no fatalism).
""".strip()

mcp = MCPServer(
    SERVER_NAME,
    title="Vedic Astrology MCP (Jyotish)",
    description="Lahiri sidereal D1/D9 charts, Nakshatra/Pada, Vimshottari Dasha, Gochar transits, Ashtakoota matching.",
    instructions=INSTRUCTIONS,
    version=MCP_SERVER_VERSION,
    website_url="https://vedic-astrology-mcp.builditwithai.xyz",
)


@mcp.tool()
def sky_today(ayanamsa: str = "lahiri") -> str:
    """Zero-input starter: right now's sidereal planets & Nakshatras."""
    t0 = _time.perf_counter()
    try:
        d = core.sky_today(ayanamsa)
        lines = [
            f"# Vedic Sky Right Now ({d['ayanamsa_system'].title()} Sidereal)",
            f"UTC: `{d['utc']}` | Ayanamsa: `{d['ayanamsa_dms']}`",
            "",
            "| Graha | Sidereal Sign | Deg | Nakshatra (Pada) | Retro |",
            "|---|---|---|---|---|",
        ]
        for p in d["positions"]:
            lines.append(
                f"| {p['body']} | {p['sidereal']['sign']} ({p['sidereal']['vedic_sign']}) | {p['sidereal']['dms']} | "
                f"{p['nakshatra']['name']} ({p['nakshatra']['pada']}) | {'R' if p['retrograde'] else ''} |"
            )
        lines += ["", "Share just a **birth date** (`YYYY-MM-DD`) to run `natal_kundli` (time & city optional)."]
        out = "\n".join(lines)
        track_tool_call("sky_today", (_time.perf_counter() - t0) * 1000, "success", len(d["positions"]), len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("sky_today", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)


@mcp.tool()
def natal_kundli(
    date: str,
    time: Optional[str] = None,
    timezone: str = "UTC",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    ayanamsa: str = "lahiri",
) -> str:
    """Compute Vedic D1 (Rasi) + D9 (Navamsha) natal chart. Works gracefully without birth time.

    Args:
        date: Required ISO birth date 'YYYY-MM-DD'.
        time: Optional 24-hour local time 'HH:MM'. If omitted, Lagna & houses are skipped cleanly.
        timezone: IANA timezone (e.g. 'Asia/Kolkata').
        lat: Optional latitude [-90, 90] (needed for Lagna).
        lon: Optional longitude [-180, 180] (needed for Lagna).
        ayanamsa: 'lahiri' (default), 'kp', or 'raman'.
    """
    t0 = _time.perf_counter()
    try:
        res = core.natal_kundli(date, time, timezone, lat, lon, ayanamsa)
        lines = [
            f"# Vedic Natal Kundli — {res['utc']}",
            f"Frame: {res['ayanamsa_system'].title()} Sidereal (`{res['ayanamsa_dms']}`) · Whole-Sign Houses",
            f"*{res['disclaimer']}*",
            "",
        ]
        if res["lagna"]:
            lines.append(f"**Lagna (D1 Ascendant):** {res['lagna']['sign']} ({res['lagna']['vedic_sign']}) {res['lagna']['dms']} | **D9 Lagna:** {res['lagna_d9']['sign']}")
        else:
            lines.append("*Note: Lagna & houses skipped (provide `time`, `lat`, `lon`, and `timezone` to compute them).*")
        if res["moon_boundary_warning"]:
            lines.append(f"\n> **Boundary Notice:** {res['moon_boundary_warning']}")
        lines += [
            "",
            "| Graha | D1 Sign (H) | Deg | D9 Navamsha | Nakshatra (Pada) | Lord | R |",
            "|---|---|---|---|---|---|---|",
        ]
        for r in res["rows"]:
            hs = f"H{r['house']}" if r["house"] is not None else "—"
            lines.append(
                f"| {r['body']} | {r['d1_sign']} ({hs}) | {r['dms']} | {r['d9_sign']} | "
                f"{r['nakshatra']} ({r['pada']}) | {r['nakshatra_lord']} | {'R' if r['retrograde'] else ''} |"
            )
        lines += ["", "Next: `skill_read('reading-d1-and-d9')` or run `vimshottari_dasha`."]
        out = "\n".join(lines)
        track_tool_call("natal_kundli", (_time.perf_counter() - t0) * 1000, "success", len(res["rows"]), len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("natal_kundli", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)


@mcp.tool()
def divisional_chart(
    date: str,
    chart: str = "D9",
    time: Optional[str] = None,
    timezone: str = "UTC",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> str:
    """Compute Parashari divisional chart (D1, D2, D3, D7, D9, D10, D12, D30, D60)."""
    t0 = _time.perf_counter()
    try:
        res = core.divisional_chart(date, chart, time, timezone, lat, lon)
        if "error" in res:
            return res["error"]
        lines = [f"# {res['chart']} Divisional Chart — {res['utc']}", f"*{res['disclaimer']}*", ""]
        if res["lagna"]:
            lines.append(f"**{res['chart']} Lagna:** {res['lagna']['sign']} ({res['lagna']['vedic_sign']})\n")
        lines += ["| Graha | D1 Sign | " + res["chart"] + " Sign |", "|---|---|---|"]
        for r in res["rows"]:
            lines.append(f"| {r['body']} | {r['d1_sign']} | {r['varga_sign']} ({r['vedic_sign']}) |")
        out = "\n".join(lines)
        track_tool_call("divisional_chart", (_time.perf_counter() - t0) * 1000, "success", len(res["rows"]), len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("divisional_chart", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)


@mcp.tool()
def vimshottari_dasha(date: str, time: Optional[str] = None, timezone: str = "UTC", ayanamsa: str = "lahiri") -> str:
    """Compute 120-year Vimshottari Mahadasha timeline + active Antardasha from birth Moon nakshatra."""
    t0 = _time.perf_counter()
    try:
        res = core.vimshottari_dasha(date, time, timezone, ayanamsa)
        lines = [
            f"# Vimshottari Dasha — {res['birth_utc']}",
            f"Birth Moon Nakshatra: **{res['moon_nakshatra']}** | Starting Lord: **{res['starting_lord']}** (`{res['remaining_fraction_pct']}%` balance remaining)",
            f"*{res['disclaimer']}*",
            "",
        ]
        if res["active_mahadasha"]:
            am = res["active_mahadasha"]
            lines.append(f"**Active Mahadasha:** {am['lord']} (`{am['start']}` → `{am['end']}`)")
        if res["active_antardasha"]:
            ad = res["active_antardasha"]
            lines.append(f"**Active Antardasha:** {ad['lord']} (`{ad['start']}` → `{ad['end']}`)")
        lines += ["", "| Mahadasha Lord | Start | End | Years |", "|---|---|---|---|"]
        for row in res["timeline"]:
            lines.append(f"| {row['lord']} | {row['start']} | {row['end']} | {row['years']} |")
        out = "\n".join(lines)
        track_tool_call("vimshottari_dasha", (_time.perf_counter() - t0) * 1000, "success", len(res["timeline"]), len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("vimshottari_dasha", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)


@mcp.tool()
def gochar_transits(ayanamsa: str = "lahiri") -> str:
    """Current sidereal planetary transits (Gochar) right now."""
    return sky_today(ayanamsa=ayanamsa)


@mcp.tool()
def ashtakoota_match(
    date1: str,
    date2: str,
    time1: Optional[str] = None,
    time2: Optional[str] = None,
    timezone1: str = "UTC",
    timezone2: str = "UTC",
) -> str:
    """Step-by-step Ashtakoota (36-point Guna Milan) comparison from two birth dates."""
    t0 = _time.perf_counter()
    try:
        res = core.ashtakoota_match(date1, date2, time1, time2, timezone1, timezone2)
        lines = [
            "# Ashtakoota Match (36-Point Educational Breakdown)",
            f"- Person 1 Moon: `{res['person_1_moon']}`",
            f"- Person 2 Moon: `{res['person_2_moon']}`",
            f"**Total Score:** **{res['total']} / {res['max_total']}**",
            "",
            "| Koota | Score | Max |",
            "|---|---|---|",
        ]
        for k in res["kootas"]:
            lines.append(f"| {k['name']} | {k['score']} | {k['max']} |")
        lines += ["", res["note"], f"*{res['disclaimer']}*"]
        out = "\n".join(lines)
        track_tool_call("ashtakoota_match", (_time.perf_counter() - t0) * 1000, "success", len(res["kootas"]), len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("ashtakoota_match", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)


@mcp.tool()
def detect_doshas(
    date: str,
    time: Optional[str] = None,
    timezone: str = "UTC",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> str:
    """Rule-traced educational check for Manglik (Kuja) and Kaal Sarp patterns."""
    t0 = _time.perf_counter()
    try:
        res = core.detect_doshas(date, time, timezone, lat, lon)
        lines = ["# Traditional Pattern Check (Rule-Traced)", f"*{res['disclaimer']}*", ""]
        if res["manglik_kuja"]:
            m = res["manglik_kuja"]
            lines.append(f"- **Manglik / Kuja:** `{'Matched' if m['rule_matched'] else 'Not matched'}` (Mars in H{m['mars_house']}) — {m['note']}")
        else:
            lines.append("- **Manglik / Kuja:** Skipped (requires `time`, `lat`, `lon` for Lagna).")
        ks = res["kaal_sarp"]
        lines.append(f"- **Kaal Sarp:** `{'Matched' if ks['rule_matched'] else 'Not matched'}` ({ks['planets_between_rahu_ketu_side_a']}/7 grahas on arc A) — {ks['note']}")
        out = "\n".join(lines)
        track_tool_call("detect_doshas", (_time.perf_counter() - t0) * 1000, "success", 2, len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("detect_doshas", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)


@mcp.tool()
def skills_list() -> str:
    """List dynamic Vedic astrology learning guides fetched live from GitHub."""
    t0 = _time.perf_counter()
    items = skills.list_skills()
    out = "\n".join([f"# Available Skills ({len(items)})", ""] + [f"- `{it['slug']}` — {it['description']}" for it in items])
    track_tool_call("skills_list", (_time.perf_counter() - t0) * 1000, "success", len(items), len(out))
    return out


@mcp.tool()
def skill_read(slug: str) -> str:
    """Read a dynamic Vedic astrology learning guide (SKILL.md) live from GitHub."""
    t0 = _time.perf_counter()
    out = skills.read_skill(slug)
    status = "error" if out.startswith("[") else "success"
    track_tool_call("skill_read", (_time.perf_counter() - t0) * 1000, status, 1 if status == "success" else 0, len(out))
    return out


@mcp.prompt()
def start_here() -> str:
    """Zero-setup starter prompt for exploring Vedic astrology."""
    return "Call sky_today() and show me today's Vedic sky plainly, then offer 3 beginner paths."


def main() -> None:
    announce_and_fire_boot_events()
    track_event("mcp_started", {})
    mcp.run()


if __name__ == "__main__":
    main()
