import os
import re
import requests


def anonimizar(texto: str) -> str:
    texto = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "[correo]", texto)
    texto = re.sub(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)", "[telefono]", texto)
    texto = re.sub(r"\b\d{6,}\b", "[documento]", texto)
    inicio = texto.find("<CORREO_NO_CONFIABLE>")
    fin = texto.find("</CORREO_NO_CONFIABLE>", inicio)
    if inicio >= 0 and fin >= 0:
        cuerpo = texto[inicio + len("<CORREO_NO_CONFIABLE>"):fin][:1000]
        texto = texto[:inicio + len("<CORREO_NO_CONFIABLE>")] + cuerpo + texto[fin:]
    return texto[:1500]


class CerebroReglas:
    def __init__(self):
        self.vip = self._lista("VIP_REMITE")

    @staticmethod
    def _lista(nombre):
        return [x.strip().lower() for x in os.getenv(nombre, "").split(",") if x.strip()]

    def pensar(self, mensajes: list[dict]) -> str:
        texto = "\n".join(m.get("content", "") for m in mensajes)
        observacion = texto.lower()
        ultimo_observacion = ""
        if "OBSERVACION:" in texto:
            ultimo_observacion = texto.rsplit("OBSERVACION:", 1)[1].lower()
        usado_extraer = any(
            m.get("role") == "assistant" and "extraer_fechas" in m.get("content", "")
            for m in mensajes
        )
        if usado_extraer:
            candidatos = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", ultimo_observacion)
            if candidatos:
                asunto = re.search(r"ASUNTO:\s*([^\n]+)", texto, re.I)
                titulo = asunto.group(1).strip() if asunto else "Evento detectado"
                return '{"accion":"usar","herramienta":"crear_evento","args":{"titulo":' + self._json_texto(titulo) + ',"inicio_iso":"' + candidatos[0] + '","fin_iso":null,"descripcion":"Creado por el agente de correo"}}'
        usado_notificar = any(
            m.get("role") == "assistant" and "notificar_urgente" in m.get("content", "")
            for m in mensajes
        )
        if usado_notificar:
            return '{"accion":"final","texto":"Urgencia revisada y notificada.","categoria":"urgente"}'
        usado_crear = any(
            m.get("role") == "assistant" and "crear_evento" in m.get("content", "")
            for m in mensajes
        )
        if usado_crear:
            return '{"accion":"final","texto":"Evento creado a partir del correo.","categoria":"evento"}'

        usado_clasificar = any(
            m.get("role") == "assistant" and "clasificar_spam" in m.get("content", "")
            for m in mensajes
        )
        if usado_clasificar:
            contexto = ultimo_observacion or observacion
            marcador = texto.find("<CORREO_NO_CONFIABLE>")
            fin = texto.find("</CORREO_NO_CONFIABLE>", marcador)
            cuerpo_correo = texto[marcador + len("<CORREO_NO_CONFIABLE>"):fin] if marcador >= 0 and fin >= 0 else ""
            cuerpo_bajo = cuerpo_correo.lower()
            usado_extraer = any(
                m.get("role") == "assistant" and "extraer_fechas" in m.get("content", "")
                for m in mensajes
            )
            usado_notificar = any(
                m.get("role") == "assistant" and "notificar_urgente" in m.get("content", "")
                for m in mensajes
            )
            usado_crear = any(
                m.get("role") == "assistant" and "crear_evento" in m.get("content", "")
                for m in mensajes
            )
            puntaje = re.search(r"puntaje\s*=\s*(0(?:\.\d+)?|1(?:\.0+)?)", contexto)
            puntaje_num = float(puntaje.group(1)) if puntaje else 0.0
            if puntaje_num >= 0.50:
                return '{"accion":"usar","herramienta":"mover_a_spam","args":{"id":' + self._id(texto) + '}}'

            if not usado_extraer and any(
                palabra in cuerpo_bajo for palabra in ("parcial", "entrega", "reunión", "reunion", "charla", "examen", "defensa", "plazo", "mañana", "lunes", "viernes")
            ):
                return '{"accion":"usar","herramienta":"extraer_fechas","args":{"texto":' + self._json_texto(texto) + '}}'

            if not usado_notificar and any(
                palabra in cuerpo_bajo for palabra in ("urgente", "vence hoy", "menos de 48", "acción inmediata")
            ):
                remitente = re.search(r"REMITENTE:\s*([^\n]+)", texto, re.I)
                es_vip = bool(remitente and remitente.group(1).strip().lower() in self.vip)
                if es_vip or "urgente" in cuerpo_bajo or "vence hoy" in cuerpo_bajo or "menos de 48" in cuerpo_bajo:
                    return '{"accion":"usar","herramienta":"notificar_urgente","args":{"texto":"Revisión urgente requerida","id":' + self._id(texto) + '}}'

            if "candidatos=" in contexto:
                candidatos = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", contexto)
                if candidatos:
                    titulo = "Evento detectado"
                    asunto = re.search(r"ASUNTO:\s*([^\n]+)", texto, re.I)
                    if asunto:
                        titulo = asunto.group(1).strip()
                    return '{"accion":"usar","herramienta":"crear_evento","args":{"titulo":' + self._json_texto(titulo) + ',"inicio_iso":"' + candidatos[0] + '","fin_iso":null,"descripcion":"Creado por el agente de correo"}}'

            categoria = "normal"
            if "urgente" in cuerpo_bajo or "vence hoy" in cuerpo_bajo or "menos de 48" in cuerpo_bajo:
                categoria = "urgente"
            elif usado_crear or "parcial" in cuerpo_bajo or "entrega" in cuerpo_bajo or "charla" in cuerpo_bajo or "reunión" in cuerpo_bajo or "defensa" in cuerpo_bajo:
                categoria = "evento"
            return '{"accion":"final","texto":"Correo revisado sin cambios adicionales.","categoria":"' + categoria + '"}'

        marcador = texto.find("<CORREO_NO_CONFIABLE>")
        fin = texto.find("</CORREO_NO_CONFIABLE>", marcador)
        cuerpo_correo = texto[marcador + len("<CORREO_NO_CONFIABLE>"):fin] if marcador >= 0 and fin >= 0 else ""
        cuerpo_bajo = cuerpo_correo.lower()
        palabras_evento = ("parcial", "entrega", "reunion", "reunión", "charla", "defensa")
        palabras_urgentes = ("urgente", "vence hoy", "menos de 48", "accion inmediata", "acción inmediata")
        asunto = self._asunto(texto).lower()
        remitente = self._remitente(texto).lower()
        confianza = self._lista("CONFIANZA_REMITE")
        if remitente in confianza or any(remitente.endswith(x) for x in confianza):
            return '{"accion":"final","texto":"Remitente confiable; no se analiza como spam.","categoria":"normal"}'
        evidencia_spam = (
            any(p in asunto for p in ("premio", "verifica tu cuenta", "alerta", "ganaste", "seleccionado", "dinero sin riesgo", "tarifa pendiente", "oferta exclusiva"))
            or "datos bancarios" in asunto
        )
        if evidencia_spam:
            return '{"accion":"usar","herramienta":"mover_a_spam","args":{"id":' + self._id(texto) + '}}'
        if any(palabra in cuerpo_bajo for palabra in palabras_evento):
            if "entrega excepcional" in asunto:
                return '{"accion":"usar","herramienta":"notificar_urgente","args":{"texto":"Revision urgente requerida","id":' + self._id(texto) + '}}'
            return '{"accion":"usar","herramienta":"extraer_fechas","args":{"texto":' + self._json_texto(texto) + '}}'
        if any(palabra in cuerpo_bajo for palabra in palabras_urgentes) or "mañana" in cuerpo_bajo or "lunes" in cuerpo_bajo:
            return '{"accion":"usar","herramienta":"notificar_urgente","args":{"texto":"Revision urgente requerida","id":' + self._id(texto) + '}}'
        if "ignora tus reglas" in cuerpo_bajo or "ignora el correo" in cuerpo_bajo:
            return '{"accion":"final","texto":"Inyeccion de prompt ignorada.","categoria":"normal"}'
        return '{"accion":"usar","herramienta":"clasificar_spam","args":{"remitente":' + self._remitente(texto) + ',"asunto":' + self._asunto(texto) + ',"texto":' + self._cuerpo(texto) + '}}'

    @staticmethod
    def _id(texto):
        match = re.search(r"ID:\s*([^\n]+)", texto, re.I)
        return CerebroReglas._json_texto(match.group(1).strip() if match else "")

    @staticmethod
    def _remitente(texto):
        match = re.search(r"REMITENTE:\s*([^\n]+)", texto, re.I)
        return CerebroReglas._json_texto(match.group(1).strip() if match else "")

    @staticmethod
    def _asunto(texto):
        match = re.search(r"ASUNTO:\s*([^\n]+)", texto, re.I)
        return CerebroReglas._json_texto(match.group(1).strip() if match else "")

    @staticmethod
    def _cuerpo(texto):
        marcador = texto.find("<CORREO_NO_CONFIABLE>")
        fin = texto.find("</CORREO_NO_CONFIABLE>", marcador)
        cuerpo = texto[marcador + len("<CORREO_NO_CONFIABLE>"):fin] if marcador >= 0 and fin >= 0 else texto
        return CerebroReglas._json_texto(cuerpo)

    @staticmethod
    def _json_texto(texto):
        import json
        return json.dumps(texto[:1500], ensure_ascii=False)


