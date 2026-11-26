import os
import requests

from notificadores.base import Notificador


class TelegramNotificador(Notificador):
    def __init__(self, token: str | None = None, chat_id: str | None = None):
        self.token = token or os.getenv("TELEGRAM_TOKEN", "")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID", "")

    def enviar(self, texto: str) -> None:
        if not self.token or not self.chat_id:
            return
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        for inicio in range(0, len(texto), 4000):
            try:
                requests.post(
                    url,
                    json={
                        "chat_id": self.chat_id,
                        "text": texto[inicio:inicio + 4000],
                    },
                    timeout=10,
                ).raise_for_status()
            except requests.RequestException:
                continue

