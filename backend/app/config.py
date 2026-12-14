"""Uygulama ayarları. Bütün değerler ortam değişkenleriyle değiştirilebilir."""

import os
import secrets
from pathlib import Path

SURUM = "1.0.0"
UYGULAMA_ADI = "Acil Servis Triyaj Sistemi"

BACKEND_DIZINI = Path(__file__).resolve().parent.parent

# SQLite veritabanı dosyasının bulunduğu klasör
VERI_DIZINI = Path(os.getenv("VERI_DIZINI", str(BACKEND_DIZINI / "veri")))
VERITABANI_DOSYASI = VERI_DIZINI / "acil_triyaj.db"
YEDEK_DIZINI = Path(os.getenv("YEDEK_DIZINI", str(VERI_DIZINI / "yedekler")))

# Uygulama içinden açılan kullanıcı kılavuzu (PDF)
KILAVUZ_DOSYASI = Path(
    os.getenv("KILAVUZ_DOSYASI", str(BACKEND_DIZINI.parent / "docs" / "kullanıcıkılavuzu.pdf"))
)

# Kimlik doğrulama
def _jwt_anahtari() -> str:
    """Ortam değişkeni verilmemişse ilk açılışta rastgele bir anahtar üretip veri klasöründe saklar.
    Böylece her kurulumun anahtarı farklıdır ve kaynak kodda gizli anahtar bulunmaz."""
    if os.getenv("JWT_GIZLI_ANAHTAR"):
        return os.environ["JWT_GIZLI_ANAHTAR"]
    dosya = VERI_DIZINI / ".jwt_anahtari"
    try:
        if dosya.is_file() and dosya.read_text().strip():
            return dosya.read_text().strip()
        VERI_DIZINI.mkdir(parents=True, exist_ok=True)
        anahtar = secrets.token_urlsafe(48)
        dosya.write_text(anahtar)
        return anahtar
    except OSError:
        return secrets.token_urlsafe(48)  # yazılamıyorsa yalnızca bu çalışma için


JWT_GIZLI_ANAHTAR = _jwt_anahtari()
JWT_ALGORITMA = "HS256"
OTURUM_SURESI_DK = int(os.getenv("OTURUM_SURESI_DK", "480"))  # 8 saat (bir vardiya)

# E-posta (dış servis: Mailpit)
SMTP_SUNUCU = os.getenv("SMTP_SUNUCU", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
SMTP_ZAMAN_ASIMI_SN = float(os.getenv("SMTP_ZAMAN_ASIMI_SN", "5"))
GONDEREN_EPOSTA = os.getenv("GONDEREN_EPOSTA", "acil-triyaj@hastane.local")
SORUMLU_DOKTOR_EPOSTA = os.getenv("SORUMLU_DOKTOR_EPOSTA", "sorumlu.hekim@hastane.local")

# "Bugün" istatistiği için yerel saat farkı (Türkiye: UTC+3, yaz saati uygulanmaz)
YEREL_SAAT_FARKI = int(os.getenv("YEREL_SAAT_FARKI", "3"))

# Bekleme süresi aşımı kontrolünün kaç saniyede bir çalışacağı (0 = kapalı)
SURE_KONTROL_ARALIGI_SN = int(os.getenv("SURE_KONTROL_ARALIGI_SN", "30"))

# Varsayılan kullanıcıları ilk açılışta oluştur
VARSAYILAN_KULLANICILARI_OLUSTUR = os.getenv("VARSAYILAN_KULLANICILARI_OLUSTUR", "1") == "1"

# Geliştirme sırasında Vite sunucusunun API'ye erişebilmesi için
CORS_KAYNAKLARI = [
    k.strip()
    for k in os.getenv("CORS_KAYNAKLARI", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if k.strip()
]
