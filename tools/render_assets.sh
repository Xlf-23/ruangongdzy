#!/usr/bin/env bash
# Render diagram SVGs and UI screenshots with headless Chrome.
# Usage: bash tools/render_assets.sh [base_url]
# base_url defaults to http://127.0.0.1:8000

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ROOT_WIN="${ROOT/\/d\//D:/}"   # Chrome is a native Windows program
BASE="${1:-http://127.0.0.1:8000}"
CHROME="/c/Program Files/Google/Chrome/Application/chrome.exe"
if [ ! -f "$CHROME" ]; then
  CHROME="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
fi

shoot() {
  local url="$1" out="$2" w="$3" h="$4"
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars \
    --force-device-scale-factor=1 --virtual-time-budget=2500 \
    --window-size="$w,$h" --screenshot="$out" "$url" >/dev/null 2>&1
  echo "saved: $out"
}

python "$ROOT/tools/generate_assets.py"

shoot "file:///$ROOT_WIN/docs/screenshots/feasibility-radar-view.html" "$ROOT_WIN/docs/diagrams/feasibility-radar.png" 1200 760
shoot "file:///$ROOT_WIN/docs/screenshots/use-case-view.html" "$ROOT_WIN/docs/diagrams/use-case.png" 1200 760
shoot "file:///$ROOT_WIN/docs/screenshots/architecture-view.html" "$ROOT_WIN/docs/diagrams/architecture.png" 1200 760
shoot "file:///$ROOT_WIN/docs/screenshots/class-diagram-view.html" "$ROOT_WIN/docs/diagrams/class-diagram.png" 1400 900
shoot "file:///$ROOT_WIN/docs/screenshots/flowchart-view.html" "$ROOT_WIN/docs/diagrams/flowchart.png" 1200 760
shoot "file:///$ROOT_WIN/docs/screenshots/defect-pareto-view.html" "$ROOT_WIN/docs/diagrams/defect-pareto.png" 1200 760
shoot "file:///$ROOT_WIN/docs/screenshots/test-report.html" "$ROOT_WIN/docs/screenshots/00-test-results.png" 1200 900

shoot "$BASE/" "$ROOT_WIN/docs/screenshots/01-home.png" 1440 960
shoot "$BASE/?demo_item=1" "$ROOT_WIN/docs/screenshots/02-detail.png" 1440 960
shoot "$BASE/?demo_auth=login" "$ROOT_WIN/docs/screenshots/03-login.png" 1440 960
shoot "$BASE/?demo_user=xiaolin&demo_view=publish" "$ROOT_WIN/docs/screenshots/04-publish.png" 1440 960
shoot "$BASE/?demo_user=xiaolin&demo_view=favorites" "$ROOT_WIN/docs/screenshots/05-favorites.png" 1440 960
shoot "$BASE/?demo_user=azhe&demo_view=orders" "$ROOT_WIN/docs/screenshots/06-orders.png" 1440 960
shoot "$BASE/?demo_user=xiaolin&demo_view=inquiries" "$ROOT_WIN/docs/screenshots/07-inquiries.png" 1440 960
