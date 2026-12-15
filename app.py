import argparse, csv, io, os, threading, time
from datetime import datetime
from flask import Flask, render_template, request, abort, jsonify, Response, url_for
import clock, logic, seed
from db import DB_PATH, query

app = Flask(__name__)
if not os.path.exists(DB_PATH):
    seed.main()

# Auto-refresh: if SHEET_URL (your Google Sheet) is set, re-read it every REFRESH_SECONDS (default 5 min).
REFRESH_SECONDS = int(os.environ.get("REFRESH_SECONDS", "300"))
_last_refresh, _refreshing = time.time(), threading.Lock()

def _refresh():
    try:
        seed.main()
    except BaseException as e:                      # bad sheet / no internet: keep showing the old data
        print("Sheet refresh failed, keeping old data:", e)
    finally:
        _refreshing.release()

@app.before_request
def auto_refresh():
    global _last_refresh
    if os.environ.get("SHEET_URL") and time.time() - _last_refresh > REFRESH_SECONDS and _refreshing.acquire(blocking=False):
        _last_refresh = time.time()
        threading.Thread(target=_refresh, daemon=True).start()   # runs in the background, visitors never wait

@app.context_processor
def inject_clock():
    return {"server_time": clock.now().strftime("%d/%m/%Y %I:%M:%S %p"), "demo": clock.is_demo()}

@app.route("/")
def home():
    past, live, upcoming = logic.by_status(logic.load_events())
    return render_template("home.html", past=past, live=live, upcoming=upcoming)

@app.route("/events/<status>")
def events(status):
    if status not in ("all", "past", "ongoing", "upcoming"):
        abort(404)
    sport = request.args.get("sport", "")
    evs = [e for e in logic.load_events()
           if (status == "all" or e["status"] == status) and (not sport or e["sport"] == sport)]
    evs.sort(key=lambda e: e["start_time"], reverse=(status == "past"))
    return render_template("events.html", evs=evs, status=status, sport=sport, sports=sorted(logic.SPORTS))

@app.route("/event/<int:event_id>")
def event(event_id):
    ev = next((e for e in logic.load_events() if e["id"] == event_id), None)
    if not ev:
        abort(404)
    teams = [(ev["a_name"], logic.roster(ev["team_a"], event_id)), (ev["b_name"], logic.roster(ev["team_b"], event_id))]
    return render_template("event.html", ev=ev, teams=teams)

@app.route("/players")
def players():
    q, sport = request.args.get("q", "").strip(), request.args.get("sport", "")
    sql = ("SELECT p.*, t.name AS team, t.sport, t.category FROM players p JOIN teams t ON t.id = p.team_id "
           "WHERE (p.name LIKE ? OR p.usn LIKE ? OR t.name LIKE ?)")
    args = [f"%{q}%"] * 3
    if sport:
        sql += " AND t.sport = ?"
        args.append(sport)
    rows = query(sql + " ORDER BY t.sport, t.category, t.name, p.jersey LIMIT 1000", args)
    return render_template("players.html", rows=rows, q=q, sport=sport, sports=sorted(logic.SPORTS))

@app.route("/player/<int:player_id>")
def player(player_id):
    p = query("SELECT p.*, t.name AS team, t.sport, t.category FROM players p JOIN teams t ON t.id = p.team_id WHERE p.id = ?",
              (player_id,), one=True)
    if not p:
        abort(404)
    pts = {r["event_id"]: r["points"] for r in query("SELECT * FROM stats WHERE player_id = ?", (player_id,))}
    log = [e for e in logic.load_events() if p["team_id"] in (e["team_a"], e["team_b"])]
    total = sum(pts.get(e["id"], 0) for e in log if e["status"] == "past")
    return render_template("player.html", p=p, log=log, pts=pts, total=total, unit=logic.SPORTS[p["sport"]]["unit"])

@app.route("/report")
def report():
    evs = logic.load_events()
    return render_template("report.html", matches=logic.report_matches(evs, url_for), sports=sorted(logic.SPORTS),
                           standings=logic.standings(evs), scorers=logic.top_scorers(evs))

@app.route("/report.csv")
def report_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Match", "Date", "Team A", "Team B", "Score A", "Score B", "Status", "Winner", "Venue"])
    for e in logic.load_events():
        w.writerow([e["title"], e["start_date"], e["a_name"], e["b_name"], e["shown_a"], e["shown_b"],
                    e["status"], e["winner"], e["venue"]])
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=report.csv"})

@app.route("/api/events")
def api_events():
    keys = ("id", "title", "status", "a_name", "b_name", "shown_a", "shown_b", "start_date", "venue", "countdown")
    return jsonify([{k: e[k] for k in keys} for e in logic.load_events()])

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="fake clock: 16/12/2026 2:00 PM, so you can preview the live matches")
    if parser.parse_args().demo:
        clock.enable_demo(datetime(2026, 12, 16, 14, 0))
    app.run(debug=True)
