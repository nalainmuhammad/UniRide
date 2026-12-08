"""Authoritative parser for docs/UET_Lahore_Route_Schedule_Source.md (Route-1..22 excluding Route-2A)."""
from dataclasses import dataclass, field
from datetime import time
from pathlib import Path
import re


APPROVED_ROUTE_CODES = [f"Route-{i}" for i in range(1, 23)]


@dataclass(frozen=True)
class SourceStopRow:
    sequence_order: int
    raw_name: str
    time_raw: str
    parsed_time: time | None
    interval_raw: str
    parsed_interval_minutes: int | None


@dataclass(frozen=True)
class SourceRouteData:
    code: str
    sort_order: int
    morning_total_raw: str
    afternoon_total_raw: str
    morning_stops: list[SourceStopRow] = field(default_factory=list)
    afternoon_stops: list[SourceStopRow] = field(default_factory=list)


def parse_clock_time(raw: str, is_afternoon: bool) -> time | None:
    """
    Parse clock strings like '6:55' or '4:15' strictly.
    Afternoon UET departures/arrivals (4:15..5:20) correspond to 16:15..17:20 (PM).
    Returns None for blank or non-time strings without inventing values.
    """
    s = (raw or "").strip()
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", s)
    if not m:
        return None
    hour, minute = int(m.group(1)), int(m.group(2))
    if not (0 <= minute <= 59):
        return None
    if is_afternoon and 1 <= hour <= 7:
        hour += 12
    if not (0 <= hour <= 23):
        return None
    return time(hour, minute)


def parse_interval_minutes(raw: str) -> int | None:
    """
    Parse H:MM duration intervals like '0:02' -> 2 or '0:36' -> 36 literally.
    Returns None for blank or unparseable entries without recalculating.
    """
    s = (raw or "").strip()
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", s)
    if not m:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


def parse_uet_route_markdown(source_path: str | Path) -> list[SourceRouteData]:
    """
    Parse docs/UET_Lahore_Route_Schedule_Source.md verbatim for Route-1 through Route-22.
    Strictly excludes Route-2A and preserves exact spellings, blanks, Urdu labels,
    wrapped cells, repeated stops, and published timings/intervals/totals.
    """
    text = Path(source_path).read_text(encoding="utf-8")
    block_match = re.search(r"```text\r?\n(.*?)\r?\n```", text, re.S)
    if not block_match:
        raise ValueError("Could not locate verbatim ```text route block in UET source document.")

    blocks: dict[str, list[str]] = {}
    current_code: str | None = None
    for raw_line in block_match.group(1).splitlines():
        stripped = raw_line.strip()
        if re.fullmatch(r"Route-\d+[A-Z]?", stripped):
            current_code = stripped
            blocks[current_code] = []
        elif current_code is not None:
            blocks[current_code].append(raw_line)

    routes: list[SourceRouteData] = []
    for idx, code in enumerate(APPROVED_ROUTE_CODES, start=1):
        if code not in blocks:
            raise ValueError(f"Expected route block '{code}' not found in UET source document.")
        raw_lines = blocks[code]
        rows_6: list[list[str]] = []
        cursor = 0
        while cursor < len(raw_lines):
            line = raw_lines[cursor]
            if not line.strip() or line.startswith("Bus Stop\t"):
                cursor += 1
                continue
            cols = line.split("\t")
            # Rejoin HTML table cell wraps faithfully without altering wording or punctuation
            if len(cols) == 1 and cursor + 1 < len(raw_lines):
                nxt = raw_lines[cursor + 1].split("\t")
                if len(nxt) == 6:
                    nxt[0] = cols[0] + "\n" + nxt[0]
                    cols = nxt
                    cursor += 1
            elif len(cols) == 4 and cursor + 1 < len(raw_lines):
                nxt = raw_lines[cursor + 1].split("\t")
                if len(nxt) == 3:
                    cols = [cols[0], cols[1], cols[2], cols[3] + "\n" + nxt[0], nxt[1], nxt[2]]
                    cursor += 1
            if len(cols) != 6:
                raise ValueError(f"Unexpected column structure in {code}: {cols!r}")
            rows_6.append(cols)
            cursor += 1

        morning_stops: list[SourceStopRow] = []
        afternoon_stops: list[SourceStopRow] = []
        morning_total_raw = ""
        afternoon_total_raw = ""

        for cols in rows_6:
            c0, c1, c2, c3, c4, c5 = [c.strip("\r") for c in cols]
            c0s, c1s, c2s, c3s, c4s, c5s = [x.strip() for x in (c0, c1, c2, c3, c4, c5)]
            if c0s == "Total" or (c0s == "" and c1s == "" and c3s == "" and c4s == ""):
                morning_total_raw = c2s
                afternoon_total_raw = c5s
                continue

            m_name = "" if c0s == "" else c0
            a_name = "" if c3s == "" else c3

            morning_stops.append(
                SourceStopRow(
                    sequence_order=len(morning_stops) + 1,
                    raw_name=m_name,
                    time_raw=c1s,
                    parsed_time=parse_clock_time(c1s, is_afternoon=False),
                    interval_raw=c2s,
                    parsed_interval_minutes=parse_interval_minutes(c2s),
                )
            )
            afternoon_stops.append(
                SourceStopRow(
                    sequence_order=len(afternoon_stops) + 1,
                    raw_name=a_name,
                    time_raw=c4s,
                    parsed_time=parse_clock_time(c4s, is_afternoon=True),
                    interval_raw=c5s,
                    parsed_interval_minutes=parse_interval_minutes(c5s),
                )
            )

        routes.append(
            SourceRouteData(
                code=code,
                sort_order=idx,
                morning_total_raw=morning_total_raw,
                afternoon_total_raw=afternoon_total_raw,
                morning_stops=morning_stops,
                afternoon_stops=afternoon_stops,
            )
        )

    return routes

