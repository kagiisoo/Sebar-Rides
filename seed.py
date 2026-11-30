"""Run once locally: python seed.py"""
from app import create_app
from app.seed import seed

app = create_app()
with app.app_context():
    seed()
    print("Seeded.")
