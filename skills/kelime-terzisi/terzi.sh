#!/usr/bin/env bash
# Kelime Terzisi komutu: bu becerinin bulunduğu eklenti kökünden terzi paketini çalıştırır.
KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
KT_KOMUT="bash $(printf %q "$KOK/skills/kelime-terzisi/terzi.sh")" \
  PYTHONPATH="$KOK${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m terzi "$@"
