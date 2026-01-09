from app import create_app, db
import app.models

app = create_app()

with app.app_context():
    print("reg table in meta data BEFORE")
    db.create_all()
    print("✅ Tables created successfully!")