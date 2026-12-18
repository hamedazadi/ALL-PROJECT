
import json
import sqlite3
import hashlib
import secrets
import threading
import webbrowser

from pathlib import Path

from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from django.core.management import execute_from_command_line


# ==================================================
# 1. Django Configuration
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "users.db"

if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY=secrets.token_hex(32),
        ALLOWED_HOSTS=["127.0.0.1", "localhost"],
        ROOT_URLCONF=__name__,
        MIDDLEWARE=[],
        INSTALLED_APPS=[],
        DEFAULT_CHARSET="utf-8"
    )


# ==================================================
# 2. SQLite Connection (Without ORM)
# ==================================================

def get_connection():

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 5000")

    return connection


# ==================================================
# 3. Create Database and Table
# ==================================================

def create_database():

    connection = get_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT NOT NULL COLLATE NOCASE UNIQUE,

                password TEXT NOT NULL,

                created_at DATETIME DEFAULT CURRENT_TIMESTAMP

            )
        """)

        connection.commit()

    finally:
        connection.close()


# ==================================================
# 4. Password Hashing
# ==================================================

def hash_password(password):

    salt = secrets.token_bytes(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    return salt.hex() + "$" + hashed.hex()


def verify_password(password, stored_password):

    salt_hex, hash_hex = stored_password.split("$")

    salt = bytes.fromhex(salt_hex)

    new_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600000
    )

    return secrets.compare_digest(
        new_hash.hex(),
        hash_hex
    )


# ==================================================
# 5. Read JSON Data
# ==================================================

def get_json_data(request):

    try:

        data = json.loads(request.body.decode("utf-8"))

        if isinstance(data, dict):
            return data

        return None

    except (json.JSONDecodeError, UnicodeDecodeError):

        return None


# ==================================================
# 6. Registration API
# ==================================================

@csrf_exempt
def register(request):

    if request.method != "POST":

        return JsonResponse({
            "success": False,
            "message": "POST method required"
        }, status=405)

    data = get_json_data(request)

    if data is None:

        return JsonResponse({
            "success": False,
            "message": "Invalid JSON"
        }, status=400)

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):

        return JsonResponse({
            "success": False,
            "message": "Username and password must be strings"
        }, status=400)

    username = username.strip()

    if len(username) < 3 or len(username) > 50:

        return JsonResponse({
            "success": False,
            "message": "Username must be 3 to 50 characters"
        }, status=400)

    if len(password) < 8:

        return JsonResponse({
            "success": False,
            "message": "Password must contain at least 8 characters"
        }, status=400)

    password_hash = hash_password(password)

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO users (username, password)
            VALUES (?, ?)
            """,
            (username, password_hash)
        )

        connection.commit()

        return JsonResponse({
            "success": True,
            "message": "Registration successful"
        }, status=201)

    except sqlite3.IntegrityError:

        return JsonResponse({
            "success": False,
            "message": "Username already exists"
        }, status=409)

    finally:
        connection.close()


# ==================================================
# 7. Login API
# ==================================================

@csrf_exempt
def login(request):

    if request.method != "POST":

        return JsonResponse({
            "success": False,
            "message": "POST method required"
        }, status=405)

    data = get_json_data(request)

    if data is None:

        return JsonResponse({
            "success": False,
            "message": "Invalid JSON"
        }, status=400)

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):

        return JsonResponse({
            "success": False,
            "message": "Username and password are required"
        }, status=400)

    connection = get_connection()

    try:

        user = connection.execute(
            """
            SELECT id, username, password
            FROM users
            WHERE username = ?
            """,
            (username.strip(),)
        ).fetchone()

        if user and verify_password(password, user["password"]):

            return JsonResponse({
                "success": True,
                "message": "Login successful",
                "user": {
                    "id": user["id"],
                    "username": user["username"]
                }
            })

        return JsonResponse({
            "success": False,
            "message": "Invalid username or password"
        }, status=401)

    finally:
        connection.close()


# ==================================================
# 8. Registration and Login Web Page
# ==================================================

