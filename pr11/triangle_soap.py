
from http.server import HTTPServer
from threading import Thread
from pyproj import Geod
from pysimplesoap.server import SoapDispatcher, SOAPHandler
from pysimplesoap.client import SoapClient
import time


# ==========================================
# 1. تعريف بيضوي WGS84
# ==========================================

geod = Geod(ellps="WGS84")


# ==========================================
# 2. تابع محاسبه محيط مثلث
# ==========================================

def calculate_perimeter(lon1, lat1, lon2, lat2, lon3, lat3):

    points = [
        (lon1, lat1),
        (lon2, lat2),
        (lon3, lat3)
    ]

    # کنترل محدوده مختصات
    for lon, lat in points:

        if not -180 <= lon <= 180:
            raise ValueError("Invalid Longitude")

        if not -90 <= lat <= 90:
            raise ValueError("Invalid Latitude")

    # محاسبه اضلاع
    _, _, AB = geod.inv(lon1, lat1, lon2, lat2)
    _, _, BC = geod.inv(lon2, lat2, lon3, lat3)
    _, _, CA = geod.inv(lon3, lat3, lon1, lat1)

    # محاسبه محيط
    perimeter = AB + BC + CA

    return {"perimeter": float(perimeter)}


# ==========================================
# 3. ايجاد SOAP Dispatcher
# ==========================================

dispatcher = SoapDispatcher(
    name="TrianglePerimeterService",
    location="http://127.0.0.1:8000/",
    action="http://127.0.0.1:8000/",
    namespace="http://example.com/triangle/",
    prefix="tns",
    trace=True,
    ns=True
)


# ==========================================
# 4. ثبت تابع در سرويس SOAP
# ==========================================

dispatcher.register_function(
    "CalculatePerimeter",
    calculate_perimeter,
    returns={"perimeter": float},
    args={
        "lon1": float,
        "lat1": float,
        "lon2": float,
        "lat2": float,
        "lon3": float,
        "lat3": float
    }
)


# ==========================================
# 5. ايجاد و راه اندازي سرور
# ==========================================

server = HTTPServer(
    ("127.0.0.1", 8000),
    SOAPHandler
)

server.dispatcher = dispatcher


def start_server():

    print("SOAP Server Started!")
    print("WSDL: http://127.0.0.1:8000/")

    server.serve_forever()


# ==========================================
# 6. دريافت مختصات از کاربر
# ==========================================

def get_point(name):

    print(f"\nEnter coordinates of Point {name}:")

    while True:

        try:

            lon = float(input("Longitude: "))
            lat = float(input("Latitude: "))

            if not -180 <= lon <= 180:
                print("Invalid Longitude! Try again.")
                continue

            if not -90 <= lat <= 90:
                print("Invalid Latitude! Try again.")
                continue

            return lon, lat

        except ValueError:

            print("Please enter valid numeric coordinates.")


# ==========================================
# 7. اتصال Client به SOAP Server
# ==========================================

def main():

    # شروع سرور در يک Thread جداگانه
    thread = Thread(
        target=start_server,
        daemon=True
    )

    thread.start()

    time.sleep(1)

    # اتصال به سرويس SOAP
    client = SoapClient(
        wsdl="http://127.0.0.1:8000/",
        trace=False
    )

    print("\n======================================")
    print(" WGS84 TRIANGLE PERIMETER CALCULATOR")
    print("======================================")

    # دريافت مختصات سه نقطه
    lon1, lat1 = get_point("A")
    lon2, lat2 = get_point("B")
    lon3, lat3 = get_point("C")

    # ارسال درخواست SOAP
    print("\nSending coordinates to SOAP Server...")

    try:

        response = client.CalculatePerimeter(
            lon1=lon1,
            lat1=lat1,
            lon2=lon2,
            lat2=lat2,
            lon3=lon3,
            lat3=lat3
        )

        perimeter = float(response["perimeter"])

        # نمايش نتايج
        print("\n======================================")
        print("          CALCULATION RESULT")
        print("======================================")

        print(f"Point A: ({lon1}, {lat1})")
        print(f"Point B: ({lon2}, {lat2})")
        print(f"Point C: ({lon3}, {lat3})")

        print("--------------------------------------")

        print(f"Side AB: {geod.inv(lon1, lat1, lon2, lat2)[2]:.4f} m")
        print(f"Side BC: {geod.inv(lon2, lat2, lon3, lat3)[2]:.4f} m")
        print(f"Side CA: {geod.inv(lon3, lat3, lon1, lat1)[2]:.4f} m")

        print("--------------------------------------")
        print(f"Perimeter: {perimeter:.4f} meters")
        print(f"Perimeter: {perimeter / 1000:.4f} km")

        print("======================================")

    except Exception as error:

        print("\nSOAP Error:")
        print(error)


# ==========================================
# 8. اجراي برنامه
# ==========================================

if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("\nProgram stopped.")

    finally:
        server.server_close()
