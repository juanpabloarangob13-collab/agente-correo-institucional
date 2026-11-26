import json
import os
import re
from datetime import datetime, timedelta


HERRAMIENTAS = {}


def catalogo() -> str:
    partes = []
    for nombre, datos in HERRAMIENTAS.items():
        partes.append(f"- {nombre}({datos['args']}): {datos['desc']}")
    return "\n".join(partes)


def ejecutar(nombre: str, args: dict) -> str:
    datos = HERRAMIENTAS.get(nombre)
    if datos is None:
        return "ERROR: herramienta desconocida"
    if not isinstance(args, dict):
        return "ERROR: args debe ser un objeto"
    permitidos = set(datos["args"])
    recibidos = set(args)
    if recibidos - permitidos:
        return "ERROR: argumentos no permitidos: " + ", ".join(sorted(recibidos - permitidos))
    try:
        resultado = datos["fn"](**args)
        texto = resultado if isinstance(resultado, str) else json.dumps(resultado, ensure_ascii=False)
        return texto[:1500]
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"[:1500]

