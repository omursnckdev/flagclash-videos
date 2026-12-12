#!/usr/bin/env bash
# FlagClashSim: bir Short üretir, "media" dalına koyar ve herkese açık video_url ile JSON yazar.
# Kullanım: bash run_short.sh   (çıktının son satırı JSON)
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
REMOTE="https://github.com/omursnckdev/flagclash-videos"
OUT="/tmp/flagclash_$(date +%s)"
mkdir -p "$OUT"
python3 -c "import playwright" 2>/dev/null || pip install --quiet --break-system-packages playwright >/dev/null
if ! python3 "$REPO_DIR/gen_short.py" --studio "$REPO_DIR/studio.html" --out "$OUT" > "$OUT/result.json" 2> "$OUT/stderr.txt"; then
  echo "GENERATION_FAILED"; cat "$OUT/result.json"; tail -20 "$OUT/stderr.txt"; exit 1
fi
FILE=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['file'])" "$OUT/result.json")
NAME=$(basename "$FILE")
# Videoyu tek commit'lik "media" dalına koy (her seferinde üzerine yazılır, depo şişmez)
THUMB=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('thumbnail') or '')" "$OUT/result.json")
TMP=$(mktemp -d)
cp "$FILE" "$TMP/$NAME"
TNAME=""
if [ -n "$THUMB" ] && [ -f "$THUMB" ]; then
  # Kapak = videonun ilk karesi (başlangıç ekranı). YouTube sınırı 2 MB: büyükse JPEG'e çevir.
  if [ "$(stat -c %s "$THUMB")" -lt 1900000 ]; then TNAME="${NAME%.mp4}_thumb.png"; cp "$THUMB" "$TMP/$TNAME";
  else TNAME="${NAME%.mp4}_thumb.jpg"; ffmpeg -v error -y -i "$THUMB" -q:v 3 "$TMP/$TNAME"; fi
fi
cd "$TMP"
git init -q -b media
git add -A
git -c user.name="flagclash-bot" -c user.email="flagclash-bot@users.noreply.github.com" commit -qm "video $NAME"
git remote add origin "$REMOTE"
git push -q -f origin media
SHA=$(git rev-parse HEAD)
URL="https://raw.githubusercontent.com/omursnckdev/flagclash-videos/$SHA/$NAME"
TURL=""
[ -n "$TNAME" ] && TURL="https://raw.githubusercontent.com/omursnckdev/flagclash-videos/$SHA/$TNAME"
python3 - "$OUT/result.json" "$URL" "$TURL" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
m["video_url"] = sys.argv[2]
m["thumbnail_url"] = sys.argv[3] or None
json.dump(m, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: m[k] for k in ["summary", "title", "description", "tags", "video_url", "thumbnail_url", "winner", "seconds", "size_mb", "audio"]}, ensure_ascii=False))
PY
