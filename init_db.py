"""Run once (safe to run again): python init_db.py

* creates all tables (existing data is kept)
* loads the 31 demonstration books if the books table is empty
* creates the first admin if ADMIN_USERNAME / ADMIN_PASSWORD are set in .env
"""
from werkzeug.security import generate_password_hash

from library import create_app, models
from library.db import init_db

app = create_app()
with app.app_context():
    added = init_db()
    if added:
        print(f"Database created with {added} sample books.")
    else:
        print("Database already contains books. Nothing was changed.")

    username, password = app.config["ADMIN_USERNAME"], app.config["ADMIN_PASSWORD"]
    if models.count_admins() > 0:
        print("An administrator already exists.")
    elif username and len(password) >= 8:
        models.create_admin(username, generate_password_hash(password))
        print(f"Administrator '{username}' created (password stored as a hash).")
    else:
        print("No administrator yet. Run:  python create_admin.py")
