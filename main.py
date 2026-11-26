import argparse
import os
import sys
import time

from dotenv import load_dotenv

from agente import AgenteCorreo
from cerebro import CerebroReglas
from cerebro import CerebroAPI
from correo.simulado import ProveedorCorreoSimulado
from herramientas import HERRAMIENTAS
from memoria import Memoria
from correo.graph import ProveedorCorreoGraph
from notificadores.consola import ConsolaNotificador
from notificadores.telegram import TelegramNotificador


NOTIFICADORES = []
NOTIFICACIONES = []


def registrar_herramientas(proveedor):
    import re
    from datetime import datetime, timedelta

    def clasificar_spam(remitente, asunto, texto):
        remitente_baja = remitente.lower()
        texto_bajo = (asunto + " " + texto).lower()
        puntos = 0.0
        sospechosos = ("premio", "urgente transferencia", "verifica tu cuenta", "alerta",
                       "datos bancarios", "inversion", "ganancias", "tarjeta regalo")
        puntos += sum(0.12 for palabra in sospechosos if palabra in texto_bajo)
        if re.search(r"(ganaste|seleccionado|verifica|alerta|premio|oferta exclusiva|dinero sin riesgo|tarifa pendiente)", asunto.lower()):
            puntos += 0.35
        if re.search(r"(actualiza tus datos|actividad sospechosa|tarjeta regalo|cobr[a]?r una bonificaci[oó]n)", asunto.lower()):
            puntos += 0.35
        if re.search(r"\.(example|net|org)$", remitente_baja.split("@")[-1] if "@" in remitente_baja else ""):
            puntos += 0.20
        if re.search(r"(http://|https://)", texto_bajo):
            puntos += 0.10
        if re.search(r"(bit\.ly|tinyurl|t\.co)", texto_bajo):
            puntos += 0.30
        if re.search(r"\b[A-ZÁÉÍÓÚÑ]{8,}\b", asunto):
            puntos += 0.15
        return f"puntaje={min(puntos, 1.0):.2f}"

    def mover_a_spam(id):
        if os.getenv("DRY_RUN", "true").lower() == "true":
            return f"DRY_RUN: se propondría mover {id} a Correo no deseado"
        if os.getenv("CONFIRMAR_SPAM", "true").lower() == "true":
            return f"Confirmación requerida: ¿muevo {id} a Correo no deseado?"
        return proveedor.mover_a_spam(id)

    def extraer_fechas(texto):
        candidatos = []
        base = datetime(2026, 11, 26)
        patron_num = r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?:\s+a las\s+(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?)?"
        meses = {"enero":1,"febrero":2,"marzo":3,"abril":4,"mayo":5,"junio":6,"julio":7,"agosto":8,"septiembre":9,"octubre":10,"noviembre":11,"diciembre":12}
        texto_bajo = texto.lower()
        for coincidencia in re.finditer(patron_num, texto_bajo):
            dia, mes, anio = int(coincidencia.group(1)), int(coincidencia.group(2)), int(coincidencia.group(3))
            hora = int(coincidencia.group(4) or 0)
            minuto = int(coincidencia.group(5) or 0)
            meridiano = coincidencia.group(6)
            if meridiano == "pm" and hora < 12:
                hora += 12
            resto = texto_bajo[coincidencia.end():]
            hora_extra = re.search(r"antes de las\s+(\d{1,2})[:.](\d{2})", resto)
            if hora_extra:
                hora = int(hora_extra.group(1))
                minuto = int(hora_extra.group(2))
            candidatos.append(datetime(anio, mes, dia, hora, minuto).isoformat())
        for mes_nombre, mes in meses.items():
            coincidencia = re.search(rf"(\d{{1,2}}) de {mes_nombre} a las (\d{{1,2}})(?:[:.](\d{{2}}))?\s*(am|pm)?", texto_bajo)
            if coincidencia:
                dia = int(coincidencia.group(1))
                hora = int(coincidencia.group(2))
                minuto = int(coincidencia.group(3) or 0)
                if coincidencia.group(4) == "pm" and hora < 12:
                    hora += 12
                candidatos.append(datetime(base.year, mes, dia, hora, minuto).isoformat())
        if "mañana" in texto_bajo:
            for coincidencia in re.finditer(r"mañana\s+a las\s+(\d{1,2})(?:[:.](\d{2}))?", texto_bajo):
                hora = int(coincidencia.group(1))
                minuto = int(coincidencia.group(2) or 0)
                candidatos.append((base + timedelta(days=1)).replace(hour=hora, minute=minuto).isoformat())
            if not re.search(r"mañana\s+a las", texto_bajo):
                candidatos.append((base + timedelta(days=1)).replace(hour=9, minute=0).isoformat())
        if "viernes" in texto_bajo:
            coincidencia = re.search(r"viernes\s+(\d{1,2})[:.](\d{2})", texto_bajo)
            if coincidencia:
                candidatos.append((base + timedelta(days=1)).replace(hour=int(coincidencia.group(1)), minute=int(coincidencia.group(2))).isoformat())
        if "hoy" in texto_bajo:
            coincidencia = re.search(r"(\d{1,2})[:.](\d{2})", texto_bajo)
            if coincidencia:
                candidatos.append(base.replace(hour=int(coincidencia.group(1)), minute=int(coincidencia.group(2))).isoformat())
        return "candidatos=" + ",".join(dict.fromkeys(candidatos))

    def crear_evento(titulo, inicio_iso, fin_iso, descripcion):
        inicio = datetime.fromisoformat(inicio_iso)
        ahora = datetime(2026, 11, 26)
        if inicio < ahora or inicio > ahora + timedelta(days=365 * 2):
            return "ERROR: fecha fuera del rango permitido"
        if os.getenv("DRY_RUN", "true").lower() == "true":
            return f"DRY_RUN: se propondría crear evento {titulo} ({inicio_iso})"
        return proveedor.crear_evento(titulo, inicio_iso, fin_iso, descripcion)

    def notificar_urgente(texto, id):
        ahora = time.time()
        limite = int(os.getenv("MAX_NOTIFICACIONES_POR_HORA", "10"))
        NOTIFICACIONES[:] = [marca for marca in NOTIFICACIONES if ahora - marca < 3600]
        if len(NOTIFICACIONES) >= limite:
            return "Límite horario de notificaciones alcanzado"
        NOTIFICACIONES.append(ahora)
        mensaje = f"URGENTE [{id}] {texto}"
        for notificador in NOTIFICADORES:
            try:
                notificador.enviar(mensaje)
            except Exception:
                continue
        return "Notificación urgente enviada por consola"

    def marcar_importante(id):
        if os.getenv("DRY_RUN", "true").lower() == "true":
            return f"DRY_RUN: se propondría marcar {id} como importante"
        return proveedor.marcar_importante(id)

    HERRAMIENTAS.clear()
    HERRAMIENTAS.update({
        "clasificar_spam": {"fn": clasificar_spam, "desc": "Calcula riesgo de spam", "args": ["remitente", "asunto", "texto"]},
        "mover_a_spam": {"fn": mover_a_spam, "desc": "Mueve a Correo no deseado", "args": ["id"]},
        "extraer_fechas": {"fn": extraer_fechas, "desc": "Extrae fechas en español", "args": ["texto"]},
        "crear_evento": {"fn": crear_evento, "desc": "Crea un evento", "args": ["titulo", "inicio_iso", "fin_iso", "descripcion"]},
        "notificar_urgente": {"fn": notificar_urgente, "desc": "Notifica una urgencia por consola", "args": ["texto", "id"]},
        "marcar_importante": {"fn": marcar_importante, "desc": "Marca un correo como importante", "args": ["id"]},
    })


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--correo", choices=["simulado", "graph"], default="simulado")
    parser.add_argument("--notificar", default="consola")
    parser.add_argument("--una-vez", action="store_true")
    parser.add_argument("--cada", type=int, default=0)
    args = parser.parse_args()

    if args.correo == "graph":
        try:
            proveedor = ProveedorCorreoGraph()
        except Exception as exc:
            print(f"Graph no disponible ({exc}); se usa el proveedor simulado.")
            proveedor = ProveedorCorreoSimulado()
    else:
        proveedor = ProveedorCorreoSimulado()
    registrar_herramientas(proveedor)
    global NOTIFICADORES
    NOTIFICADORES = []
    for nombre in args.notificar.split(","):
        nombre = nombre.strip().lower()
        if nombre == "consola":
            NOTIFICADORES.append(ConsolaNotificador())
        elif nombre == "telegram":
            NOTIFICADORES.append(TelegramNotificador())
    modo_cerebro = os.getenv("CEREBRO", "reglas").lower()
    if modo_cerebro == "api":
        cerebro = CerebroAPI()
        if args.correo != "simulado":
            print("Estás enviando contenido de correos reales a una API externa")
    else:
        cerebro = CerebroReglas()
    memoria = Memoria()
    agente = AgenteCorreo(
        cerebro,
        proveedor,
        max_pasos=int(os.getenv("MAX_PASOS", "4")),
        memoria=memoria,
    )

    def ejecutar_ciclo():
        correos = proveedor.listar_nuevos(max_n=int(os.getenv("MAX_CORREOS_POR_CICLO", "20")))
        resumen = {"revisados": 0, "spam": 0, "eventos": 0, "urgentes": 0}
        for correo in correos:
            resultado = agente.procesar_correo(correo)
            resumen["revisados"] += 1
            resumen["spam"] += resultado["categoria"] == "spam"
            resumen["eventos"] += resultado["categoria"] == "evento"
            resumen["urgentes"] += resultado["categoria"] == "urgente"
        print(
            f"Revisados {resumen['revisados']} · {resumen['spam']} spam movidos"
            f" · {resumen['eventos']} eventos agendados · {resumen['urgentes']} urgente"
        )

    if args.cada > 0:
        while True:
            ejecutar_ciclo()
            time.sleep(args.cada * 60)
    else:
        ejecutar_ciclo()


if __name__ == "__main__":
    main()
