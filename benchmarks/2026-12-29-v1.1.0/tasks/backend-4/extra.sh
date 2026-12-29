set -e
for f in package.blood bank.blood; do cmp -s "$1/$f" "$3/$f" || { echo "$f was changed"; exit 1; }; done
