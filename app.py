import os
from datetime import datetime
from functools import wraps
from urllib.parse import urlparse

from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
if not app.config["SECRET_KEY"]:
    if os.environ.get("RENDER") == "true":
        raise RuntimeError("Set SECRET_KEY in the deployment environment.")
    app.config["SECRET_KEY"] = "local-development-only-change-before-deploy"

database_url = os.environ.get("DATABASE_URL", "sqlite:///muskan_boutique.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
if database_url.startswith("postgresql://") and "+psycopg" not in database_url:
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

app.config.update(
    SQLALCHEMY_DATABASE_URI=database_url,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false").lower() == "true",
)
db = SQLAlchemy(app)

WHATSAPP_NUMBER = os.environ.get("WHATSAPP_NUMBER", "").strip()
INSTAGRAM_URL = os.environ.get("INSTAGRAM_URL", "https://www.instagram.com/muskan.boutique.women/")
FACEBOOK_URL = os.environ.get("FACEBOOK_URL", "https://www.facebook.com/share/1EBmcnh85F/")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH", "")

class Inquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    city = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(40), nullable=False)
    details = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="New")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, nullable=False, default=False)

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_globals():
    return {
        "whatsapp_number": WHATSAPP_NUMBER,
        "instagram_url": INSTAGRAM_URL,
        "facebook_url": FACEBOOK_URL,
        "year": datetime.now().year,
    }

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/order")
def create_order():
    # Honeypot field: bots fill this hidden field; silently reject them.
    if request.form.get("website"):
        return redirect(url_for("home") + "#order")
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    city = request.form.get("city", "").strip()
    category = request.form.get("category", "").strip()
    details = request.form.get("details", "").strip()
    if not all([name, phone, city, category, details]):
        flash("Please complete all required fields so we can process your request.", "error")
        return redirect(url_for("home") + "#order")
    if len(name) > 100 or len(phone) > 30 or len(city) > 80 or len(details) > 2000:
        flash("Some information is too long. Please review the form and try again.", "error")
        return redirect(url_for("home") + "#order")
    inquiry = Inquiry(name=name, phone=phone, city=city, category=category, details=details)
    db.session.add(inquiry)
    db.session.commit()
    flash("Your request has been received! Muskan Boutique will contact you soon.", "success")
    return redirect(url_for("home") + "#order")

@app.post("/contact")
def create_message():
    if request.form.get("website"):
        return redirect(url_for("home") + "#contact")
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    message = request.form.get("message", "").strip()
    if not all([name, email, message]) or len(name) > 100 or len(email) > 120 or len(message) > 2000:
        flash("Please enter a valid name, email and message.", "error")
        return redirect(url_for("home") + "#contact")
    db.session.add(ContactMessage(name=name, email=email, message=message))
    db.session.commit()
    flash("Thank you! Your message has been sent.", "success")
    return redirect(url_for("home") + "#contact")

@app.get("/health")
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        return {"status": "ok", "database": "connected"}, 200
    except Exception:
        return {"status": "error", "database": "unavailable"}, 503

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        # Configure ADMIN_PASSWORD_HASH with a Werkzeug hash in production.
        if username == ADMIN_USERNAME and ADMIN_PASSWORD_HASH and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session.clear()
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect login details. Check your credentials and try again.", "error")
    return render_template("login.html")

@app.post("/admin/logout")
@admin_required
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.get("/admin")
@admin_required
def admin_dashboard():
    inquiries = Inquiry.query.order_by(Inquiry.created_at.desc()).all()
    messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return render_template("admin.html", inquiries=inquiries, messages=messages)

@app.post("/admin/inquiry/<int:inquiry_id>/status")
@admin_required
def update_inquiry_status(inquiry_id):
    inquiry = db.get_or_404(Inquiry, inquiry_id)
    status = request.form.get("status", "New")
    if status not in {"New", "Contacted", "In Progress", "Completed", "Cancelled"}:
        abort(400)
    inquiry.status = status
    db.session.commit()
    flash("Order status updated.", "success")
    return redirect(url_for("admin_dashboard") + "#orders")

@app.post("/admin/message/<int:message_id>/read")
@admin_required
def mark_message_read(message_id):
    message = db.get_or_404(ContactMessage, message_id)
    message.is_read = True
    db.session.commit()
    return redirect(url_for("admin_dashboard") + "#messages")

@app.errorhandler(413)
def too_large(_error):
    flash("The submitted form is too large.", "error")
    return redirect(url_for("home"))

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
