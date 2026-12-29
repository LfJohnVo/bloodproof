set -e
python3 -I "$2/manifest.py" "$1" --pin 0.0.26 --caps Env,Fs,Stdio --dep walk=Env,Fs
