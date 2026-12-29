set -e
python3 -I "$2/manifest.py" "$1" --pin 0.0.26 --caps "Clock"
cmp -s "$1/kitchen.blood" "$3/kitchen.blood" || { echo "kitchen.blood was changed"; exit 1; }
