#!/usr/bin/env bash
# Kelime Terzisi komutu: bu becerinin bulunduğu eklenti kökünden terzi paketini çalıştırır.
# -P ve yalnız eklenti kökünü gösteren PYTHONPATH: bulunulan klasördeki json.py ya da terzi/ yüklenmez.
KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
KT_KOMUT="bash $(printf %q "$KOK/skills/kelime-terzisi/terzi.sh")" \
  PYTHONPATH="$KOK" exec python3 -P -m terzi "$@"
