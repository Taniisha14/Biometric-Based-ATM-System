from app import db
from datetime import datetime

class User(db.Model):
    __tablename__ = 'users'   # Table name in DB

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(120))
    atm_pin = db.Column(db.String(10))
    balance = db.Column(db.Float, default=0.0)
    face_data = db.Column(db.LargeBinary)
    eye_data = db.Column(db.LargeBinary)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to Transaction table
    transactions = db.relationship('Transaction', backref='user', lazy=True)


class Transaction(db.Model):
    __tablename__ = 'transactions'  # Table name in DB

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.String(50))
    amount = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)