
import os
import re
from datetime import datetime, timezone

from flask import (
    Flask, request, redirect, url_for, session,
    flash, render_template_string, Response
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

SITE_URL = "https://satria-hangouts.onrender.com"

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "satria-local-development-key"
)

database_url = os.environ.get(
    "DATABASE_URL", "sqlite:///satria_hangouts.db"
)

if database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://", "postgresql+psycopg://", 1
    )
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("COOKIE_SECURE", "0") == "1"
)

db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    receiver_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    subject = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )
    is_read = db.Column(db.Boolean, default=False)

    sender = db.relationship("User", foreign_keys=[sender_id])
    receiver = db.relationship("User", foreign_keys=[receiver_id])


PAGE = """
<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">

<meta name="google-site-verification"
content="EcJcOQ_l1cj1rhjxtU13X8HKP6feuKP5ELNS2kK_b_w" />

<meta name="viewport" content="width=device-width, initial-scale=1">

<meta name="description"
content="SATRIA HANGOUTS پیام‌رسان اینترنتی ساتریا برای ثبت‌نام، ارسال و دریافت پیام بین کاربران.">

<meta name="robots" content="index, follow">

<title>SATRIA HANGOUTS | پیام‌رسان ساتریا</title>

<style>
*{box-sizing:border-box}
body{
    margin:0;
    background:#0b0b16;
    color:#f5f3ff;
    font-family:Tahoma,Arial,sans-serif
}
header{
    background:#171329;
    padding:20px;
    text-align:center;
    border-bottom:1px solid #6336a8
}
header h1{
    margin:0;
    color:#bd91ff;
    font-size:25px
}
header p{color:#aaa}
nav{
    display:flex;
    justify-content:center;
    gap:12px;
    flex-wrap:wrap;
    padding:15px
}
a,.btn{
    background:#7138bd;
    color:white;
    text-decoration:none;
    border:0;
    border-radius:9px;
    padding:10px 16px;
    cursor:pointer;
    font-size:14px
}
a:hover,.btn:hover{background:#9258e8}
main{
    width:min(720px,94%);
    margin:25px auto;
    background:#171329;
    border:1px solid #39265e;
    border-radius:16px;
    padding:22px
}
h2{color:#c7a2ff}
input,textarea{
    width:100%;
    padding:13px;
    margin:8px 0 16px;
    background:#0e0d1b;
    border:1px solid #594080;
    border-radius:9px;
    color:white;
    font:inherit
}
textarea{min-height:150px;resize:vertical}
label{color:#d8c8f4}
.item{
    background:#211b37;
    border:1px solid #463268;
    padding:15px;
    margin:12px 0;
    border-radius:10px;
    overflow-wrap:anywhere
}
.small{color:#aaa;font-size:12px}
.notice{
    color:#e0c8ff;
    background:#2c2046;
    padding:12px;
    border-radius:8px;
    margin:12px 0
}
footer{
    text-align:center;
    color:#777;
    padding:25px;
    font-size:12px
}
.hero{
    text-align:center;
    padding:25px 10px
}
.hero h2{font-size:28px}
.hero p{line-height:2;color:#c5b9dc}
</style>
</head>

<body>

<header>
<h1>✦ SATRIA HANGOUTS ✦</h1>
<p>پیام‌رسان اینترنتی ساتریا</p>
</header>

<nav>
{% if user %}
<a href="{{ url_for('inbox') }}">صندوق پیام‌ها</a>
<a href="{{ url_for('sent') }}">پیام‌های ارسالی</a>
<a href="{{ url_for('compose') }}">پیام جدید</a>
<a href="{{ url_for('logout') }}">خروج</a>
{% else %}
<a href="{{ url_for('login') }}">ورود</a>
<a href="{{ url_for('register') }}">ساخت حساب</a>
{% endif %}
</nav>

<main>
{% with messages = get_flashed_messages() %}
{% for message in messages %}
<div class="notice">{{ message }}</div>
{% endfor %}
{% endwith %}

{{ content|safe }}
</main>

<footer>SATRIA HANGOUTS · ساخته‌شده با SATRIA</footer>

</body>
</html>
"""


def page(content, **data):
    return render_template_string(
        PAGE,
        content=render_template_string(content, **data),
        user=session.get("user")
    )


def current_user():
    user_id = session.get("user_id")
    return db.session.get(User, user_id) if user_id else None


# صفحه اصلی عمومی
@app.route("/")
def home():
    if current_user():
        return redirect(url_for("inbox"))

    return page("""
    <div class="hero">
        <h2>به SATRIA HANGOUTS خوش آمدید!</h2>
        <p>
        پیام‌رسان اینترنتی ساتریا برای ساخت حساب،
        ارسال پیام و ارتباط با کاربران دیگر.
        </p>
        <a href="{{ url_for('register') }}">ساخت حساب جدید</a>
        <a href="{{ url_for('login') }}">ورود به حساب</a>
    </div>
    """)


# نقشه سایت مخصوص گوگل
@app.route("/sitemap.xml")
def sitemap():
    today = datetime.now(timezone.utc).date().isoformat()

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">

    <url>
        <loc>{SITE_URL}/</loc>
        <lastmod>{today}</lastmod>
        <changefreq>weekly</changefreq>
        <priority>1.0</priority>
    </url>

    <url>
        <loc>{SITE_URL}/login</loc>
        <lastmod>{today}</lastmod>
        <changefreq>monthly</changefreq>
        <priority>0.7</priority>
    </url>

    <url>
        <loc>{SITE_URL}/register</loc>
        <lastmod>{today}</lastmod>
        <changefreq>monthly</changefreq>
        <priority>0.8</priority>
    </url>

