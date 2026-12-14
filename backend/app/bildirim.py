"""Dış servis: e-posta bildirimi (geliştirme ve testte Mailpit).

G-24: E-posta servisi çalışmasa bile sistem çökmez; hata yakalanır,
bildirim "gonderilemedi" olarak kaydedilir ve uyarı panoda görünmeye devam eder.
"""

import smtplib
from email.message import EmailMessage

from . import config


def eposta_gonder(alici: str, konu: str, govde: str) -> tuple[bool, str | None]:
    """E-posta gönderir. Dönüş: (başarılı mı, hata mesajı)."""
    mesaj = EmailMessage()
    mesaj["From"] = config.GONDEREN_EPOSTA
    mesaj["To"] = alici
    mesaj["Subject"] = konu
    mesaj.set_content(govde)
    try:
        with smtplib.SMTP(
            config.SMTP_SUNUCU, config.SMTP_PORT, timeout=config.SMTP_ZAMAN_ASIMI_SN
        ) as smtp:
            smtp.send_message(mesaj)
        return True, None
    except (OSError, smtplib.SMTPException) as hata:
        return False, f"{type(hata).__name__}: {hata}"
