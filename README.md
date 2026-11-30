# Village Rides

A ride-request board for villages without ride-hailing. Riders post a request (shopping trip to town, clinic, urgent),
approved local drivers accept it and set a price, and an admin approves drivers.

> Prototype for the Samsung Innovation Internship 2027 entry assignment (Route B). All data is made up.
> Not an emergency service: for a medical emergency call 10177 or 112.

## Run locally
```
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed.py          # creates test accounts + sample rides
flask --app wsgi run --debug   # Windows PowerShell: same command
```
Tests: `python -m unittest discover tests`

## Test accounts (made-up)
| Role   | Username | Password    | Note |
|--------|----------|-------------|------|
| Admin  | admin    | Admin#2026  | approves drivers, sees all rides |
| Rider  | rider1   | Rider#2026  | |
| Rider  | rider2   | Rider#2026  | |
| Driver | driver1  | Driver#2026 | approved, available now, can accept rides |
| Driver | driver2  | Driver#2026 | waiting for approval (log in as admin to approve) |

## Environment variables
- `SECRET_KEY` - required in production (any long random string)
- `AUTO_SEED=1` - re-creates the made-up test accounts on startup (useful on free hosts that wipe the database)
- `DATABASE_URL` - optional; defaults to local SQLite

## Deploying (free tier)
Start command: `gunicorn wsgi:app`. Set `AUTO_SEED=1` so the test accounts exist after every restart.

## Next steps
Shared weekly town trips (split cost), driver availability, SMS/WhatsApp notifications, ratings, offline-friendly pages.
