#!/bin/bash
# Mac: çift tıklayınca aracı başlatır ve ekranını tarayıcıda açar.
cd "$(dirname "$0")" || exit 1
ADRES="http://127.0.0.1:8870"

dur() {
  echo
  echo "$1"
  echo
  read -r -p "Kapatmak için Enter'a bas." _
  exit 1
}

# /usr/bin/python3, geliştirici araçları kurulu değilse yalnız bir kurulum penceresi açar.
PY="$(command -v python3)"
if [ "$PY" = "/usr/bin/python3" ] && ! xcode-select -p >/dev/null 2>&1; then
  PY=""
fi
[ -n "$PY" ] || dur "Python 3 bulunamadı. https://www.python.org/downloads/ adresinden kur, sonra bu dosyaya yeniden çift tıkla."
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 9))' || dur "Python sürümün eski. https://www.python.org/downloads/ adresinden yenisini kur."
[ -f otodm.py ] || dur "otodm.py bulunamadı. Klasörün tamamını indirdiğinden emin ol."

if curl -s -o /dev/null --max-time 2 "$ADRES/api/durum"; then
  echo "Araç zaten çalışıyor: $ADRES"
  open "$ADRES"
  exit 0
fi

echo "Araç başlıyor: $ADRES"
echo "Bu pencere açık kaldıkça çalışır. Durdurmak için Ctrl+C'ye bas."
echo

# Araç cevap verince ekranı bir kez aç (en çok 20 saniye bekler).
(
  for _ in $(seq 1 40); do
    if curl -s -o /dev/null --max-time 1 "$ADRES/api/durum"; then
      open "$ADRES"
      break
    fi
    sleep 0.5
  done
) &
BEKLEYEN=$!

"$PY" otodm.py
KOD=$?
kill "$BEKLEYEN" 2>/dev/null
# 130 = Ctrl+C
if [ "$KOD" -ne 0 ] && [ "$KOD" -ne 130 ]; then
  dur "Araç durdu (kod $KOD). Yukarıdaki son satırlar nedenini yazar."
fi
