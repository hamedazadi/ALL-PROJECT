
<?php

// Get coordinates from URL
if (
    !isset($_GET['x1'], $_GET['y1'], $_GET['x2'], $_GET['y2']) ||
    !is_numeric($_GET['x1']) ||
    !is_numeric($_GET['y1']) ||
    !is_numeric($_GET['x2']) ||
    !is_numeric($_GET['y2'])
) {
    http_response_code(400);
    exit("Error: Please provide valid x1, y1, x2, y2");
}

$x1 = (float) $_GET['x1'];
$y1 = (float) $_GET['y1'];
$x2 = (float) $_GET['x2'];
$y2 = (float) $_GET['y2'];

// Calculate Euclidean distance
$distance = sqrt(
    pow($x2 - $x1, 2) +
    pow($y2 - $y1, 2)
);

// Display result on the same page
echo "<h2>Distance Calculator</h2>";

echo "<p>Point 1: ($x1, $y1)</p>";
echo "<p>Point 2: ($x2, $y2)</p>";

echo "<h3>Distance: " . round($distance, 3) . "</h3>";

?>