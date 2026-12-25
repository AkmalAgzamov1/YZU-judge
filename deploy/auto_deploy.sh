#!/usr/bin/env bash
# Runs every minute on the server (deploy/install_auto_deploy.sh sets that up).
# When GitHub's main has new commits, it pulls them, rebuilds what changed and,
# if the statements or the hints changed, writes them into the database.
# New problems in scripts/extra_problems/ are added before that.
# A change to scripts/repair_test_inputs.py runs that repair on the test files.
# Nothing happens when main is unchanged, so most runs exit in a second.
# A deploy that failed is tried again every 10 minutes, 3 times in all, and right away
# when main gets a new commit.
set -euo pipefail

cd "$(dirname "$0")/.."
exec 9> /tmp/yzu-auto-deploy.lock
flock -n 9 || exit 0  # the previous deploy is still running

MAX_TRIES=3
RETRY_SECONDS=600
# The commit the site really runs. HEAD cannot tell: it moves before the build, so a
# failed build used to look deployed and was never tried again.
DEPLOYED_FILE=".git/yzu-deployed"
# "commit tries time" of the last deploy that did not finish.
FAILED_FILE=".git/yzu-deploy-failed"

git fetch -q origin main
[ -s "$DEPLOYED_FILE" ] || git rev-parse HEAD > "$DEPLOYED_FILE"
OLD="$(cat "$DEPLOYED_FILE")"
NEW="$(git rev-parse origin/main)"
[ "$OLD" = "$NEW" ] && exit 0

TRIES=0
if [ -s "$FAILED_FILE" ]; then
    read -r FAILED_COMMIT FAILED_TRIES FAILED_AT < "$FAILED_FILE"
    if [ "$FAILED_COMMIT" = "$NEW" ]; then
        [ "$FAILED_TRIES" -ge "$MAX_TRIES" ] && exit 0
        [ $(($(date +%s) - FAILED_AT)) -lt "$RETRY_SECONDS" ] && exit 0
        TRIES="$FAILED_TRIES"
    fi
fi
# Written before the work starts, so a deploy cut off by a reboot counts as failed too.
echo "$NEW $((TRIES + 1)) $(date +%s)" > "$FAILED_FILE"
trap 'echo "$(date -u +%FT%TZ) DEPLOY FAILED for ${NEW:0:7}, try $((TRIES + 1)) of $MAX_TRIES" >&2' ERR

finish() {
    echo "$NEW" > "$DEPLOYED_FILE"
    rm -f "$FAILED_FILE"
}

echo "$(date -u +%FT%TZ) deploying ${OLD:0:7} -> ${NEW:0:7}"
git merge -q --ff-only origin/main

CHANGED="$(git diff --name-only "$OLD" "$NEW")"
# Docs alone change nothing that runs, so leave the containers (and running judgments) alone.
# The lessons in frontend/src/learn are Markdown too, but they are built into the site.
if ! grep -qv '\.md$' <<< "$CHANGED" && ! grep -q '^frontend/src/learn/' <<< "$CHANGED"; then
    echo "$(date -u +%FT%TZ) only docs changed, nothing to rebuild"
    finish
    exit 0
fi

COMPOSE="docker compose -f docker-compose.prod.yml"
$COMPOSE up -d --build --remove-orphans

if grep -q "^backend/scripts/extra_problems" <<< "$CHANGED"; then
    # Problems with our own tests. Runs first: the statements and hints below need them.
    # Safe to run again; problems that already have tests are left alone.
    $COMPOSE exec -T api python -m scripts.extra_problems add
fi
if grep -q "^backend/scripts/cpe_content.json$" <<< "$CHANGED"; then
    $COMPOSE exec -T api python -m scripts.cpe_content apply
fi
if grep -q "^backend/scripts/cpe_help.json$" <<< "$CHANGED"; then
    # Refuses code that changed since the judge accepted it.
    $COMPOSE exec -T api python -m scripts.cpe_help apply
fi
if grep -q "^backend/scripts/repair_test_inputs.py$" <<< "$CHANGED"; then
    # Runs official solutions, so it needs the worker's Docker. Safe to run again.
    $COMPOSE exec -T worker python -m scripts.repair_test_inputs || echo "test repair left some problems alone"
fi

# New containers start without the pages for search engines, and statements may have changed.
bash deploy/prerender.sh

finish
docker image prune -f > /dev/null
echo "$(date -u +%FT%TZ) deployed ${NEW:0:7}"
