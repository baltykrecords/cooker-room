#!/bin/sh
# Update the running web version.
#   sh deploy/update.sh        people who have a track open get 10 minutes
#   sh deploy/update.sh 20     or another time, 5 to 30 minutes
# First copy the new source over this folder. Everything is built first, so the app is away only for seconds.
# The waiting is done by the app itself (cooker/web/notice.py), so a plain "docker compose up -d" waits just the same.
set -e
cd "$(dirname "$0")"
minutes=${1:-}
docker tag cooker-room-cooker_web:latest cooker-room-cooker_web:previous
docker compose build
[ -z "$minutes" ] || docker exec cooker_web python -m cooker.web.notice "$minutes"
echo "If somebody has a track open, this now waits until their time is up or they leave. Otherwise it goes on at once."
docker compose up -d
for _ in $(seq 60); do
  docker exec cooker_web python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/healthz', timeout=3)" 2>/dev/null && { echo "Updated to $(docker exec cooker_web python -c 'import cooker; print(cooker.__version__)')"; exit 0; }
  sleep 2
done
echo "The new version does not answer. Back to the previous one:  docker tag cooker-room-cooker_web:previous cooker-room-cooker_web:latest && docker compose up -d" >&2
exit 1
