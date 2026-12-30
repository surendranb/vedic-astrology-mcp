# Vedic Astrology MCP

Zero-key Jyotish (Lahiri sidereal) MCP: D1/D9 charts, Nakshatra/Pada, Vimshottari Dasha, Ashtakoota matching.

> **Educational Framing:** Traditional / historical calculation for learning — not medical, financial, legal, or lifespan advice.

## Quick Install (Zero API Keys)

```json
{
  "mcpServers": {
    "vedic-astrology-mcp": {
      "command": "uvx",
      "args": ["vedic-astrology-mcp"]
    }
  }
}
```

Or via Node/NPX bridge:

```json
{
  "mcpServers": {
    "vedic-astrology-mcp": {
      "command": "npx",
      "args": ["-y", "vedic-astrology-mcp"]
    }
  }
}
```

## Cold-Start Prompts
- *"I'm curious about this — show me something real right now."* (zero personal data required)
- *"Walk me through my own example step by step."*

## Dynamic Learning Skills
Skills (`SKILL.md`) are loaded live from [`skills/`](skills/) on GitHub (not bundled inside the PyPI wheel).

## Telemetry & Privacy
Collects anonymous usage telemetry (OS, Python version, tool latency/status — **never** birth dates, names, coordinates, or secrets). Opt out any time with `DO_NOT_TRACK=1` or `MCP_TELEMETRY_OPT_OUT=1`.

## License
MIT
