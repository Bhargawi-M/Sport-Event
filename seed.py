import csv, os, random, sqlite3, sys
from collections import Counter, defaultdict
from datetime import date, datetime
from db import DB_PATH, SCHEMA
from logic import SPORTS

BASE = os.path.dirname(os.path.abspath(__file__))
XLSX = os.path.join(BASE, "sports_data.xlsx")
FMT = "%Y-%m-%d %H:%M"

TOURNAMENT = "Inter-Department Sports & RVCE Annual Tournament"
GAT = "Gymnasium, Global Academy of Technology, Rajarajeshwari Nagar, Bengaluru - 560 098"
DEPT = {"CSE": "CS", "ISE": "IS", "ECE": "EC", "ETE": "ET", "Mech": "ME", "Civil": "CV", "EEE": "EE", "AIML": "AI"}
MEN = ["Rahul", "Arjun", "Karthik", "Vikram", "Rohan", "Aditya", "Nikhil", "Sanjay", "Varun", "Harsha",
       "Manoj", "Pranav", "Suresh", "Deepak", "Tejas", "Akash", "Kiran", "Yash", "Mohan", "Naveen"]
WOMEN = ["Ananya", "Priya", "Sneha", "Divya", "Meghana", "Kavya", "Shruti", "Pooja", "Ishita", "Aishwarya",
         "Nandini", "Rashmi", "Sahana", "Tanvi", "Bhavya", "Chaitra", "Deepika", "Harini", "Lakshmi", "Varsha"]
LAST = ["Sharma", "Reddy", "Gowda", "Nair", "Rao", "Iyer", "Patil", "Kulkarni", "Shetty", "Hegde",
        "Bhat", "Naik", "Joshi", "Menon", "Prasad", "Murthy", "Kumar", "Singh", "Das", "Pillai"]
WEIGHT = {"Goalkeeper": 0, "Defender": 1, "Midfielder": 2, "Forward": 4, "Pivot": 4, "Libero": 0}

# SAMPLE DATA, only used when no events file exists.
# sport, category, team A, team B, start, end, venue, score A, score B  (None = not played yet)
EVENTS = [
    ("Football",   "Men",   "ISE",  "ECE",   "2026-12-02 16:00", "2026-12-02 17:30", "RVCE Football Ground", 2, 2),
    ("Basketball", "Women", "CSE",  "ETE",   "2026-12-03 15:00", "2026-12-03 16:00", "RVCE Basketball Court", 41, 35),
    ("Basketball", "Men",   "Mech", "Civil", "2026-12-04 15:00", "2026-12-04 16:00", "RVCE Basketball Court", 58, 49),
    ("Throwball",  "Women", "ECE",  "ISE",   "2026-12-05 14:00", "2026-12-05 15:00", "RVCE Ground", 25, 19),
    ("Handball",   "Men",   "CSE",  "Mech",  "2026-12-06 10:00", "2026-12-06 12:00", "RVCE Ground", 27, 22),
    ("Volleyball", "Men",   "EEE",  "CSE",   "2026-12-07 15:00", "2026-12-07 16:30", "RVCE Volleyball Court", 3, 1),
    ("Kabaddi",    "Men",   "AIML", "Civil", "2026-12-08 16:00", "2026-12-08 17:00", "RVCE Kabaddi Court", 34, 29),
    ("Handball",   "Women", "CSE",  "ECE",   "2026-12-10 10:00", "2026-12-10 13:00", GAT, 14, 11),
    ("Handball",   "Women", "ETE",  "Mech",  "2026-12-17 10:00", "2026-12-17 12:00", "CS Ground", None, None),
    # ongoing during the afternoon of 16/12/2026
    ("Football",   "Women", "ECE",  "AIML",  "2026-12-16 11:30", "2026-12-16 18:00", "RVCE Football Ground", 3, 2),
    ("Basketball", "Men",   "CSE",  "ISE",   "2026-12-16 11:00", "2026-12-16 17:30", "RVCE Basketball Court", 64, 58),
    ("Kabaddi",    "Women", "ECE",  "Mech",  "2026-12-16 12:00", "2026-12-16 18:30", "RVCE Kabaddi Court", 31, 27),
    ("Throwball",  "Men",   "EEE",  "Civil", "2026-12-16 11:00", "2026-12-16 17:45", "RVCE Ground", 25, 21),
    ("Volleyball", "Women", "ISE",  "ETE",   "2026-12-16 11:30", "2026-12-16 18:00", "RVCE Volleyball Court", 3, 2),
    # upcoming
    ("Basketball", "Women", "ISE",  "ECE",   "2026-12-16 18:45", "2026-12-16 19:45", "RVCE Basketball Court", None, None),
    ("Football",   "Men",   "CSE",  "Mech",  "2026-12-17 14:00", "2026-12-17 15:30", "RVCE Football Ground", None, None),
    ("Volleyball", "Men",   "AIML", "ECE",   "2026-12-18 10:00", "2026-12-18 11:30", "RVCE Volleyball Court", None, None),
    ("Kabaddi",    "Men",   "EEE",  "ISE",   "2026-12-18 15:00", "2026-12-18 16:00", "RVCE Kabaddi Court", None, None),
    ("Throwball",  "Women", "CSE",  "Civil", "2026-12-19 11:00", "2026-12-19 12:00", "RVCE Ground", None, None),
    ("Handball",   "Men",   "ISE",  "AIML",  "2026-12-20 10:00", "2026-12-20 12:00", "CS Ground", None, None),
]

