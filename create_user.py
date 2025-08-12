from app import create_app
from models import db, User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    if User.query.filter_by(username="dean").first() is None:
        dean = User(
            username="dean",
            password_hash=generate_password_hash("123"),
            full_name="Dean User"
        )
        db.session.add(dean)
        db.session.commit()
        print("Dean user created.")
    else:
        print("Dean user already exists.")
