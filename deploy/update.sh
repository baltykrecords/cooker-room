#!/bin/sh
# Update the running web version and warn everybody who has it open.
#   sh deploy/update.sh        warns 10 minutes ahead
#   sh deploy/update.sh 3      warns 3 minutes ahead (0: at once, without a warning)
# First copy the new source over this folder. Everything is built before the warning, so the app is away only for seconds.
set -e
cd "$(dirname "$0")"
minutes=${1:-10}
docker tag cooker-room-cooker_web:latest cooker-room-cooker_web:previous
docker compose build
if [ "$minutes" -gt 0 ]; then
  docker exec cooker_web python -m cooker.web.notice "$minutes"
  sleep $((minutes * 60 + 5))
fi
docker compose up -d
for _ in $(seq 60); do
  docker exec cooker_web python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/healthz', timeout=3)" 2>/dev/null && { echo "Updated to $(docker exec cooker_web python -c 'import cooker; print(cooker.__version__)')"; exit 0; }
  sleep 2
done
echo "The new version does not answer. Back to the previous one:  docker tag cooker-room-cooker_web:previous cooker-room-cooker_web:latest && docker compose up -d" >&2
exit 1
