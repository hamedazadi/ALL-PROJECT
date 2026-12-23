import os
import json
import hmac
import hashlib
import secrets
import sqlite3
import threading
import time
import webbrowser
from pathlib import Path

from django.conf import settings

# ------------------------------------------------------------
# تنظیمات پروژه: همه‌چیز در همین فایل است.
# نیازمندی‌ها: pip install django waitress
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "users.db"
HOST = "127.0.0.1"
PORT = 8000

settings.configure(
    DEBUG=True,
    SECRET_KEY=os.environ.get("DJANGO_SECRET_KEY", "change-this-secret-key"),
    ROOT_URLCONF=__name__,
    ALLOWED_HOSTS=["*"],
    MIDDLEWARE=[],
    DEFAULT_CHARSET="utf-8",
)

import django
django.setup()

from django.http import JsonResponse, HttpResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000
    ).hex()
    return f"{salt}${digest}"


def verify_password(password, stored):
    try:
        salt, expected = stored.split("$", 1)
        actual = hash_password(password, salt).split("$", 1)[1]
        return hmac.compare_digest(actual, expected)
    except (ValueError, AttributeError):
        return False


def create_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


def read_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


@csrf_exempt
def register(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "Use POST"}, status=405)

    data = read_json(request)
    if data is None:
        return JsonResponse({"success": False, "message": "Invalid JSON"}, status=400)

    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    if not username or not password:
        return JsonResponse(
            {"success": False, "message": "username and password are required"},
            status=400,
        )
    if len(password) < 6:
        return JsonResponse(
            {"success": False, "message": "Password must be at least 6 characters"},
            status=400,
        )

    try:
        with get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, hash_password(password)),
            )
            user_id = cursor.lastrowid
        return JsonResponse({
            "success": True,
            "message": "Registration successful. Now login to receive a token.",
            "data": {"user_id": user_id, "username": username},
        }, status=201)
    except sqlite3.IntegrityError:
        return JsonResponse(
            {"success": False, "message": "This username already exists"},
            status=409,
        )


