import base64
import cv2
import numpy as np
import os
from flask import render_template, request, redirect, url_for, flash, session, Blueprint, jsonify
from . import db
from .models import User, Transaction
from datetime import datetime
import pytz

main = Blueprint("main", __name__)

# ============================================================
#                    CASCADE LOADING (SAFE)
# ============================================================

HAAR_DIR = cv2.data.haarcascades if hasattr(cv2, "data") else ""

def load_cascade(name, static_dir=None):
    # 1. Try OpenCV builtin directory
    if HAAR_DIR:
        path1 = os.path.join(HAAR_DIR, name)
        if os.path.exists(path1):
            cas = cv2.CascadeClassifier(path1)
            if not cas.empty():
                print(f"[OK] Loaded {name} from OpenCV directory.")
                return cas

    # 2. Try static folder
    if static_dir:
        path2 = os.path.join(static_dir, name)
        if os.path.exists(path2):
            cas = cv2.CascadeClassifier(path2)
            if not cas.empty():
                print(f"[OK] Loaded {name} from static folder.")
                return cas

    print(f"[WARN] Could NOT load cascade: {name}")
    return None


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_HAAR = os.path.join(BASE_DIR, "static", "haarcascades")

FACE_CASCADE = load_cascade("haarcascade_frontalface_default.xml", STATIC_HAAR)
EYE_CASCADE = load_cascade("haarcascade_eye.xml", STATIC_HAAR)


# ============================================================
#                     HELPER FUNCTIONS
# ============================================================

def decode_base64_image(data):
    """Decode a base64 image string into OpenCV BGR image."""
    if not data:
        return None
    try:
        encoded = data.split(",", 1)[1] if "," in data else data
        arr = np.frombuffer(base64.b64decode(encoded), np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return img
    except:
        return None


def blob_to_image(blob):
    """Convert DB bytes into BGR image."""
    if not blob:
        return None
    try:
        arr = np.frombuffer(blob, np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)
    except:
        return None


def get_roi(img, cascade, label):
    """Safely detect ROI using Haarcascade. Returns ROI or None."""
    if img is None:
        print(f"[WARN] {label} image missing")
        return None

    if cascade is None:
        print(f"[WARN] {label} cascade missing")
        return None

    try:
        if cascade.empty():
            print(f"[WARN] {label} cascade empty()")
            return None
    except:
        return None

    try:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    except:
        print(f"[WARN] Gray conversion failed for {label}")
        return None

    try:
        objects = cascade.detectMultiScale(gray, 1.3, 5)
    except Exception as e:
        print("[ERR detectMultiScale]", e)
        return None

    if objects is None or len(objects) == 0:
        print(f"[INFO] No {label} detected.")
        return None

    # Take largest region
    x, y, w, h = max(objects, key=lambda r: r[2] * r[3])
    roi = img[y:y + h, x:x + w]

    if roi is None or roi.size == 0:
        print(f"[WARN] Empty ROI for {label}")
        return None

    return roi


def compare_images(img1, img2):
    """Template match similarity."""
    if img1 is None or img2 is None:
        return 0.0
    try:
        g1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        g2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

        g1 = cv2.resize(g1, (100, 100))
        g2 = cv2.resize(g2, (100, 100))

        g1 = cv2.equalizeHist(g1)
        g2 = cv2.equalizeHist(g2)

        res = cv2.matchTemplate(g1, g2, cv2.TM_CCOEFF_NORMED)
        _, val, _, _ = cv2.minMaxLoc(res)
        return round(val * 100, 2)
    except:
        return 0.0


def format_time_ist(ts):
    """Convert UTC time → IST formatted string"""
    try:
        ist = pytz.timezone("Asia/Kolkata")
        return ts.astimezone(ist).strftime("%d-%m-%Y %I:%M:%S %p")
    except:
        return "N/A"


# ============================================================
#                        ROUTES
# ============================================================

# ------------------ HOME ------------------
@main.route("/")
def home():
    return render_template("index.html")


# ------------------ SIGNUP ------------------
@main.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        atm_pin = request.form["atm_pin"]

        face = decode_base64_image(request.form.get("capturedFace"))
        eye = decode_base64_image(request.form.get("capturedEye"))

        # Encode for DB
        face_bytes = None
        eye_bytes = None

        if face is not None:
            _, buf = cv2.imencode(".jpg", face)
            face_bytes = buf.tobytes()

        if eye is not None:
            _, buf = cv2.imencode(".jpg", eye)
            eye_bytes = buf.tobytes()

        # Prevent duplicate email
        if User.query.filter_by(email=email).first():
            flash("Email already exists!", "warning")
            return redirect(url_for("main.signup"))

        user = User(
            name=name,
            email=email,
            password=password,
            atm_pin=atm_pin,
            balance=0.0,
            face_data=face_bytes,
            eye_data=eye_bytes
        )

        db.session.add(user)
        db.session.commit()

        flash("Signup successful! Please login.", "success")
        return redirect(url_for("main.login"))

    return render_template("signup.html")


# ------------------ LOGIN ------------------
@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        pin = request.form["atm_pin"]

        face = decode_base64_image(request.form.get("capturedFace"))
        eye = decode_base64_image(request.form.get("capturedEye"))

        user = User.query.filter_by(email=email, atm_pin=pin).first()
        if not user:
            return jsonify({"status": "fail", "message": "Invalid login credentials"})

        db_face = blob_to_image(user.face_data)
        db_eye = blob_to_image(user.eye_data)

        # Extract ROI
        live_face = get_roi(face, FACE_CASCADE, "face")
        saved_face = get_roi(db_face, FACE_CASCADE, "face")

        live_eye = get_roi(eye, EYE_CASCADE, "eye")
        saved_eye = get_roi(db_eye, EYE_CASCADE, "eye")

        face_match = compare_images(live_face, saved_face)
        eye_match = compare_images(live_eye, saved_eye)

        print("FACE MATCH:", face_match)
        print("EYE MATCH:", eye_match)

        if face_match >= 60 and eye_match >= 55:
            session["user_id"] = user.id
            return jsonify({"status": "success"})
        else:
            return jsonify({"status": "fail", "message": "Biometric mismatch"})

    return render_template("login.html")


# ------------------ DASHBOARD ------------------
@main.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("main.login"))

    user = User.query.get(session["user_id"])
    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.timestamp.desc()).all()

    # ---- FIX TIMESTAMP FORMAT ----
    import pytz
    ist = pytz.timezone("Asia/Kolkata")

    for t in transactions:
        if t.timestamp:
            # make sure timestamp has tzinfo
            ts = t.timestamp
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=pytz.utc)

            t.formatted_time = ts.astimezone(ist).strftime("%d-%m-%Y %I:%M:%S %p")
        else:
            t.formatted_time = "N/A"

    # ---- FIX EXPIRY YEAR ----
    from datetime import datetime
    expiry_year = datetime.utcnow().year + 5

    # Check activation popup
    activated = session.pop("activated", False)

    return render_template("dashboard.html",
                           user=user,
                           transactions=transactions,
                           activated=activated,
                           expiry_year=expiry_year)


