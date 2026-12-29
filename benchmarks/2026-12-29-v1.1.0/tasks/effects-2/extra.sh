set -e
python3 -I "$2/manifest.py" "$1" --pin 0.0.26 --caps Clock,Stdio
cmp -s "$1/mailer.blood" "$3/mailer.blood" || { echo "mailer.blood was changed"; exit 1; }
