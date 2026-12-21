#!/bin/sh
# Ships what is on GitHub main to the home server. Access comes from ../.env (not in git).
set -eu
. "$(dirname "$0")/../.env"
ssh -p "$DEPLOY_PORT" -i "$DEPLOY_KEY" "$DEPLOY_USER@$DEPLOY_HOST" '
  set -e
  sudo -u livememe git -C /srv/livememe pull --ff-only
  cd /srv/livememe/server && sudo -u livememe HOME=/tmp /usr/local/bin/bun install --omit=dev --no-save
  sudo install -m 644 /srv/livememe/deploy/livememe.service /etc/systemd/system/livememe.service
  sudo install -m 755 /srv/livememe/deploy/yt-dlp-update /etc/cron.daily/yt-dlp-update
  sudo systemctl daemon-reload && sudo systemctl restart livememe
  sleep 3 && systemctl is-active livememe && sudo journalctl -u livememe -n 5 --no-pager
'