@csrf_exempt
def login(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "Use POST"}, status=405)

    data = read_json(request)
    if data is None:
        return JsonResponse({"success": False, "message": "Invalid JSON"}, status=400)

    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    with get_connection() as conn:
        user = conn.execute(
            "SELECT id, username, password FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if not user or not verify_password(password, user["password"]):
            return JsonResponse(
                {"success": False, "message": "Invalid username or password"},
                status=401,
            )

        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        conn.execute(
            "INSERT INTO user_tokens (user_id, token_hash) VALUES (?, ?)",
            (user["id"], token_hash),
        )

    return JsonResponse({
        "success": True,
        "message": "Login successful",
        "token": token,
        "data": {"user_id": user["id"], "username": user["username"]},
    })


def get_authenticated_user(request, conn):
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[7:].strip()
    if not token:
        return None

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    row = conn.execute("""
        SELECT users.id, users.username
        FROM user_tokens
        JOIN users ON users.id = user_tokens.user_id
        WHERE user_tokens.token_hash = ?
        ORDER BY user_tokens.id DESC
        LIMIT 1
    """, (token_hash,)).fetchone()
    return row


def protected_response(request, information):
    if request.method != "GET":
        return JsonResponse({"success": False, "message": "Use GET"}, status=405)

    with get_connection() as conn:
        user = get_authenticated_user(request, conn)

    if not user:
        return JsonResponse(
            {"success": False, "message": "Missing or invalid token"},
            status=401,
        )

    return JsonResponse({
        "success": True,
        "message": "Authorized access",
        "data": information,
        "user": {"user_id": user["id"], "username": user["username"]},
    })


def get_info(request):
    return protected_response(
        request,
        {"information": "This is the protected information."},
    )


def get_custom_info(request):
    # اطلاعات دلخواهی که از قبل روی سرور تعریف شده است.
    custom_information = {
        "university": "دانشگاه نمونه",
        "project": "احراز هویت توکنی",
        "developer": "HAMED",
        "version": "1.0",
        "description": "این اطلاعات از سرور دریافت می‌شود.",
    }
    return protected_response(request, custom_information)


HOME_HTML = r"""
<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>سامانه ثبت‌نام و احراز هویت توکنی</title>
<style>
body{font-family:tahoma,Arial;background:#f3f5f8;margin:0;padding:28px;color:#222}
main{max-width:850px;margin:auto;background:white;padding:25px;border-radius:14px;box-shadow:0 4px 18px #0001}
h2{margin-top:0;color:#183b66}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
section{border:1px solid #ddd;border-radius:10px;padding:16px}
input{box-sizing:border-box;width:100%;padding:11px;margin:7px 0;border:1px solid #bbb;border-radius:7px}
button{padding:11px 18px;border:0;border-radius:7px;background:#1769aa;color:white;cursor:pointer;margin:5px 0}
pre{direction:ltr;text-align:left;white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f3f5;padding:12px;border-radius:8px}
.note{line-height:2;color:#555}
@media(max-width:650px){.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<main>
<h2>سامانه ثبت‌نام و احراز هویت توکنی</h2>
<p class="note">ابتدا ثبت‌نام کنید، سپس وارد شوید. پس از ورود، توکن ساخته می‌شود و برای دریافت اطلاعات محافظت‌شده استفاده خواهد شد.</p>
<div class="grid">
<section>
<h3>ثبت‌نام</h3>
<input id="reguser" placeholder="نام کاربری">
<input id="regpass" type="password" placeholder="رمز عبور (حداقل ۶ نویسه)">
<button onclick="registerUser()">ثبت‌نام</button>
</section>
<section>
<h3>ورود و دریافت توکن</h3>
<input id="loginuser" placeholder="نام کاربری">
<input id="loginpass" type="password" placeholder="رمز عبور">
<button onclick="loginUser()">ورود و دریافت توکن</button>
</section>
</div>
<section style="margin-top:18px">
<h3>دریافت اطلاعات با توکن</h3>
<button onclick="getCustomInfo()">دریافت اطلاعات دلخواه سرور</button>
<button onclick="getBasicInfo()">دریافت اطلاعات محافظت‌شده</button>
<p>توکن فعلی:</p><pre id="token">هنوز توکنی دریافت نشده است.</pre>
</section>
<h3>نتیجه</h3><pre id="result">منتظر عملیات...</pre>
</main>
<script>
let currentToken = "";
async function send(url, method, body=null) {
  const options = {method, headers: {"Content-Type":"application/json"}};
  if (body) options.body = JSON.stringify(body);
  if (currentToken) options.headers.Authorization = "Bearer " + currentToken;
  const response = await fetch(url, options);
  const data = await response.json();
  document.getElementById("result").textContent =
    "HTTP " + response.status + "\\n" + JSON.stringify(data, null, 2);
  return data;
}
async function registerUser() {
  await send("/api/register/", "POST", {
    username: document.getElementById("reguser").value,
    password: document.getElementById("regpass").value
  });
}
async function loginUser() {
  const data = await send("/api/login/", "POST", {
    username: document.getElementById("loginuser").value,
    password: document.getElementById("loginpass").value
  });
  if (data.success && data.token) {
    currentToken = data.token;
    document.getElementById("token").textContent = currentToken;
  }
}
async function getCustomInfo() { await send("/api/custom-info/", "GET"); }
async function getBasicInfo() { await send("/api/info/", "GET"); }
</script>
</body>
</html>
"""


def home(request):
    return HttpResponse(HOME_HTML, content_type="text/html; charset=utf-8")


urlpatterns = [
    path("", home),
    path("api/register/", register),
    path("api/login/", login),
    path("api/info/", get_info),
    path("api/custom-info/", get_custom_info),
]


if __name__ == "__main__":
    create_database()
    try:
        from waitress import serve
    except ImportError:
        raise SystemExit(
            "Waitress نصب نیست. در CMD اجرا کنید: python -m pip install django waitress"
        )

    url = f"http://{HOST}:{PORT}/"
    threading.Thread(target=lambda: (time.sleep(1), webbrowser.open(url)), daemon=True).start()
    print("Server started:", url)
    print("Registration API:  POST", url + "api/register/")
    print("Login API:         POST", url + "api/login/")
    print("Protected info:    GET  ", url + "api/info/")
    print("Custom info:       GET  ", url + "api/custom-info/")
    print("Database:", DB_PATH)
    from django.core.wsgi import get_wsgi_application
    application = get_wsgi_application()
    serve(application, host=HOST, port=PORT)
