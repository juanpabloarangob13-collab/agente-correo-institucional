from datetime import datetime
from pathlib import Path
from uuid import uuid4


def generar_ics(titulo: str, inicio_iso: str, fin_iso: str | None, descripcion: str, carpeta: Path) -> str:
    carpeta.mkdir(parents=True, exist_ok=True)
    inicio = datetime.fromisoformat(inicio_iso)
    fin = datetime.fromisoformat(fin_iso) if fin_iso else inicio.replace(hour=min(inicio.hour + 1, 23))
    ruta = carpeta / f"{uuid4().hex}.ics"
    contenido = "\r\n".join([
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//AgenteCorreo//ES",
        "BEGIN:VEVENT",
        f"UID:{uuid4().hex}",
        f"DTSTART:{inicio.strftime('%Y%m%dT%H%M%S')}",
        f"DTEND:{fin.strftime('%Y%m%dT%H%M%S')}",
        f"SUMMARY:{titulo.replace(chr(10), ' ')}",
        f"DESCRIPTION:{descripcion.replace(chr(10), ' ')}",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ])
    ruta.write_text(contenido, encoding="utf-8")
    return str(ruta)
