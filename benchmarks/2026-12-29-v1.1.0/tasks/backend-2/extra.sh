set -e
cmp -s "$1/package.blood" "$3/package.blood" || { echo "package.blood was changed"; exit 1; }
cmp -s "$1/schema.blood" "$3/schema.blood" || { echo "schema.blood was changed"; exit 1; }
