import requests
import math
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd

from pathlib import Path


# -----------------------------
# تنظیمات
# -----------------------------

KML_FILE = "location.kml"
RADIUS_KM = 10
TOP_N = 20

OVERPASS_URL = "https://overpass-api.de/api/interpreter"


# -----------------------------
# محاسبه فاصله
# -----------------------------

def haversine(lat1, lon1, lat2, lon2):

    R = 6371

    lat1, lon1, lat2, lon2 = map(
        math.radians,
        [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2)**2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2)**2
    )

    return 2 * R * math.asin(math.sqrt(a))


# -----------------------------
# خواندن KML و KMZ
# -----------------------------

def get_location(filename):

    path = Path(filename)

    if path.suffix.lower() == ".kmz":

        with zipfile.ZipFile(path) as z:
            kml_name = next(
                n for n in z.namelist()
                if n.lower().endswith(".kml")
            )
            root = ET.fromstring(z.read(kml_name))

    else:
        root = ET.parse(filename).getroot()

    for element in root.iter():

        if element.tag.endswith("coordinates"):

            coords = element.text.strip().split()[0]

            lon, lat = map(
                float, coords.split(",")[:2]
            )

            return lat, lon

    raise ValueError("مختصات در فایل پیدا نشد")


# -----------------------------
# دریافت داروخانه ها از OSM
# -----------------------------

def get_pharmacies(lat, lon, radius_km):

    radius_m = radius_km * 1000

    query = f"""
    [out:json][timeout:60];

    (
      nwr(around:{radius_m},{lat},{lon})
        ["amenity"="pharmacy"];

      nwr(around:{radius_m},{lat},{lon})
        ["healthcare"="pharmacy"];
    );

    out center tags;
    """

    response = requests.post(
        OVERPASS_URL,
        data={"data": query},
        timeout=90
    )

    response.raise_for_status()

    data = response.json()

    pharmacies = []
    seen = set()

    for item in data["elements"]:

        key = (item["type"], item["id"])

        if key in seen:
            continue

        seen.add(key)

        if item["type"] == "node":

            p_lat = item["lat"]
            p_lon = item["lon"]

        else:

            center = item.get("center")

            if not center:
                continue

            p_lat = center["lat"]
            p_lon = center["lon"]

        tags = item.get("tags", {})

        pharmacies.append({

            "name": tags.get(
                "name", "داروخانه بدون نام"
            ),

            "latitude": p_lat,
            "longitude": p_lon,

            "phone": tags.get("phone", ""),

            "address": tags.get(
                "addr:street", ""
            ),

            "osm_id": item["id"],
            "osm_type": item["type"]

        })

    return pharmacies


# -----------------------------
# اجرای اصلی
# -----------------------------

def main():

    print("در حال خواندن موقعیت شما...")

    my_lat, my_lon = get_location(KML_FILE)

    print("مختصات شما:", my_lat, my_lon)

    print("در حال دریافت داروخانه ها از OSM...")

    pharmacies = get_pharmacies(
        my_lat,
        my_lon,
        RADIUS_KM
    )

    results = []

    for p in pharmacies:

        d = haversine(
            my_lat,
            my_lon,
            p["latitude"],
            p["longitude"]
        )

        p["distance_km"] = round(d, 3)

        p["google_maps"] = (
            "https://www.google.com/maps/search/?api=1"
            f"&query={p['latitude']},{p['longitude']}"
        )

        results.append(p)

    results.sort(
        key=lambda x: x["distance_km"]
    )

    print("\n" + "=" * 55)
    print("فهرست نزدیک ترین داروخانه ها")
    print("=" * 55)

    for i, p in enumerate(results[:TOP_N], 1):

        print(f"\nرتبه: {i}")
        print("نام:", p["name"])
        print("فاصله:", p["distance_km"], "کیلومتر")
        print("تلفن:", p["phone"] or "ثبت نشده")
        print("آدرس:", p["address"] or "ثبت نشده")
        print("لینک:", p["google_maps"])

    if results:

        df = pd.DataFrame(results)

        df.to_excel(
            "nearest_pharmacies.xlsx",
            index=False
        )

        print("\nفایل Excel ذخیره شد.")

    else:

        print("داروخانه ای در شعاع انتخاب شده پیدا نشد.")


if __name__ == "__main__":

    main()