def home_page(request):

    html = """
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1">

        <title>سیستم ثبت نام و ورود</title>

        <style>

            * {
                box-sizing: border-box;
            }

            body {
                margin: 0;
                font-family: Tahoma, Arial;
                background: linear-gradient(135deg, #dbeafe, #eff6ff);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
            }

            .container {
                background: white;
                width: 380px;
                max-width: 92%;
                padding: 30px;
                border-radius: 16px;
                box-shadow: 0 8px 30px rgba(0,0,0,0.12);
            }

            h2 {
                text-align: center;
                color: #1e40af;
                margin-bottom: 25px;
            }

            .tabs {
                display: flex;
                gap: 10px;
                margin-bottom: 20px;
            }

            .tabs button {
                flex: 1;
                background: #e5e7eb;
                color: #333;
            }

            .tabs button.active {
                background: #2563eb;
                color: white;
            }

            input {
                width: 100%;
                padding: 13px;
                margin: 10px 0;
                border: 1px solid #d1d5db;
                border-radius: 8px;
                font-size: 14px;
            }

            button {
                width: 100%;
                padding: 13px;
                margin-top: 12px;
                border: none;
                border-radius: 8px;
                background: #2563eb;
                color: white;
                font-size: 15px;
                cursor: pointer;
            }

            button:hover {
                background: #1d4ed8;
            }

            .message {
                margin-top: 18px;
                text-align: center;
                font-size: 14px;
                line-height: 1.8;
            }

            .hidden {
                display: none;
            }

            .logout {
                background: #dc2626;
            }

            .logout:hover {
                background: #b91c1c;
            }

        </style>

    </head>

    <body>

        <div class="container">

            <h2>سیستم کاربران</h2>

            <div class="tabs">

                <button id="registerTab"
                        class="active"
                        onclick="showRegister()">
                    ثبت نام
                </button>

                <button id="loginTab"
                        onclick="showLogin()">
                    ورود
                </button>

            </div>


            <!-- Registration Form -->

            <div id="registerForm">

                <h3>ایجاد حساب کاربری</h3>

                <input
                    type="text"
                    id="regUsername"
                    placeholder="نام کاربری">

                <input
                    type="password"
                    id="regPassword"
                    placeholder="رمز عبور (حداقل 8 کاراکتر)">

                <button onclick="registerUser()">
                    ثبت نام
                </button>

            </div>


            <!-- Login Form -->

            <div id="loginForm" class="hidden">

                <h3>ورود به حساب کاربری</h3>

                <input
                    type="text"
                    id="loginUsername"
                    placeholder="نام کاربری">

                <input
                    type="password"
                    id="loginPassword"
                    placeholder="رمز عبور">

                <button onclick="loginUser()">
                    ورود
                </button>

            </div>


            <!-- Result -->

            <div id="result" class="message"></div>

            <div id="welcome" class="hidden">

                <h3 id="welcomeText"></h3>

                <button class="logout"
                        onclick="logoutUser()">
                    خروج از حساب
                </button>

            </div>

        </div>


        <script>

            function showRegister() {

                document.getElementById("registerForm")
                    .classList.remove("hidden");

                document.getElementById("loginForm")
                    .classList.add("hidden");

                document.getElementById("welcome")
                    .classList.add("hidden");

                document.getElementById("registerTab")
                    .classList.add("active");

                document.getElementById("loginTab")
                    .classList.remove("active");

                document.getElementById("result").innerText = "";
            }


            function showLogin() {

                document.getElementById("registerForm")
                    .classList.add("hidden");

                document.getElementById("loginForm")
                    .classList.remove("hidden");

                document.getElementById("welcome")
                    .classList.add("hidden");

                document.getElementById("loginTab")
                    .classList.add("active");

                document.getElementById("registerTab")
                    .classList.remove("active");

                document.getElementById("result").innerText = "";
            }


            async function sendRequest(url, username, password) {

                const response = await fetch(url, {

                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        username: username,
                        password: password
                    })

                });

                const data = await response.json();

                return {
                    status: response.status,
                    data: data
                };
            }


            async function registerUser() {

                const username =
                    document.getElementById("regUsername").value;

                const password =
                    document.getElementById("regPassword").value;

                const result =
                    document.getElementById("result");

                result.style.color = "#333";
                result.innerText = "در حال ثبت نام...";

                try {

                    const response = await sendRequest(
                        "/api/register/",
                        username,
                        password
                    );

                    result.style.color =
                        response.data.success ? "green" : "red";

                    result.innerText = response.data.message;

                    if (response.data.success) {

                        document.getElementById("loginUsername").value =
                            username;

                        document.getElementById("loginPassword").value =
                            "";

                        document.getElementById("regUsername").value = "";
                        document.getElementById("regPassword").value = "";

                    }

                } catch (error) {

                    result.style.color = "red";
                    result.innerText = "خطا در ارتباط با سرور";

                }

            }


            async function loginUser() {

                const username =
                    document.getElementById("loginUsername").value;

                const password =
                    document.getElementById("loginPassword").value;

                const result =
                    document.getElementById("result");

                result.style.color = "#333";
                result.innerText = "در حال بررسی اطلاعات...";

                try {

                    const response = await sendRequest(
                        "/api/login/",
                        username,
                        password
                    );

                    if (response.data.success) {

                        document.getElementById("loginForm")
                            .classList.add("hidden");

                        document.getElementById("registerForm")
                            .classList.add("hidden");

                        document.getElementById("registerTab")
                            .classList.add("hidden");

                        document.getElementById("loginTab")
                            .classList.add("hidden");

                        document.getElementById("welcome")
                            .classList.remove("hidden");

                        document.getElementById("welcomeText").innerText =
                            "خوش آمدید " +
                            response.data.user.username;

                        result.innerText = "";

                    } else {

                        result.style.color = "red";
                        result.innerText = response.data.message;

                    }

                } catch (error) {

                    result.style.color = "red";
                    result.innerText = "خطا در ارتباط با سرور";

                }

            }


            function logoutUser() {

                document.getElementById("welcome")
                    .classList.add("hidden");

                document.getElementById("registerTab")
                    .classList.remove("hidden");

                document.getElementById("loginTab")
                    .classList.remove("hidden");

                document.getElementById("loginUsername").value = "";
                document.getElementById("loginPassword").value = "";

                showLogin();

            }

        </script>

    </body>
    </html>
    """

    return HttpResponse(html)


# ==================================================
# 9. URL Configuration
# ==================================================

urlpatterns = [

    path("", home_page),

    path("api/register/", register),

    path("api/login/", login),

]


# ==================================================
# 10. Run Server and Open Browser Automatically
# ==================================================

if __name__ == "__main__":

    create_database()

    print("\n===================================")
    print("LOGIN WEB API STARTED")
    print("Database: users.db")
    print("Website: http://127.0.0.1:8000/")
    print("Register API: /api/register/")
    print("Login API: /api/login/")
    print("===================================\n")

    threading.Timer(
        1.5,
        lambda: webbrowser.open(
            "http://127.0.0.1:8000/"
        )
    ).start()

    execute_from_command_line([
        "login_api.py",
        "runserver",
        "127.0.0.1:8000"
    ])
