import math
from fastkml import kml
from pygeoif import geometry

def get_coordinates_from_kml(file_path):
    """استخراج مختصات از یک فایل KML"""
    coordinates = []
    with open(file_path, 'rb') as f:
        doc = f.read()
    
    k = kml.KML()
    k.from_string(doc)
    
    # پیمایش در ساختار KML برای پیدا کردن نقاط
    def extract_coords(features):
        for feature in features:
            if hasattr(feature, 'geometry') and feature.geometry:
                if isinstance(feature.geometry, geometry.Point):
                    # در KML مختصات معمولا به صورت (longitude, latitude) ذخیره می‌شود
                    coordinates.append((feature.geometry.y, feature.geometry.x))
                elif hasattr(feature, 'features'):
                    extract_coords(feature.features())
            elif hasattr(feature, 'features'):
                extract_coords(feature.features())

    extract_coords(k.features())
    return coordinates

def haversine_distance(coord1, coord2):
    """محاسبه فاصله بین دو نقطه بر حسب کیلومتر"""
    lat1, lon1 = coord1
    lat2, lon2 = coord2
    R = 6371  # شعاع زمین به کیلومتر

    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2)**2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c

def find_nearest_pharmacy(user_kml, pharmacy_kml):
    print("در حال خواندن فایل‌ها...")
    user_coords = get_coordinates_from_kml(user_kml)
    pharmacy_coords = get_coordinates_from_kml(pharmacy_kml)

    if not user_coords:
        print("خطا: مختصات کاربر در فایل یافت نشد.")
        return
    if not pharmacy_coords:
        print("خطا: مختصات داروخانه‌ها در فایل یافت نشد.")
        return

    print(f"تعداد نقاط کاربر: {len(user_coords)}")
    print(f"تعداد داروخانه‌ها: {len(pharmacy_coords)}")

    for u_coord in user_coords:
        min_dist = float('inf')
        nearest_pharmacy = None

        for p_coord in pharmacy_coords:
            dist = haversine_distance(u_coord, p_coord)
            if dist < min_dist:
                min_dist = dist
                nearest_pharmacy = p_coord
        
        print(f"\nمختصات کاربر: {u_coord}")
        print(f"نزدیک‌ترین داروخانه: {nearest_pharmacy}")
        print(f"فاصله: {round(min_dist, 3)} کیلومتر")

# --- تنظیم مسیر فایل‌ها ---
# توجه: از r قبل از مسیر استفاده می‌کنیم تا کاراکتر \ با خطا مواجه نشود
path_user = r'D:\daneshgah\pr7\من.kml'  # نام فایل مختصات شما
path_pharmacy = r'D:\daneshgah\pr7\داروخانه.kml' # نام فایل داروخانه‌ها

if __name__ == "__main__":
    try:
        find_nearest_pharmacy(path_user, path_pharmacy)
    except Exception as e:
        print(f"یک خطا رخ داد: {e}")
