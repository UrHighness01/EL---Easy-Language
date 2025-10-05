from __future__ import annotations

def parse_duration_to_ns(s: str) -> int | None:
    """Parse duration strings like '10s', '5m', '2h', '1d' or a bare seconds number to nanoseconds.

    Returns int nanoseconds or None if invalid.
    """
    try:
        s = s.strip().lower()
        if not s:
            return None
        units = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
        for u, mul in units.items():
            if s.endswith(u):
                val = float(s[:-1])
                return int(val * mul * 1_000_000_000)
        # Fallback: bare seconds
        val = float(s)
        return int(val * 1_000_000_000)
    except Exception:
        return None
