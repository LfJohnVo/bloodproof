set -e
cmp -s "$1/package.blood" "$3/package.blood" || { echo "package.blood was changed"; exit 1; }