# ------------------ DEPOSIT ------------------
@main.route("/deposit", methods=["POST"])
def deposit():
    if "user_id" not in session:
        return redirect(url_for("main.login"))

    user = User.query.get(session["user_id"])
    amount = float(request.form.get("amount"))
    pin = request.form.get("atm_pin")

    if pin != user.atm_pin:
        flash("Incorrect PIN!", "danger")
        return redirect(url_for("main.dashboard"))

    if amount < 500:
        flash("Minimum deposit is ₹500", "warning")
        return redirect(url_for("main.dashboard"))

    user.balance += amount
    db.session.add(Transaction(user_id=user.id, type="Deposit", amount=amount))
    db.session.commit()

    flash(f"₹{amount} deposited!", "success")
    return redirect(url_for("main.dashboard"))


# ------------------ WITHDRAW ------------------
@main.route("/withdraw", methods=["POST"])
def withdraw():
    if "user_id" not in session:
        return redirect(url_for("main.login"))

    user = User.query.get(session["user_id"])
    amount = float(request.form.get("amount"))
    pin = request.form.get("atm_pin")

    if pin != user.atm_pin:
        flash("Incorrect PIN!", "danger")
        return redirect(url_for("main.dashboard"))

    if amount < 500:
        flash("Minimum withdrawal is ₹500", "warning")
        return redirect(url_for("main.dashboard"))

    if amount > user.balance:
        flash("Insufficient funds!", "danger")
        return redirect(url_for("main.dashboard"))

    user.balance -= amount
    db.session.add(Transaction(user_id=user.id, type="Withdraw", amount=amount))
    db.session.commit()

    flash(f"₹{amount} withdrawn!", "success")
    return redirect(url_for("main.dashboard"))


# ------------------ BALANCE (AJAX) ------------------
@main.route("/balance", methods=["POST"])
def balance():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user = User.query.get(session["user_id"])
    pin = request.form.get("atm_pin")

    if pin != user.atm_pin:
        return jsonify({"error": "Incorrect PIN"}), 403

    return jsonify({"message": f"Your balance is ₹{user.balance:.2f}"})


# ------------------ LOGOUT ------------------
@main.route("/logout")
def logout():
    session.clear()
    flash("Logged out!", "info")
    return redirect(url_for("main.login"))