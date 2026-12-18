
import sys
import subprocess
import importlib.util

# کتابخانه‌های موردنیاز
required_packages = {
    "django": "django",
    "pyproj": "pyproj"
}

# بررسی و نصب خودکار کتابخانه‌ها
for module_name, package_name in required_packages.items():

    if importlib.util.find_spec(module_name) is None:

        print(f"Installing {package_name} ...")

        subprocess.check_call([
            sys.executable,
            "-m",
            "pip",
            "install",
            package_name
        ])

        print(f"{package_name} installed successfully!")

print("All required libraries are ready.")

# =================================
# ادامه کد اصلی پروژه
# =================================

import os
import time
import json
import socket
import threading
import webbrowser

from django.conf import settings
from django.core.management import execute_from_command_line
from django.http import JsonResponse, HttpResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from pyproj import Geod



# ==========================================
# 1. Django Settings
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

settings.configure(
    DEBUG=True,
    SECRET_KEY="triangle-api-secret-key",
    ALLOWED_HOSTS=["127.0.0.1", "localhost"],
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
    INSTALLED_APPS=[],
    TEMPLATES=[],
    DEFAULT_CHARSET="utf-8",
)


# ==========================================
# 2. WGS84 Geodetic Calculator
# ==========================================

geod = Geod(ellps="WGS84")


# ==========================================
# 3. Interactive Web Page
# ==========================================

def home(request):

    html = """
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">

    <head>
        <meta charset="UTF-8">
        <title>محاسبه محیط مثلث WGS84</title>

        <style>

            body {
                font-family: Tahoma;
                background: #edf2f7;
                padding: 30px;
            }

            .container {
                background: white;
                max-width: 650px;
                margin: auto;
                padding: 30px;
                border-radius: 12px;
                box-shadow: 0 3px 15px #ccc;
            }

            h2 {
                text-align: center;
                color: #15558a;
            }

            .point {
                background: #f1f5f9;
                padding: 15px;
                margin: 15px 0;
                border-radius: 8px;
            }

            input {
                width: 43%;
                padding: 10px;
                margin: 5px;
                box-sizing: border-box;
            }

            button {
                width: 100%;
                padding: 13px;
                background: #1769aa;
                color: white;
                border: none;
                border-radius: 7px;
                font-size: 17px;
                cursor: pointer;
            }

            button:hover {
                background: #104c7d;
            }

            #result {
                margin-top: 20px;
                padding: 15px;
                background: #e4f5e8;
                border-radius: 8px;
                display: none;
                line-height: 2.2;
            }

            #error {
                color: red;
                margin-top: 15px;
            }

        </style>
    </head>

    <body>

    <div class="container">

        <h2>محاسبه محیط مثلث WGS84</h2>

        <p>مختصات جغرافیایی سه رأس مثلث را وارد کنید:</p>

        <div class="point">
            <h3>نقطه A</h3>

            <input id="latA" type="number" step="any"
                   placeholder="عرض جغرافیایی">

            <input id="lonA" type="number" step="any"
                   placeholder="طول جغرافیایی">
        </div>

        <div class="point">
            <h3>نقطه B</h3>

            <input id="latB" type="number" step="any"
                   placeholder="عرض جغرافیایی">

            <input id="lonB" type="number" step="any"
                   placeholder="طول جغرافیایی">
        </div>

        <div class="point">
            <h3>نقطه C</h3>

            <input id="latC" type="number" step="any"
                   placeholder="عرض جغرافیایی">

            <input id="lonC" type="number" step="any"
                   placeholder="طول جغرافیایی">
        </div>

        <button onclick="calculate()">
            محاسبه محیط مثلث
        </button>

        <div id="result"></div>
        <div id="error"></div>

    </div>

    <script>

    async function calculate() {

        const result = document.getElementById("result");
        const error = document.getElementById("error");

        result.style.display = "none";
        error.innerHTML = "";

        function getValue(id) {

            const value = document.getElementById(id).value;

            if (value.trim() === "") {
                throw new Error("تمام مختصات را وارد کنید.");
            }

            return Number(value);
        }

        try {

            const data = {

                A: {
                    lat: getValue("latA"),
                    lon: getValue("lonA")
                },

                B: {
                    lat: getValue("latB"),
                    lon: getValue("lonB")
                },

                C: {
                    lat: getValue("latC"),
                    lon: getValue("lonC")
                }

            };

            const response = await fetch("/api/perimeter/", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(data)

            });

            const output = await response.json();

            if (!response.ok) {
                throw new Error(output.error || "خطا در محاسبه");
            }

            result.innerHTML = `

                <h3>نتایج محاسبات</h3>

                ضلع AB: ${output.AB_meters} متر<br>

                ضلع BC: ${output.BC_meters} متر<br>

                ضلع CA: ${output.CA_meters} متر<br>

                <hr>

                <b>محیط مثلث:</b>
                ${output.perimeter_meters} متر<br>

                <b>محیط بر حسب کیلومتر:</b>
                ${output.perimeter_kilometers} کیلومتر<br>

                <b>مساحت مثلث:</b>
                ${output.area_square_meters} متر مربع

            `;

            result.style.display = "block";

        }

        catch (e) {

            error.innerHTML = e.message;

        }

    }

    </script>

    </body>
    </html>
    """

    return HttpResponse(html)


