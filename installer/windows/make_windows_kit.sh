#!/bin/bash
# make_windows_kit.sh - builds Shyft-Tester-Windows.zip. Works on a Mac or Linux (needs zip).
# Before running: put shyft_synthetic_set.zip (from Sphinx) and the code zip agenthk-524117b...zip
# (GitHub "Download ZIP" of the pinned commit) in installer/. Neither goes into Git.
# Run it with:   bash installer/windows/make_windows_kit.sh
set -e
cd "$(dirname "$0")"
[ -f ../shyft_synthetic_set.zip ] || { echo "Put shyft_synthetic_set.zip in the installer folder first."; exit 1; }
SHA=$(grep -o 'CodeCommit = "[0-9a-f]*"' common.ps1 | grep -o '[0-9a-f]\{40\}')
CODE=$(ls ../agenthk-${SHA:0:7}*.zip 2>/dev/null | head -1)
[ -n "$CODE" ] || { echo "Put the code zip (GitHub 'Download ZIP' of commit ${SHA:0:7}) in the installer folder first."; exit 1; }
unzip -l "$CODE" | grep -q "agenthk-$SHA/" || { echo "$CODE is not commit ${SHA:0:7}. Download the ZIP from that commit, not from main."; exit 1; }
# The folder inside the zip carries the kit number (Sphinx: so a repeat tester can't run an older kit by mistake).
# The zip keeps its name: the download page links to Shyft-Tester-Windows.zip on the Release.
KIT="$(grep -o 'KitVersion = "kit [0-9.]*"' common.ps1 | grep -o '[0-9.]*')"; [ -n "$KIT" ] || { echo "No kit number in common.ps1"; exit 1; }
FOLDER="Shyft-Tester-Windows-kit$KIT"
STAGE="$(mktemp -d)"; K="$STAGE/$FOLDER"; mkdir -p "$K/files"
cp *.bat "READ ME FIRST.txt" "$K/"
mkdir -p "$K/For testers" && cp "For testers/"*.bat "$K/For testers/"
cp common.ps1 results.ps1 install.ps1 run_test.ps1 remove.ps1 open_shyft.ps1 opening.ps1 "Open Shyft.vbs" shyft.ico ../shyft_synthetic_set.zip "$CODE" "$K/files/"
# Shyft's screens, from the repo's ui/ folder (shown after the test). Not the landing page, never run data.
UI=../../ui
[ -f "$UI/index.html" ] && [ -f "$UI/results.js" ] || { echo "ui/index.html or ui/results.js is missing: run this from the repo."; exit 1; }
# Packed as a zip so testers can't open a results-less copy by mistake: only Install unpacks it.
# Every page, script, style and icon in ui/, except the landing page and run data (a fixed list missed
# theme_offer.js and shyft.ico on Dec 4: Welcome wouldn't load in the kit).
(cd "$UI" && zip -q "$K/files/shyft_ui.zip" $(ls *.html *.js *.css *.ico | grep -v -x -e start.html -e start.css -e start_buddies.js -e review_data.js))
# And a check: every file index.html asks for must be in the zip, or the build stops.
# (review_data.js is the one exception: run data, asked for but never shipped; the page works without it.)
for f in $(grep -oE '(src|href)="[^"#:?]+"' "$UI/index.html" | sed -E 's/^[a-z]+="(.*)"$/\1/' | grep -v -x review_data.js); do
  unzip -l "$K/files/shyft_ui.zip" "$f" >/dev/null 2>&1 || { echo "index.html needs $f, but it isn't in the kit's screens."; exit 1; }
done
unzip -l "$K/files/shyft_ui.zip" review_data.js >/dev/null 2>&1 && { echo "review_data.js must never be in the kit."; exit 1; }
rm -f Shyft-Tester-Windows.zip
(cd "$STAGE" && zip -qr - "$FOLDER") > Shyft-Tester-Windows.zip
echo "Built: $(pwd)/Shyft-Tester-Windows.zip (inside: $FOLDER)"
echo "Next: test it on a Windows PC, then attach it to the same GitHub release as the Mac DMG."
