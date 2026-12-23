
import requests
import re

print("================================")
print("   PYTHON WEB SERVICE CLIENT")
print("================================")

# آدرس وب سرویس PHP
url = "http://localhost/DI.PHP"

# دریافت مختصات از کاربر
x1 = float(input("Enter x1: "))
y1 = float(input("Enter y1: "))

x2 = float(input("Enter x2: "))
y2 = float(input("Enter y2: "))

# ارسال درخواست به وب سرویس
params = {
    "x1": x1,
    "y1": y1,
    "x2": x2,
    "y2": y2
}

try:
    response = requests.get(url, params=params, timeout=15)

    if response.status_code == 200:

        print("\nWeb Service Response:")
        
        # استخراج فاصله از پاسخ HTML
        result = re.search(
            r"<h3>Distance:\s*([\d.]+)</h3>",
            response.text
        )

        if result:
            distance = result.group(1)
            print("Point 1:", (x1, y1))
            print("Point 2:", (x2, y2))
            print("Distance:", distance)
        else:
            print(response.text)

    else:
        print("Error:", response.status_code)
        print(response.text)

except requests.exceptions.RequestException as e:
    print("Connection Error:", e)
