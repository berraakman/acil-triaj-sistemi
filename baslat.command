#!/bin/bash
# Acil Triyaj - Docker olmadan başlatma (macOS / Linux)
# Kullanım: Finder'da çift tıklayın ya da terminalde ./baslat.command
# Gereken tek şey: Python 3.11 veya üstü. İlk çalıştırmada kurulum için internet gerekir.

cd "$(dirname "$0")" || exit 1
PROJE="$(pwd)"
ADRES="http://localhost:8000"

bitir() {
    echo
    echo "$1"
    [ -t 0 ] && read -r -p "Pencereyi kapatmak için Enter'a basın..." _
    exit 1
}

echo "=============================================="
echo "  Acil Triyaj - Docker olmadan başlatılıyor"
echo "=============================================="

# 1) Python 3.11+ bul
PY=""
for aday in python3.14 python3.13 python3.12 python3.11 python3; do
    if command -v "$aday" >/dev/null 2>&1 &&
       "$aday" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
        PY="$(command -v "$aday")"
        break
    fi
done
[ -n "$PY" ] || bitir "HATA: Python 3.11 veya üstü bulunamadı.
https://www.python.org/downloads/ adresinden kurup bu dosyayı yeniden çalıştırın."
echo "[1/4] Python bulundu: $("$PY" --version)"

# 2) Sanal ortam ve bağımlılıklar (yalnızca ilk çalıştırmada veya gereksinimler değişince)
VENV="$PROJE/backend/.venv"
if [ ! -x "$VENV/bin/python" ]; then
    echo "[2/4] Sanal ortam oluşturuluyor..."
    "$PY" -m venv "$VENV" || bitir "HATA: Sanal ortam oluşturulamadı."
fi
if ! cmp -s "$PROJE/backend/requirements.txt" "$VENV/kurulu-gereksinimler.txt"; then
    echo "[2/4] Bağımlılıklar kuruluyor (ilk seferde 1-2 dakika sürebilir)..."
    "$VENV/bin/python" -m pip install -q --disable-pip-version-check -r "$PROJE/backend/requirements.txt" ||
        bitir "HATA: Bağımlılıklar kurulamadı. İnternet bağlantınızı kontrol edin."
    cp "$PROJE/backend/requirements.txt" "$VENV/kurulu-gereksinimler.txt"
else
    echo "[2/4] Bağımlılıklar zaten kurulu."
fi

# 3) Arayüz: ZIP'te hazır derlenmiş gelir; yoksa ve Node varsa derlenir
if [ ! -f "$PROJE/frontend/dist/index.html" ]; then
    command -v npm >/dev/null 2>&1 ||
        bitir "HATA: Derlenmiş arayüz (frontend/dist) bulunamadı ve Node.js kurulu değil."
    echo "[3/4] Arayüz derleniyor..."
    (cd "$PROJE/frontend" && npm ci --no-audit --no-fund && npm run build) || bitir "HATA: Arayüz derlenemedi."
else
    echo "[3/4] Arayüz hazır."
fi

# 4) Port kontrolü ve başlatma
if lsof -nP -iTCP:8000 -sTCP:LISTEN >/dev/null 2>&1; then
    bitir "HATA: 8000 portu kullanımda. Docker sürümü açıksa önce durdurun:
    docker compose stop"
fi

echo "[4/4] Uygulama başlatılıyor: $ADRES"
echo
echo "  Durdurmak için bu pencerede Ctrl+C'ye basın."
echo "  Veriler backend/veri klasöründe saklanır."
echo "  Not: Docker olmadan e-posta sunucusu (Mailpit) çalışmaz; uyarılar panoda"
echo "  görünür, e-postalar yönetici ekranında 'Gönderilemedi' olarak listelenir."
echo

if [ -z "$TARAYICI_ACMA" ]; then
    (
        for _ in $(seq 1 60); do
            if curl -sf "$ADRES/api/saglik" >/dev/null 2>&1; then
                open "$ADRES" 2>/dev/null || xdg-open "$ADRES" >/dev/null 2>&1
                break
            fi
            sleep 1
        done
    ) &
fi

cd "$PROJE/backend" || exit 1
"$VENV/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
