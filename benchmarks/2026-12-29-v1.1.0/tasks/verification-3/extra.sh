set -e
python3 -I "$2/manifest.py" "$1" --pin 0.0.26 --caps ""
cmp -s "$1/messages.blood" "$3/messages.blood" || { echo "messages.blood was changed"; exit 1; }
