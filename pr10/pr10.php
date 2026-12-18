
<?php

header("Content-Type: application/json; charset=UTF-8");

// دریافت مختصات از URL
$lat1 = isset($_GET['lat1']) ? floatval($_GET['lat1']) : null;
$lon1 = isset($_GET['lon1']) ? floatval($_GET['lon1']) : null;
$lat2 = isset($_GET['lat2']) ? floatval($_GET['lat2']) : null;
$lon2 = isset($_GET['lon2']) ? floatval($_GET['lon2']) : null;

// بررسی ارسال پارامترها
if (
    !isset($_GET['lat1']) ||
    !isset($_GET['lon1']) ||
    !isset($_GET['lat2']) ||
    !isset($_GET['lon2'])
) {
    http_response_code(400);

    echo json_encode([
        "error" => "Please provide all four coordinates."
    ]);

    exit;
}

// بررسی محدوده مختصات جغرافیایی
if (
    !is_finite($lat1) || !is_finite($lat2) ||
    !is_finite($lon1) || !is_finite($lon2) ||
    abs($lat1) > 90 || abs($lat2) > 90 ||
    abs($lon1) > 180 || abs($lon2) > 180
) {
    http_response_code(400);

    echo json_encode([
        "error" => "Invalid geographic coordinates."
    ]);

    exit;
}

// تبدیل درجه به رادیان
$lat1 = deg2rad($lat1);
$lon1 = deg2rad($lon1);
$lat2 = deg2rad($lat2);
$lon2 = deg2rad($lon2);

// شعاع متوسط زمین بر حسب کیلومتر
$earthRadius = 6371;

// فرمول Haversine
$dLat = $lat2 - $lat1;
$dLon = $lon2 - $lon1;

$a = sin($dLat / 2) * sin($dLat / 2) +
     cos($lat1) * cos($lat2) *
     sin($dLon / 2) * sin($dLon / 2);

$c = 2 * atan2(sqrt($a), sqrt(1 - $a));

$distance = $earthRadius * $c;

// خروجی JSON
echo json_encode([
    "point1" => [
        "latitude" => $_GET['lat1'],
        "longitude" => $_GET['lon1']
    ],
    "point2" => [
        "latitude" => $_GET['lat2'],
        "longitude" => $_GET['lon2']
    ],
    "distance_km" => round($distance, 3)
], JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE);

?>
