import os
import sys
from datetime import date, datetime, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from analysis import Period, days_of, filter_result, find_stops, load_project, save_project  # noqa: E402
from parsers import ParseResult, TrackPoint, load_track  # noqa: E402
from report import build_report_html  # noqa: E402

EX = os.path.join(ROOT, "examples")


def test_stops_in_demo():
    r = load_track(os.path.join(EX, "Esempio_gita_Puglia.xlsx"))
    stops = find_stops(r.points, 5, 100)
    # Polignano 45 (ultimo campione a 40), Monopoli 30, Castellana 60, Alberobello 90, Locorotondo 30, Cisternino 30
    assert [round(s.minutes) for s in stops] == [40, 30, 60, 90, 30, 30]
    assert all(r.points[s.first].time == s.arrive for s in stops)
    assert find_stops(r.points, 61, 100) and len(find_stops(r.points, 61, 100)) == 1


def test_short_pause_is_not_a_stop():
    t0 = datetime(2026, 1, 1, 10, 0)
    pts = [TrackPoint(41.0, 16.0, t0), TrackPoint(41.0001, 16.0, t0.replace(minute=4)),
           TrackPoint(41.1, 16.1, t0.replace(minute=20))]
    assert find_stops(pts, 5, 100) == []


def test_periods_two_days():
    r = load_track(os.path.join(EX, "Esempio_due_giorni_Puglia.xlsx"))
    days = days_of(r.points)
    assert days == [date(2026, 11, 14), date(2026, 11, 15)]
    whole = filter_result(r, Period())
    assert len(whole.points) == len(r.points)
    d2 = filter_result(r, Period.for_segment(days[1], "giornata"))
    assert d2.points and all(p.time.date() == days[1] for p in d2.points)
    sera = filter_result(r, Period.for_segment(days[1], "sera"))
    assert sera.points and all(p.time.time() >= time(18) for p in sera.points)
    assert not filter_result(r, Period.for_segment(days[0], "sera")).points
    custom = Period(days[0], time(10, 0), time(11, 0))
    assert all(time(10) <= p.time.time() < time(11) for p in filter_result(r, custom).points)
    assert "sera" in Period.for_segment(days[1], "sera").label()


def test_project_roundtrip(tmp_path):
    r = load_track(os.path.join(EX, "Esempio_due_giorni_Puglia.xlsx"))
    state = {"period": Period.for_segment(date(2026, 11, 15), "mattina").to_dict(), "pos": 12.5, "mode": 1,
             "speed": 6, "follow": False}
    p = str(tmp_path / "analisi.rrw")
    save_project(p, r, state)
    r2, st2 = load_project(p)
    assert len(r2.points) == len(r.points)
    assert r2.points[5].time == r.points[5].time and abs(r2.points[5].lat - r.points[5].lat) < 1e-12
    assert st2 == state
    assert Period.from_dict(st2["period"]).segment == "mattina"


def test_report_lists_stops():
    r = load_track(os.path.join(EX, "Esempio_gita_Puglia.xlsx"))
    h = build_report_html(r)
    assert "Soste oltre 5 minuti" in h and h.count("class='stop'") > 10


def test_bad_project(tmp_path):
    p = tmp_path / "x.rrw"
    p.write_text("{}")
    try:
        load_project(str(p))
        assert False
    except ValueError:
        pass
