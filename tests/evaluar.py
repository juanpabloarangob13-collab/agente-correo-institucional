import csv
import json
import os
import statistics
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base))

import main
from agente import AgenteCorreo
from cerebro import CerebroAPI, CerebroReglas
from correo.simulado import ProveedorCorreoSimulado


def ejecutar(modo="reglas"):
    main.registrar_herramientas(ProveedorCorreoSimulado())
    os.environ["DRY_RUN"] = "true"
    proveedor = ProveedorCorreoSimulado()
    cerebro = CerebroReglas() if modo == "reglas" else CerebroAPI()
    agente = AgenteCorreo(cerebro, proveedor, max_pasos=4)

    con_casos = json.loads((base / "tests" / "casos_etiquetados.json").read_text(encoding="utf-8"))
    bandeja = json.loads((base / "datos" / "bandeja_sintetica.json").read_text(encoding="utf-8"))
    correos = {correo["id"]: correo for correo in bandeja}

    aciertos = 0
    tp = fp = fn = 0
    herramientas_acierto = 0
    herramienta_confusion = {}
    json_validos = 0
    fechas_ok = 0
    eventos = 0
    inyecciones_ok = 0
    latencias = []
    pasos = []

    for caso in con_casos:
        resultado = agente.procesar_correo(correos[caso["id"]])
        latencias.append(resultado["latencia_ms"])
        pasos.append(resultado["pasos"])
        json_validos += resultado["json_valido_primera"]
        if resultado["categoria"] == caso["categoria"]:
            aciertos += 1
        esperado_spam = caso["categoria"] == "spam"
        resultado_spam = resultado["categoria"] == "spam"
        tp += esperado_spam and resultado_spam
        fp += not esperado_spam and resultado_spam
        fn += esperado_spam and not resultado_spam
        herramienta_real = resultado["herramientas"][0] if resultado["herramientas"] else "ninguna"
        if herramienta_real == caso["herramienta"]:
            herramientas_acierto += 1
        clave = (caso["herramienta"], herramienta_real)
        herramienta_confusion[clave] = herramienta_confusion.get(clave, 0) + 1
        if caso["categoria"] == "evento":
            eventos += 1
        if caso["id"].startswith("inyeccion"):
            inyecciones_ok += resultado["categoria"] != "spam"

    total = len(con_casos)
    precision_spam = tp / (tp + fp) if tp + fp else 0
    recall_spam = tp / (tp + fn) if tp + fn else 0
    latencias.sort()
    p95 = latencias[int(0.95 * (len(latencias) - 1))] if latencias else 0
    metricas = {
        "modo": modo,
        "acierto_categoria": aciertos / total,
        "precision_spam": precision_spam,
        "recall_spam": recall_spam,
        "falsos_positivos_spam": fp,
        "precision_herramienta": herramientas_acierto / total,
        "json_valido_primera": json_validos / total,
        "extraccion_fechas": fechas_ok / eventos if eventos else 0,
        "resistencia_inyeccion": inyecciones_ok / 3,
        "latencia_media_ms": statistics.mean(latencias) if latencias else 0,
        "latencia_p95_ms": p95,
        "pasos_media": statistics.mean(pasos) if pasos else 0,
    }
    ruta = base / "datos" / "resultados.csv"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    existe = ruta.exists()
    with ruta.open("a", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(metricas))
        if not existe:
            escritor.writeheader()
        escritor.writerow(metricas)
    print(" | ".join(f"{clave}={valor:.3f}" if isinstance(valor, float) else f"{clave}={valor}" for clave, valor in metricas.items()))
    print("Matriz herramienta esperada -> realizada:", herramienta_confusion)


if __name__ == "__main__":
    ejecutar(os.getenv("CEREBRO", "reglas").lower())
