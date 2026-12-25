#!/usr/bin/env bash
# Writes the pages for search engines into the running web container: one HTML page per
# problem, robots.txt and sitemap.xml. They live in the container, so run this again
# whenever it was recreated. deploy/auto_deploy.sh does that after every deploy.
#   bash deploy/prerender.sh
set -euo pipefail

cd "$(dirname "$0")/.."
COMPOSE="docker compose -f docker-compose.prod.yml"
PAGES="$(mktemp)"
trap 'rm -f "$PAGES"' EXIT

# A new API container migrates the database first; the pages need the finished schema.
READY=""
for _ in $(seq 60); do
    if $COMPOSE exec -T api python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/', timeout=2)" 2> /dev/null; then
        READY=1
        break
    fi
    sleep 1
done
[ -n "$READY" ] || { echo "The API did not start, no pages written" >&2; exit 1; }

# app.html is the untouched app shell once this ran before; until then index.html is.
$COMPOSE exec -T web sh -c 'if [ -f /srv/app.html ]; then cat /srv/app.html; else cat /srv/index.html; fi' \
    | $COMPOSE exec -T api python -m scripts.seo_prerender --tar > "$PAGES"

# Unpacked only when complete. Pages of problems that are no longer public go away.
$COMPOSE exec -T web sh -c 'rm -rf /srv/problems && tar -xf - -C /srv' < "$PAGES"