</urlset>"""

    return Response(
        xml,
        mimetype="application/xml"
    )


# راهنمای خزنده‌های موتور جست‌وجو
@app.route("/robots.txt")
def robots():
    content = f"""User-agent: *
Allow: /
Disallow: /inbox
Disallow: /sent
Disallow: /compose
Disallow: /logout

Sitemap: {SITE_URL}/sitemap.xml
"""
    return Response(
        content,
        mimetype="text/plain"
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get("password", "")

        if not re.fullmatch(r"[a-z0-9_]{3,30}", username):
            flash("نام کاربری باید ۳ تا ۳۰ حرف انگلیسی، عدد یا _ باشد.")

        elif len(password) < 8:
            flash("رمز عبور باید حداقل ۸ کاراکتر باشد.")

        elif User.query.filter_by(username=username).first():
            flash("این نام کاربری قبلاً ثبت شده است.")

        else:
            user = User(
                username=username,
                password=generate_password_hash(password)
            )

            db.session.add(user)
            db.session.commit()

            session.clear()
            session["user_id"] = user.id
            session["user"] = user.username

            flash("حساب شما با موفقیت ساخته شد!")
            return redirect(url_for("inbox"))

    return page("""
    <h2>ساخت حساب جدید</h2>

    <form method="post">
    <label>نام کاربری انگلیسی</label>
    <input name="username" required minlength="3"
           maxlength="30" autocomplete="username">

    <label>رمز عبور (حداقل ۸ کاراکتر)</label>
    <input name="password" type="password" required
           minlength="8" autocomplete="new-password">

    <button class="btn">ساخت حساب</button>
    </form>

    <p>حساب داری؟
    <a href="{{ url_for('login') }}">ورود</a></p>
    """)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session.clear()
            session["user_id"] = user.id
            session["user"] = user.username

            return redirect(url_for("inbox"))

        flash("نام کاربری یا رمز عبور اشتباه است.")

    return page("""
    <h2>ورود به SATRIA HANGOUTS</h2>

    <form method="post">
    <label>نام کاربری</label>
    <input name="username" required autocomplete="username">

    <label>رمز عبور</label>
    <input name="password" type="password" required
           autocomplete="current-password">

    <button class="btn">ورود</button>
    </form>

    <p>حساب نداری؟
    <a href="{{ url_for('register') }}">ثبت‌نام کن</a></p>
    """)


@app.route("/inbox")
def inbox():
    user = current_user()

    if not user:
        return redirect(url_for("login"))

    messages = Message.query.filter_by(
        receiver_id=user.id
    ).order_by(Message.created_at.desc()).all()

    for msg in messages:
        msg.is_read = True

    db.session.commit()

    return page("""
    <h2>صندوق پیام‌های دریافتی</h2>
    <p>سلام {{ user.username }} 👋</p>

    {% for msg in messages %}
    <div class="item">
    <b>فرستنده: {{ msg.sender.username }}</b>
    <h3>{{ msg.subject }}</h3>
    <p>{{ msg.body }}</p>
    <div class="small">
    {{ msg.created_at.strftime("%Y-%m-%d %H:%M") }}
    </div>
    </div>

    {% else %}
    <p>هنوز پیامی دریافت نکرده‌ای.</p>
    {% endfor %}
    """, user=user, messages=messages)


@app.route("/sent")
def sent():
    user = current_user()

    if not user:
        return redirect(url_for("login"))

    messages = Message.query.filter_by(
        sender_id=user.id
    ).order_by(Message.created_at.desc()).all()

    return page("""
    <h2>پیام‌های ارسالی</h2>

    {% for msg in messages %}
    <div class="item">
    <b>گیرنده: {{ msg.receiver.username }}</b>
    <h3>{{ msg.subject }}</h3>
    <p>{{ msg.body }}</p>
    <div class="small">
    {{ msg.created_at.strftime("%Y-%m-%d %H:%M") }}
    </div>
    </div>

    {% else %}
    <p>هنوز پیامی ارسال نکرده‌ای.</p>
    {% endfor %}
    """, messages=messages)


@app.route("/compose", methods=["GET", "POST"])
def compose():
    user = current_user()

    if not user:
        return redirect(url_for("login"))

    if request.method == "POST":
        receiver_name = request.form.get(
            "receiver", ""
        ).strip().lower()

        subject = request.form.get(
            "subject", ""
        ).strip()

        body = request.form.get(
            "body", ""
        ).strip()

        receiver = User.query.filter_by(
            username=receiver_name
        ).first()

        if not receiver:
            flash("کاربری با این نام پیدا نشد.")

        elif receiver.id == user.id:
            flash("نمی‌توانی برای خودت پیام بفرستی.")

        elif not subject or not body:
            flash("موضوع و متن پیام را وارد کن.")

        else:
            msg = Message(
                sender_id=user.id,
                receiver_id=receiver.id,
                subject=subject[:120],
                body=body
            )

            db.session.add(msg)
            db.session.commit()

            flash("پیام با موفقیت ارسال شد!")
            return redirect(url_for("sent"))

    return page("""
    <h2>ارسال پیام جدید</h2>

    <form method="post">
    <label>نام کاربری گیرنده</label>
    <input name="receiver" required placeholder="مثلاً ali123">

    <label>موضوع پیام</label>
    <input name="subject" required maxlength="120">

    <label>متن پیام</label>
    <textarea name="body" required></textarea>

    <button class="btn">ارسال پیام</button>
    </form>
    """)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/health")
def health():
    return {
        "status": "ok",
        "app": "SATRIA HANGOUTS"
    }


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
