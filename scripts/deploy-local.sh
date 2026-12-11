#!/usr/bin/env bash
# Deploy the results page to Tophost, from a local machine. This is the only way it is
# deployed: Tophost's automatic IP blocking rejects GitHub's runners, so GitHub Actions
# only runs checks (.github/workflows/tests.yml).
#
#   bash scripts/deploy-local.sh              check site/, upload it to /htdocs/wealth-distribution/
#   bash scripts/deploy-local.sh --dry-run    list uploads and deletions, change nothing
#
# Needs lftp (sudo apt install lftp). It uploads for real only from
# main or static-website (the same commit), and --delete removes only files inside
# /htdocs/wealth-distribution/ that are gone from site/. The target is always that
# subfolder, never /htdocs/ itself: the main site and Obelus live there.
#
# The FTP password is read from, in this order:
#   1. the FTP_PASSWORD environment variable
#   2. a line FTP_PASSWORD=... in .env.local (git-ignored)
#   3. a hidden prompt
# It is passed to lftp through the environment, never on a command line.
set -euo pipefail
cd "$(dirname "$0")/.."

SERVER_DIR=/htdocs/wealth-distribution/
DRY_RUN=""
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN="--dry-run" ;;
    *) echo "Unknown option: $arg (only --dry-run)" >&2; exit 2 ;;
  esac
done

if ! command -v lftp >/dev/null; then
  echo "lftp is not installed. Install it with: sudo apt install lftp" >&2
  exit 1
fi

# Fail before uploading if the page references a file that is not there.
test -f site/index.html || { echo "site/index.html is missing." >&2; exit 1; }
missing=0
for ref in $(grep -oE '(src|href)="[^"#:]+"' site/index.html | sed -E 's/^(src|href)="//; s/"$//'); do
  if [ ! -e "site/$ref" ]; then echo "site/index.html references missing file: $ref" >&2; missing=1; fi
done
[ "$missing" -eq 0 ] || exit 1

branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
if [ "$branch" != "main" ] && [ "$branch" != "static-website" ] && [ -z "$DRY_RUN" ]; then
  echo "On branch \"${branch:-unknown}\", not main or static-website: dry run only."
  DRY_RUN="--dry-run"
fi

if [ -z "${FTP_PASSWORD:-}" ] && [ -f .env.local ]; then
  FTP_PASSWORD=$(sed -n -E "s/^[[:space:]]*FTP_PASSWORD[[:space:]]*=[[:space:]]*(.*[^[:space:]])?[[:space:]]*$/\1/p" .env.local | head -n 1)
  FTP_PASSWORD=${FTP_PASSWORD#[\"\']}; FTP_PASSWORD=${FTP_PASSWORD%[\"\']}
fi
if [ -z "${FTP_PASSWORD:-}" ]; then
  if [ -t 0 ]; then
    read -rsp "FTP password: " FTP_PASSWORD; echo
  else
    echo "No FTP_PASSWORD set and no terminal to ask in. Set FTP_PASSWORD, or put FTP_PASSWORD=... in .env.local." >&2
    exit 1
  fi
fi
[ -n "$FTP_PASSWORD" ] || { echo "Empty password." >&2; exit 1; }

export LFTP_PASSWORD="$FTP_PASSWORD"
lftp -u lorenzovarese.com --env-password ftp.lorenzovarese.com <<LFTP
set cmd:fail-exit true
set dns:order inet
set ftp:ssl-force true
set ftp:ssl-protect-data true
# Tophost's certificate doesn't match the domain
set ssl:verify-certificate false
set net:timeout 30
set net:max-retries 1
mkdir -p -f $SERVER_DIR
mirror --reverse --delete --verbose $DRY_RUN site/ $SERVER_DIR
bye
LFTP

if [ -n "$DRY_RUN" ]; then echo "Dry run finished: nothing was changed on the server."; else echo "Deploy finished."; fi
