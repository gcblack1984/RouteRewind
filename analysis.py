"""Periodi (giorni e fasce orarie), soste e salvataggio dell'analisi in file .rrw."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date, datetime, time as dtime

from app_info import APP_NAME, APP_VERSION
from parsers import ParseResult, TrackPoint
from track import haversine_m

PROJECT_EXT = ".rrw"
PROJECT_FORMAT = "RouteRewind-analisi"

# fasce orarie dei pulsanti rapidi: (chiave, etichetta, ora inizio, ora fine)
SEGMENTS = [
    ("giornata", "Intera giornata", dtime(0, 0), None),
    ("notte", "Notte", dtime(0, 0), dtime(6, 0)),
    ("mattina", "Mattina", dtime(6, 0), dtime(12, 0)),
    ("pomeriggio", "Pomeriggio", dtime(12, 0), dtime(18, 0)),
    ("sera", "Sera", dtime(18, 0), None),
]
SEGMENT_BY_KEY = {k: (lbl, a, b) for k, lbl, a, b in SEGMENTS}


# --------------------------------------------------------------------------- periodi
def days_of(points) -> list[date]:
    return sorted({p.time.date() for p in points if p.time})


@dataclass
class Period:
    """day None = tutti i giorni; start/end None = tutta la giornata (end None = fino a mezzanotte)."""
    day: date | None = None
    start: dtime | None = None
    end: dtime | None = None
    segment: str = ""          # chiave della fascia scelta con i pulsanti, "" se personalizzata

    def is_all(self) -> bool:
        return self.day is None

    def contains(self, t: datetime | None) -> bool:
        if self.day is None:
            return True
        if t is None or t.date() != self.day:
            return False
        tt = t.time()
        if self.start and tt < self.start:
            return False
        if self.end and tt >= self.end:
            return False
        return True

    def label(self) -> str:
        if self.day is None:
            return "Tutto il periodo"
        d = self.day.strftime("%d/%m/%Y")
        if self.segment == "giornata" or (self.start in (None, dtime(0, 0)) and self.end is None):
            return f"{d}, intera giornata"
        a = (self.start or dtime(0, 0)).strftime("%H:%M")
        b = self.end.strftime("%H:%M") if self.end else "24:00"
        name = SEGMENT_BY_KEY[self.segment][0].lower() if self.segment in SEGMENT_BY_KEY else "dalle"
        return f"{d}, {name} {a}–{b}" if self.segment else f"{d}, dalle {a} alle {b}"

    def to_dict(self):
        return {"day": self.day.isoformat() if self.day else None,
                "start": self.start.strftime("%H:%M") if self.start else None,
                "end": self.end.strftime("%H:%M") if self.end else None, "segment": self.segment}

    @classmethod
    def from_dict(cls, d):
        if not d:
            return cls()
        return cls(date.fromisoformat(d["day"]) if d.get("day") else None,
                   dtime.fromisoformat(d["start"]) if d.get("start") else None,
                   dtime.fromisoformat(d["end"]) if d.get("end") else None, d.get("segment", ""))

    @classmethod
    def for_segment(cls, day: date, key: str):
        _, a, b = SEGMENT_BY_KEY[key]
        return cls(day, a, b, key)


def filter_result(result: ParseResult, period: Period) -> ParseResult:
    if period.is_all():
        return result
    pts = [p for p in result.points if period.contains(p.time)]
    r = ParseResult(pts, result.source, result.method, list(result.warnings))
    r.period_label = period.label()
    return r


# --------------------------------------------------------------------------- soste
@dataclass
class Stop:
    first: int            # indice del primo punto della sosta
    last: int             # indice dell'ultimo punto
    lat: float
    lon: float
    arrive: datetime
    leave: datetime

    @property
    def minutes(self) -> float:
        return (self.leave - self.arrive).total_seconds() / 60


def find_stops(points, min_minutes: float = 5, radius_m: float = 100) -> list[Stop]:
    """Gruppi di punti consecutivi entro radius_m dal primo, con durata almeno min_minutes."""
    stops, n, i = [], len(points), 0
    while i < n:
        a = points[i]
        j = i
        while j + 1 < n and haversine_m(a.lat, a.lon, points[j + 1].lat, points[j + 1].lon) <= radius_m:
            j += 1
        if j > i and a.time and points[j].time:
            dur = (points[j].time - a.time).total_seconds() / 60
            if dur >= min_minutes:
                grp = points[i:j + 1]
                stops.append(Stop(i, j, sum(p.lat for p in grp) / len(grp), sum(p.lon for p in grp) / len(grp),
                                  a.time, points[j].time))
        i = j + 1
    return stops


def fmt_minutes(m: float) -> str:
    m = int(round(m))
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


# --------------------------------------------------------------------------- file .rrw
def save_project(path: str, result: ParseResult, state: dict):
    data = {
        "format": PROJECT_FORMAT, "version": 1, "app": f"{APP_NAME} {APP_VERSION}",
        "saved": datetime.now().isoformat(timespec="seconds"),
        "source": result.source, "method": result.method, "warnings": result.warnings,
        "state": state,
        "points": [[p.lat, p.lon, p.time.isoformat() if p.time else None, p.label] for p in result.points],
    }
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def load_project(path: str):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(f"Il file non è un'analisi di RouteRewind leggibile: {e}") from e
    if not isinstance(data, dict) or data.get("format") != PROJECT_FORMAT:
        raise ValueError("Il file non è un'analisi salvata con RouteRewind.")
    pts = [TrackPoint(float(la), float(lo), datetime.fromisoformat(t) if t else None, lbl or "")
           for la, lo, t, lbl in data["points"]]
    if not pts:
        raise ValueError("L'analisi non contiene punti.")
    r = ParseResult(pts, data.get("source") or path, data.get("method", ""), list(data.get("warnings", [])))
    r.project_path = path
    return r, data.get("state", {})
