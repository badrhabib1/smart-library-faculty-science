"""Create an administrator (or reset a password):  python create_admin.py"""
import getpass
import sys

from werkzeug.security import generate_password_hash

from library import create_app, models

app = create_app()
with app.app_context():
    username = input("Admin username: ").strip()
    if not username or len(username) > 100:
        sys.exit("Username must be 1-100 characters.")
    password = getpass.getpass("Password (min 8 characters): ")
    if len(password) < 8:
        sys.exit("Password must be at least 8 characters.")
    if password != getpass.getpass("Repeat password: "):
        sys.exit("Passwords do not match.")

    hashed = generate_password_hash(password)
    if models.get_admin_by_username(username):
        models.set_admin_password(username, hashed)
        print(f"Password updated for '{username}'.")
    else:
        models.create_admin(username, hashed)
        print(f"Administrator '{username}' created.")