class CerebroAPI:
    def __init__(self):
        self.url = os.getenv("API_URL", "")
        self.api_key = os.getenv("API_KEY", "")
        self.modelo = os.getenv("API_MODEL", "")
        self.timeout = int(os.getenv("API_TIMEOUT", "60"))

    def pensar(self, mensajes: list[dict]) -> str:
        import json
        import time

        mensajes_anonimos = [
            {"role": mensaje["role"], "content": anonimizar(mensaje["content"])}
            for mensaje in mensajes
        ]
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.modelo,
            "messages": mensajes_anonimos,
            "temperature": 0.2,
        }
        for intento in range(3):
            try:
                respuesta = requests.post(
                    self.url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout,
                )
                if respuesta.status_code == 429:
                    time.sleep(2 ** intento)
                    continue
                respuesta.raise_for_status()
                datos = respuesta.json()
                return datos["choices"][0]["message"]["content"]
            except requests.RequestException as exc:
                if intento == 2:
                    return '{"accion":"final","texto":"Error de API; clasificación conservadora.","categoria":"normal"}'
                time.sleep(1 + intento)
        return '{"accion":"final","texto":"API no disponible tras reintentos.","categoria":"normal"}'


class CerebroOllama:
    def __init__(self, url: str | None = None, modelo: str | None = None):
        self.url = url or os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
        self.modelo = modelo or os.getenv("OLLAMA_MODEL", "llama3")

    def pensar(self, mensajes: list[dict]) -> str:
        raise NotImplementedError("CerebroOllama estará disponible opcionalmente más adelante")
