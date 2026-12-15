"""Builds sports.db. Run:  python3 seed.py
Edit the EVENTS list below to change matches. To use REAL players, create players.csv with the columns
team,sport,category,name,usn,position  (e.g. CSE,Handball,Men,Rahul Sharma,1RV26CS001,Goalkeeper)."""
import csv, os, random, sqlite3
from collections import Counter, defaultdict
from db import DB_PATH, SCHEMA
from logic import SPORTS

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

def load_csv():
    rows = defaultdict(list)
    if os.path.exists("players.csv"):
        with open("players.csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows[(r["team"], r["sport"], r["category"])].append((r["name"], r["usn"], r["position"]))
    return rows

CSV_ROWS = load_csv()
usn_count = Counter()

def make_roster(team, sport, cat):
    if (team, sport, cat) in CSV_ROWS:
        return CSV_ROWS[(team, sport, cat)]
    cfg, firsts = SPORTS[sport], (WOMEN if cat == "Women" else MEN)
    names, out = set(), []
    while len(out) < cfg["size"]:
        name = f"{random.choice(firsts)} {random.choice(LAST)}"
        if name in names:
            continue
        names.add(name)
        usn_count[team] += 1
        out.append((name, f"1RV26{DEPT[team]}{usn_count[team]:03d}", cfg["positions"][len(out) % len(cfg["positions"])]))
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

def main():
    random.seed(26)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    teams = {}

    def team_id(name, sport, cat):
        key = (name, sport, cat)
        if key not in teams:
            tid = db.execute("INSERT INTO teams(name, sport, category) VALUES (?,?,?)", (name, sport, cat)).lastrowid
            teams[key] = (tid, [])
            for i, (pname, usn, pos) in enumerate(make_roster(name, sport, cat), 1):
                pid = db.execute("INSERT INTO players(team_id, name, usn, position, jersey) VALUES (?,?,?,?,?)",
                                 (tid, pname, usn, pos, i)).lastrowid
                teams[key][1].append((pid, pos))
        return teams[key]

    for sport, cat, a, b, start, end, venue, sa, sb in EVENTS:
        (ta, pa), (tb, pb) = team_id(a, sport, cat), team_id(b, sport, cat)
        eid = db.execute("INSERT INTO events(sport, category, tournament, venue, start_time, end_time, team_a, team_b, score_a, score_b)"
                         " VALUES (?,?,?,?,?,?,?,?,?,?)", (sport, cat, TOURNAMENT, venue, start, end, ta, tb, sa, sb)).lastrowid
        if sa is not None and SPORTS[sport]["track"]:
            for players, score in ((pa, sa), (pb, sb)):
                for pid, pts in share_score(sport, players, score).items():
                    db.execute("INSERT INTO stats VALUES (?,?,?)", (eid, pid, pts))
    db.commit()
    db.close()
    print(f"Created {DB_PATH}")

if __name__ == "__main__":
    main()
