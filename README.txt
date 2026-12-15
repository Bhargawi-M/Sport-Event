Sports Event Management System (Flask + SQLite)

Setup:   pip install flask
Run:     python3 app.py            (real clock)
Host:    see DEPLOY.txt
Demo:    python3 app.py --demo     (fake clock 16/12/2026 2:00 PM, to preview the live matches)
Open:    http://127.0.0.1:5000

Files:   app.py (routes)  logic.py (live status, points table, top scorers)  db.py (SQLite)
         clock.py (real/demo time)  seed.py (creates sports.db from the EVENTS list)
Edit matches: change EVENTS in seed.py, then run  python3 seed.py
Real players: make players.csv (team,sport,category,name,usn,position) next to seed.py, then run seed.py