# ==========================================
# 4. Web API - Calculate Perimeter
# ==========================================

@csrf_exempt
def calculate_perimeter(request):

    if request.method != "POST":

        return JsonResponse({
            "error": "Only POST method is allowed"
        }, status=405)

    try:

        data = json.loads(request.body)

        A = data["A"]
        B = data["B"]
        C = data["C"]

        points = [A, B, C]

        for point in points:

            lat = float(point["lat"])
            lon = float(point["lon"])

            if not -90 <= lat <= 90:
                raise ValueError("Invalid latitude")

            if not -180 <= lon <= 180:
                raise ValueError("Invalid longitude")

        latA, lonA = float(A["lat"]), float(A["lon"])
        latB, lonB = float(B["lat"]), float(B["lon"])
        latC, lonC = float(C["lat"]), float(C["lon"])

        # Calculate three sides using WGS84

        _, _, AB = geod.inv(lonA, latA, lonB, latB)

        _, _, BC = geod.inv(lonB, latB, lonC, latC)

        _, _, CA = geod.inv(lonC, latC, lonA, latA)

        if min(AB, BC, CA) < 0.001:
            raise ValueError("Triangle vertices must be distinct")

        perimeter = AB + BC + CA

        # Calculate geodesic area

        area, _ = geod.polygon_area_perimeter(
            [lonA, lonB, lonC],
            [latA, latB, latC]
        )

        if abs(area) < 0.01:
            raise ValueError("Points do not form a valid triangle")

        return JsonResponse({

            "coordinate_system": "WGS84",

            "AB_meters": round(AB, 3),

            "BC_meters": round(BC, 3),

            "CA_meters": round(CA, 3),

            "perimeter_meters": round(perimeter, 3),

            "perimeter_kilometers": round(
                perimeter / 1000, 6
            ),

            "area_square_meters": round(abs(area), 3)

        })

    except (
        ValueError,
        KeyError,
        TypeError,
        json.JSONDecodeError,
        AttributeError
    ) as e:

        return JsonResponse({
            "error": str(e)
        }, status=400)


# ==========================================
# 5. URL Configuration
# ==========================================

urlpatterns = [

    path("", home),

    path("api/perimeter/", calculate_perimeter),

]


# ==========================================
# 6. Start Django and Open Browser
# ==========================================

def wait_for_server():

    for _ in range(50):

        try:

            with socket.create_connection(
                ("127.0.0.1", 8000), timeout=1
            ):
                webbrowser.open(
                    "http://127.0.0.1:8000/"
                )
                return

        except OSError:

            time.sleep(0.2)


if __name__ == "__main__":

    print("Starting Triangle WGS84 Web API...")

    threading.Thread(
        target=wait_for_server,
        daemon=True
    ).start()

    execute_from_command_line([
        "main.py",
        "runserver",
        "127.0.0.1:8000",
        "--noreload"
    ])
