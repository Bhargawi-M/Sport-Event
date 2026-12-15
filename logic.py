"""All the 'thinking' of the site: sport rules, live status, live score, points table, top scorers."""
from collections import defaultdict
from datetime import datetime
import clock
from db import query

FMT = "%Y-%m-%d %H:%M"

# unit = what is scored, size = players per team, chunk = how many points one score is worth,
# track = whether we keep per-player scoring stats
SPORTS = {
    "Handball":   {"unit": "goals",  "size": 16, "chunk": [1],       "track": True,
                   "positions": ["Goalkeeper", "Left Wing", "Left Back", "Centre Back", "Right Back", "Right Wing", "Pivot"]},
    "Football":   {"unit": "goals",  "size": 16, "chunk": [1],       "track": True,
                   "positions": ["Goalkeeper", "Defender", "Midfielder", "Forward"]},
    "Basketball": {"unit": "points", "size": 12, "chunk": [2, 2, 3, 1], "track": True,
                   "positions": ["Point Guard", "Shooting Guard", "Small Forward", "Power Forward", "Center"]},
    "Throwball":  {"unit": "points", "size": 12, "chunk": [1, 1, 2], "track": True,
                   "positions": ["Server", "Setter", "Attacker", "Blocker", "Libero"]},
    "Kabaddi":    {"unit": "points", "size": 12, "chunk": [1, 2, 3], "track": True,
                   "positions": ["Raider", "Defender", "All-rounder", "Corner", "Cover"]},
    "Volleyball": {"unit": "sets",   "size": 12, "chunk": [1],       "track": False,
                   "positions": ["Setter", "Outside Hitter", "Middle Blocker", "Opposite", "Libero"]},
}

ICONS = {"Handball": "🤾", "Football": "⚽", "Basketball": "🏀", "Throwball": "🏐", "Kabaddi": "🤼", "Volleyball": "🏐"}

def parse(text):
    return datetime.strptime(text, FMT)

def enrich(e, now):
    """Add status, live score, countdown, nice dates to one event (a dict)."""
    start, end = parse(e["start_time"]), parse(e["end_time"])
    cfg = SPORTS[e["sport"]]
    e["title"] = f"{e['category']}'s {e['sport']}"
    e["unit"], e["track"], e["icon"] = cfg["unit"], cfg["track"], ICONS[e["sport"]]
    e["start_date"] = start.strftime("%d/%m/%Y")
    e["start_clock"] = start.strftime("%I:%M %p").lstrip("0")
    e["end_clock"] = end.strftime("%I:%M %p").lstrip("0")

    if now < start:
        e["status"], frac, e["countdown"] = "upcoming", 0, int((start - now).total_seconds())
    elif now < end:
        e["status"], frac, e["countdown"] = "ongoing", (now - start) / (end - start), int((end - now).total_seconds())
    else:
        e["status"], frac, e["countdown"] = "past", 1, 0
    e["progress"] = int(frac * 100)

    # live score: the final score is revealed gradually while the match is running
    if e["status"] == "upcoming" or e["score_a"] is None:
        e["shown_a"] = e["shown_b"] = None
    else:
        e["shown_a"], e["shown_b"] = int(e["score_a"] * frac), int(e["score_b"] * frac)

    e["winner"] = None
    if e["status"] == "past" and e["score_a"] is not None:
        a, b = e["score_a"], e["score_b"]
        e["winner"] = e["a_name"] if a > b else e["b_name"] if b > a else "Draw"
    return e

def load_events():
    """Every event with its live status (computed from the clock, so it updates by itself)."""
    rows = query("""SELECT e.*, a.name AS a_name, b.name AS b_name
                    FROM events e JOIN teams a ON a.id = e.team_a JOIN teams b ON b.id = e.team_b
                    ORDER BY e.start_time""")
    now = clock.now()
    return [enrich(dict(r), now) for r in rows]

def by_status(events):
    past = sorted((e for e in events if e["status"] == "past"), key=lambda e: e["start_time"], reverse=True)
    live = [e for e in events if e["status"] == "ongoing"]
    nxt = [e for e in events if e["status"] == "upcoming"]
    return past, live, nxt

def roster(team_id, event_id):
    return query("""SELECT p.*, COALESCE(s.points, 0) AS pts FROM players p
                    LEFT JOIN stats s ON s.player_id = p.id AND s.event_id = ?
                    WHERE p.team_id = ? ORDER BY p.jersey""", (event_id, team_id))

def standings(events):
    """Points table per sport: win = 2, draw = 1, loss = 0."""
    tables = defaultdict(dict)
    meta = {}
    for e in events:
        if e["status"] != "past" or e["score_a"] is None:
            continue
        meta[e["title"]] = (e["sport"], e["category"])
        for name, gf, ga in ((e["a_name"], e["score_a"], e["score_b"]), (e["b_name"], e["score_b"], e["score_a"])):
            r = tables[e["title"]].setdefault(name, dict(team=name, P=0, W=0, D=0, L=0, GF=0, GA=0, Pts=0))
            r["P"] += 1; r["GF"] += gf; r["GA"] += ga
            if gf > ga:   r["W"] += 1; r["Pts"] += 2
            elif gf == ga: r["D"] += 1; r["Pts"] += 1
            else:          r["L"] += 1
    out = []
    for title, teams in tables.items():
        rows = sorted(teams.values(), key=lambda r: (r["Pts"], r["GF"] - r["GA"]), reverse=True)
        out.append(dict(title=title, sport=meta[title][0], category=meta[title][1], rows=rows))
    return out

def top_scorers(events, limit=10):
    ids = [e["id"] for e in events if e["status"] == "past" and e["track"] and e["score_a"] is not None]
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    return query(f"""SELECT p.id, p.name, p.usn, t.name AS team, t.sport, t.category, SUM(s.points) AS total
                     FROM stats s JOIN players p ON p.id = s.player_id JOIN teams t ON t.id = p.team_id
                     WHERE s.event_id IN ({marks}) GROUP BY p.id HAVING total > 0
                     ORDER BY total DESC LIMIT ?""", (*ids, limit))

def report_matches(events, url_for):
    return [dict(id=e["id"], url=url_for("event", event_id=e["id"]), title=e["title"], sport=e["sport"],
                 category=e["category"], status=e["status"], date=e["start_date"], a=e["a_name"], b=e["b_name"],
                 sa=e["shown_a"], sb=e["shown_b"], unit=e["unit"], winner=e["winner"]) for e in events]