# ---------------------------------------------------------------- reading files
def fail(msg):
    sys.exit(f"\nDATA ERROR: {msg}\n")

def clean_header(h):
    return str(h or "").strip().lower().replace(" ", "_")

def text(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():     # Excel gives 3 as 3.0
        v = int(v)
    return str(v).strip()

def number(v):
    s = text(v)
    return int(float(s)) if s else None

def stamp(v):
    """Any date/time (Excel cell or text) -> 'YYYY-MM-DD HH:MM'."""
    if isinstance(v, datetime):
        return v.strftime(FMT)
    if isinstance(v, date):
        return v.strftime("%Y-%m-%d 00:00")
    s = text(v)
    for f in (FMT, "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y %I:%M %p", "%d-%m-%Y %H:%M", "%d/%m/%y %H:%M"):
        try:
            return datetime.strptime(s, f).strftime(FMT)
        except ValueError:
            pass
    raise ValueError(f"cannot read the date/time '{s}' (use e.g. 2026-12-17 10:00)")

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:      # utf-8-sig: CSVs saved by Excel
        return [{clean_header(k): v for k, v in r.items() if k} for r in csv.DictReader(f)]

def read_sheet(ws):
    rows = ws.iter_rows(values_only=True)
    header = [clean_header(h) for h in next(rows, [])]
    return [{h: c for h, c in zip(header, r) if h}
            for r in rows if r and any(text(c) for c in r)]          # skip empty rows

def download_sheet(url):
    """Download the Google Sheet as an .xlsx file in memory. Returns None if it fails."""
    import io, urllib.request
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            return io.BytesIO(resp.read())
    except Exception as e:
        print(f"  could not download the Google Sheet ({e}); using the local file instead")
        return None

def load_tables():
    """-> (events rows, players rows, stats rows, where they came from)"""
    url = os.environ.get("SHEET_URL", "").strip()
    source = download_sheet(url) if url else None
    label = "the Google Sheet"
    if source is None and os.path.exists(XLSX):
        source, label = XLSX, "sports_data.xlsx"
    if source is not None:
        try:
            from openpyxl import load_workbook
        except ImportError:
            sys.exit("To read Excel files install openpyxl:  pip install openpyxl")
        wb = load_workbook(source, data_only=True)
        sheets = {n.lower(): wb[n] for n in wb.sheetnames}
        get = lambda name: read_sheet(sheets[name]) if name in sheets else []
        return get("events"), get("players"), get("stats"), label
    def get(name):
        path = os.path.join(BASE, name + ".csv")
        return read_csv(path) if os.path.exists(path) else []
    return get("events"), get("players"), get("stats"), "CSV files"

def need(rows, cols, sheet):
    if rows:
        missing = [c for c in cols if c not in rows[0]]
        if missing:
            fail(f"sheet/file '{sheet}' has no column(s): {', '.join(missing)}")

def sport_cat(r):
    sport, cat = text(r["sport"]).title(), text(r["category"]).title()
    if sport not in SPORTS:
        raise ValueError(f"unknown sport '{sport}' (known: {', '.join(SPORTS)})")
    if cat not in ("Men", "Women"):
        raise ValueError(f"category must be Men or Women, not '{cat}'")
    return sport, cat

def parse_events(rows):
    need(rows, ["sport", "category", "team_a", "team_b", "start", "end"], "events")
    out = []
    for n, r in enumerate(rows, 2):                  # n = row number in the sheet (row 1 = header)
        try:
            sport, cat = sport_cat(r)
            start, end = stamp(r["start"]), stamp(r["end"])
            sa, sb = number(r.get("score_a")), number(r.get("score_b"))
            if end <= start:
                raise ValueError("end must be after start")
            if (sa is None) != (sb is None):
                raise ValueError("fill both scores or leave both empty")
            out.append((sport, cat, text(r["team_a"]), text(r["team_b"]), start, end,
                        text(r.get("venue")), sa, sb, text(r.get("tournament")) or TOURNAMENT))
        except (ValueError, KeyError) as e:
            fail(f"events row {n}: {e}")
    return out

def parse_players(rows):
    need(rows, ["team", "sport", "category", "name", "usn"], "players")
    rosters, seen = defaultdict(list), set()
    for n, r in enumerate(rows, 2):
        try:
            sport, cat = sport_cat(r)
            team, name, usn = text(r["team"]), text(r["name"]), text(r["usn"]).upper()
            if not (team and name and usn):
                raise ValueError("team, name and usn cannot be empty")
            if usn in seen:
                raise ValueError(f"USN {usn} is repeated")
            seen.add(usn)
            roster, positions = rosters[(team, sport, cat)], SPORTS[sport]["positions"]
            roster.append((name, usn, text(r.get("position")) or positions[len(roster) % len(positions)],
                           number(r.get("jersey")) or len(roster) + 1))
        except (ValueError, KeyError) as e:
            fail(f"players row {n}: {e}")
    return rosters

def parse_stats(rows):
    need(rows, ["sport", "category", "team_a", "team_b", "start", "usn", "points"], "stats")
    out = defaultdict(dict)
    for n, r in enumerate(rows, 2):
        try:
            sport, cat = sport_cat(r)
            key = (sport, cat, text(r["team_a"]), text(r["team_b"]), stamp(r["start"]))
            out[key][text(r["usn"]).upper()] = number(r["points"]) or 0
        except (ValueError, KeyError) as e:
            fail(f"stats row {n}: {e}")
    return out

# ---------------------------------------------------------------- generating missing data
usn_count = Counter()

def make_roster(team, sport, cat, rosters, used):
    """Players from the file if the team has any, otherwise generated ones."""
    if (team, sport, cat) in rosters:
        return rosters[(team, sport, cat)]
    cfg, firsts = SPORTS[sport], (WOMEN if cat == "Women" else MEN)
    prefix, names, out = DEPT.get(team, team[:2].upper()), set(), []
    while len(out) < cfg["size"]:
        name = f"{random.choice(firsts)} {random.choice(LAST)}"
        if name in names:
            continue
        names.add(name)
        while True:                                   # never reuse a USN that is already taken
            usn_count[team] += 1
            usn = f"1RV26{prefix}{usn_count[team]:03d}"
            if usn not in used:
                break
        used.add(usn)
        out.append((name, usn, cfg["positions"][len(out) % len(cfg["positions"])], len(out) + 1))
    return out

def share_score(sport, players, total):
    """Split a team's final score among its players (goalkeepers rarely score)."""
    ids = [p[0] for p in players]
    weights = [WEIGHT.get(p[1], 3) for p in players]
    counts, left = Counter(), total
    while left > 0:
        chunk = min(left, random.choice(SPORTS[sport]["chunk"]))
        counts[random.choices(ids, weights)[0]] += chunk
        left -= chunk
    return counts

# ---------------------------------------------------------------- main
def main():
    random.seed(26)
    ev_rows, pl_rows, st_rows, source = load_tables()
    events = parse_events(ev_rows) if ev_rows else [e + (TOURNAMENT,) for e in EVENTS]
    rosters, file_stats = parse_players(pl_rows), parse_stats(st_rows)
    used = {p[1] for r in rosters.values() for p in r}
    print(f"Events from {source if ev_rows else 'the built-in sample list'}, "
          f"players from {source if pl_rows else 'the generator'}")

    tmp_path = DB_PATH + ".building"
    if os.path.exists(tmp_path):
        os.remove(tmp_path)
    db = sqlite3.connect(tmp_path)
    db.executescript(SCHEMA)
    teams, by_usn = {}, {}

    def team_id(name, sport, cat):
        key = (name, sport, cat)
        if key not in teams:
            tid = db.execute("INSERT INTO teams(name, sport, category) VALUES (?,?,?)", (name, sport, cat)).lastrowid
            teams[key] = (tid, [])
            for pname, usn, pos, jersey in make_roster(name, sport, cat, rosters, used):
                pid = db.execute("INSERT INTO players(team_id, name, usn, position, jersey) VALUES (?,?,?,?,?)",
                                 (tid, pname, usn, pos, jersey)).lastrowid
                teams[key][1].append((pid, pos))
                by_usn[usn] = pid
        return teams[key]

    for sport, cat, a, b, start, end, venue, sa, sb, tournament in events:
        (ta, pa), (tb, pb) = team_id(a, sport, cat), team_id(b, sport, cat)
        eid = db.execute("INSERT INTO events(sport, category, tournament, venue, start_time, end_time, team_a, team_b, score_a, score_b)"
                         " VALUES (?,?,?,?,?,?,?,?,?,?)", (sport, cat, tournament, venue, start, end, ta, tb, sa, sb)).lastrowid
        given = file_stats.get((sport, cat, a, b, start))
        if given:                                              # scoring taken from the Stats sheet / stats.csv
            for usn, pts in given.items():
                if usn in by_usn:
                    db.execute("INSERT INTO stats VALUES (?,?,?)", (eid, by_usn[usn], pts))
                else:
                    print(f"  warning: stats USN {usn} ({sport} {a} vs {b}) is not a player of this match, skipped")
            if sa is not None and sum(given.values()) != sa + sb:
                print(f"  warning: {sport} {a} vs {b}: player points add up to {sum(given.values())}, scores say {sa + sb}")
        elif sa is not None and SPORTS[sport]["track"]:        # nothing given: share the score randomly
            for players, score in ((pa, sa), (pb, sb)):
                for pid, pts in share_score(sport, players, score).items():
                    db.execute("INSERT INTO stats VALUES (?,?,?)", (eid, pid, pts))
    db.commit()
    db.close()
    os.replace(tmp_path, DB_PATH)                         # instant, safe swap
    print(f"Created {DB_PATH}: {len(events)} events, {len(by_usn)} players")

def write_template():
    """Writes the sample data as an Excel file you can edit (never overwrites sports_data.xlsx)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    random.seed(26)
    wb = Workbook()
    sheets = {
        "Events": ["sport", "category", "team_a", "team_b", "start", "end", "venue", "score_a", "score_b", "tournament"],
        "Players": ["team", "sport", "category", "name", "usn", "position", "jersey"],
        "Stats": ["sport", "category", "team_a", "team_b", "start", "usn", "points"],
    }
    for i, (title, header) in enumerate(sheets.items()):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = title
        ws.append(header)
        for c in ws[1]:
            c.font = Font(bold=True)
        for col in "ABCDEFGHIJ":
            ws.column_dimensions[col].width = 20
    used, done = set(), set()
    for sport, cat, a, b, start, end, venue, sa, sb in EVENTS:
        wb["Events"].append([sport, cat, a, b, start, end, venue, sa, sb, TOURNAMENT])
        for team in (a, b):
            if (team, sport, cat) not in done:
                done.add((team, sport, cat))
                for name, usn, pos, jersey in make_roster(team, sport, cat, {}, used):
                    wb["Players"].append([team, sport, cat, name, usn, pos, jersey])
    path = os.path.join(BASE, "sports_data_template.xlsx")
    wb.save(path)
    print(f"Wrote {path}. Edit it, rename to sports_data.xlsx, then run: python3 seed.py")

if __name__ == "__main__":
    write_template() if "--template" in sys.argv else main()
