#!/usr/bin/env bash
# install.sh — pasang skill gambar2d3d SEKALI untuk banyak agen sekaligus.
#
# Membuat/copies folder skill ke lokasi kanonik lalu menautkan (symlink)
# ke lokasi skill tiap alat:
#   - ~/.agents/skills/          -> Codex / ChatGPT  (juga dibaca OpenCode)
#   - ~/.claude/skills/          -> Claude Code      (juga dibaca OpenCode)
#   - ~/.config/opencode/skills/ -> OpenCode
#
# Pakai:  bash install.sh          (dari dalam folder sumber mana pun)
# Idempoten: aman dijalankan berulang.
set -euo pipefail

NAMA=gambar2d3d
SRC="$(cd "$(dirname "$0")" && pwd)"
SRCF="$(readlink -f "$SRC")"

LOKASI=(
  "$HOME/.agents/skills"
  "$HOME/.claude/skills"
  "$HOME/.config/opencode/skills"
)

# 1) tentukan folder kanonik: pakai diri sendiri bila SRC memang salah satu
#    lokasi skill; selain itu salin ke ~/.agents/skills/<nama>.
KANONIK=""
for d in "${LOKASI[@]}"; do
  if [ "$(readlink -f "$d/$NAMA" 2>/dev/null || echo)" = "$SRCF" ]; then
    KANONIK="$d/$NAMA"
    break
  fi
done

if [ -z "$KANONIK" ]; then
  KANONIK="$HOME/.agents/skills/$NAMA"
  if [ -e "$KANONIK" ] && [ ! -L "$KANONIK" ]; then
    echo "GAGAL: $KANONIK sudah ada dan bukan symlink. Hapus/pindahkan dulu." >&2
    exit 1
  fi
  mkdir -p "$(dirname "$KANONIK")"
  rm -f "$KANONIK"
  cp -r "$SRC" "$KANONIK"
  rm -rf "$KANONIK/.git" "$KANONIK/__pycache__"
  echo "disalin   : $KANONIK"
fi

# 2) symlink ke lokasi lain (lewati bila sudah menunjuk tempat berbeda)
for d in "${LOKASI[@]}"; do
  mkdir -p "$d"
  tujuan="$d/$NAMA"
  if [ -e "$tujuan" ] || [ -L "$tujuan" ]; then
    if [ "$(readlink -f "$tujuan")" = "$(readlink -f "$KANONIK")" ]; then
      echo "sudah ada : $tujuan"
      continue
    fi
    echo "DILEWATI  : $tujuan sudah ada isi lain (bukan milik install ini)"
    continue
  fi
  ln -s "$KANONIK" "$tujuan"
  echo "ditautkan : $tujuan -> $KANONIK"
done

echo
echo "Selesai. Verifikasi:"
echo "  python3 $KANONIK/scripts/uji.py   # 48/48 (atau 46 + 2 SKIP tanpa Chrome)"
echo "Pemanggilan: @gambar2d3d (OpenCode) / /gambar2d3d (Claude Code) / \$gambar2d3d atau @ (ChatGPT/Codex)"
