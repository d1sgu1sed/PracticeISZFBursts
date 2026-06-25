NF == 0 { next }
$1 > 10.0 { exit }
$1 >= 1.0 {
    y_idx = idx % 2048
    if (y_idx == 0 && idx > 0) { print "" }
    print $1, y_idx, $2/1e6, $5
    idx++
}