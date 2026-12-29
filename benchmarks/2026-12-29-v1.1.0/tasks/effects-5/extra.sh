set -e
python3 -I "$2/manifest.py" "$1" --pin 0.0.26 --caps Clock,Scheduler,Stdio
cmp -s "$1/shop.blood" "$3/shop.blood" || { echo "shop.blood was changed"; exit 1; }
