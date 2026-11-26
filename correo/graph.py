import os
from pathlib import Path

import requests

from correo.base import ProveedorCorreo


class ProveedorCorreoGraph(ProveedorCorreo):
    def __init__(self):
        try:
            import msal
        except ImportError as exc:
            raise RuntimeError("Instala msal para usar el proveedor Graph") from exc
        self.client_id = os.getenv("MS_CLIENT_ID", "")
        self.tenant = os.getenv("MS_TENANT", "common")
        if not self.client_id:
            raise RuntimeError("MS_CLIENT_ID no está configurado")
        cache = msal.SerializableTokenCache()
        ruta_cache = Path(__file__).resolve().parents[1] / "token_cache.json"
        if ruta_cache.exists():
            cache.deserialize(ruta_cache.read_text(encoding="utf-8"))
        self.aplicacion = msal.PublicClientApplication(
            self.client_id,
            authority=f"https://login.microsoftonline.com/{self.tenant}",
            token_cache=cache,
        )
        self.cache = cache
        self.ruta_cache = ruta_cache
        self.scopes = ["Mail.ReadWrite", "Calendars.ReadWrite"]
        self.token = self._obtener_token()
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.base = "https://graph.microsoft.com/v1.0"

    def _obtener_token(self) -> str:
        cuenta = self.aplicacion.get_accounts()
        resultado = None
        if cuenta:
            resultado = self.aplicacion.acquire_token_silent(self.scopes, account=cuenta[0])
        if not resultado:
            flujo = self.aplicacion.initiate_device_flow(scopes=self.scopes)
            if "user_code" not in flujo:
                raise RuntimeError("Microsoft Graph no pudo iniciar device code flow")
            print(flujo["message"])
            resultado = self.aplicacion.acquire_token_by_device_flow(flujo)
        if "access_token" not in resultado:
            raise RuntimeError(resultado.get("error_description", "No se obtuvo token"))
        if self.cache.has_state_changed:
            self.ruta_cache.write_text(self.cache.serialize(), encoding="utf-8")
        return resultado["access_token"]

    def listar_nuevos(self, max_n: int = 20) -> list[dict]:
        url = self.base + "/me/mailFolders/inbox/messages"
        parametros = {
            "$filter": "isRead eq false",
            "$top": max_n,
            "$select": "id,from,subject,receivedDateTime,body",
        }
        respuesta = requests.get(url, headers=self.headers, params=parametros, timeout=30)
        respuesta.raise_for_status()
        return [
            {
                "id": correo["id"],
                "remitente": correo.get("from", {}).get("emailAddress", {}).get("address", ""),
                "asunto": correo.get("subject", ""),
                "fecha_recibido": correo.get("receivedDateTime", ""),
                "cuerpo_texto": correo.get("body", {}).get("content", "")[:1500],
            }
            for correo in respuesta.json().get("value", [])
        ]

    def mover_a_spam(self, id: str) -> str:
        respuesta = requests.post(
            f"{self.base}/me/messages/{id}/move",
            headers=self.headers,
            json={"destinationId": "junkemail"},
            timeout=30,
        )
        respuesta.raise_for_status()
        return f"Correo {id} movido a Correo no deseado"

    def marcar_importante(self, id: str) -> str:
        respuesta = requests.patch(
            f"{self.base}/me/messages/{id}",
            headers=self.headers,
            json={"importance": "high"},
            timeout=30,
        )
        respuesta.raise_for_status()
        return f"Correo {id} marcado como importante"

    def crear_evento(self, titulo: str, inicio_iso: str, fin_iso: str | None, descripcion: str) -> str:
        evento = {
            "subject": titulo,
            "body": {"contentType": "Text", "content": descripcion},
            "start": {"dateTime": inicio_iso, "timeZone": "UTC"},
            "end": {"dateTime": fin_iso or inicio_iso, "timeZone": "UTC"},
        }
        respuesta = requests.post(
            f"{self.base}/me/events",
            headers=self.headers,
            json=evento,
            timeout=30,
        )
        respuesta.raise_for_status()
        return f"Evento creado en Microsoft Graph: {titulo}"
