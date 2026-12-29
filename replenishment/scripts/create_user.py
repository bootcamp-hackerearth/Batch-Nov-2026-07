"""Run: python -m scripts.create_user <user_id> <planner|category_manager>"""
import sys
from getpass import getpass

from werkzeug.security import generate_password_hash

from app import create_app
from app.auth import ROLES
from app.db.models import AppUser
from app.extensions import database

if len(sys.argv) != 3 or sys.argv[2] not in ROLES:
    raise SystemExit(__doc__)
password = getpass("Password (8+ characters): ")
if len(password) < 8:
    raise SystemExit("Password too short")
with create_app().app_context():
    database.session.merge(AppUser(user_id=sys.argv[1], role=sys.argv[2],
                                   password_hash=generate_password_hash(password)))
    database.session.commit()
    print("Saved", sys.argv[1])
