set -e
python3 -I "$2/manifest.py" "$1" --pin 0.0.26 --caps ""
# A test that expects a trap forks a child, and a package may only do that when it has an `ffi` entry.
grep -qE '(^|[ ,{])ffi:' "$1/package.blood" || sed -i '0,/Package *{/s//Package {\n    ffi: .Some { value: Ffi { symbols: [] } }\n   /' "$1/package.blood"
