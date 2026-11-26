import sqlite3
import time
from pathlib import Path


class Memoria:
    def __init__(self, ruta: str | Path | None = None):
        base = Path(__file__).resolve().parent
        self.ruta = Path(ruta) if ruta else base / "datos" / "agente.sqlite3"
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.ruta) as conexion:
            conexion.executescript(
                """
                CREATE TABLE IF NOT EXISTS correos_procesados (
                    id TEXT PRIMARY KEY,
                    categoria TEXT,
                    procesado_en REAL
                );
                CREATE TABLE IF NOT EXISTS decisiones (
                    id TEXT,
                    categoria TEXT,
                    herramientas TEXT,
                    pasos INTEGER,
                    latencia_ms REAL,
                    registrado_en REAL
                );
                CREATE TABLE IF NOT EXISTS eventos (
                    titulo TEXT,
                    inicio_iso TEXT,
                    fin_iso TEXT,
                    descripcion TEXT,
                    creado_en REAL
                );
                CREATE TABLE IF NOT EXISTS log_pasos (
                    correo_id TEXT,
                    paso INTEGER,
                    herramienta TEXT,
                    argumentos TEXT,
                    observacion TEXT,
                    registrado_en REAL
                );
                """
            )

    def ya_procesado(self, id: str) -> bool:
        with sqlite3.connect(self.ruta) as conexion:
            fila = conexion.execute(
                "SELECT 1 FROM correos_procesados WHERE id = ?", (id,)
            ).fetchone()
        return fila is not None

    def guardar_decision(self, id: str, categoria: str, herramientas: list[str], pasos: int, latencia_ms: float) -> None:
        with sqlite3.connect(self.ruta) as conexion:
            conexion.execute(
                "INSERT OR REPLACE INTO correos_procesados(id, categoria, procesado_en) VALUES (?, ?, ?)",
                (id, categoria, time.time()),
            )
            conexion.execute(
                "INSERT INTO decisiones(id, categoria, herramientas, pasos, latencia_ms, registrado_en) VALUES (?, ?, ?, ?, ?, ?)",
                (id, categoria, ",".join(herramientas), pasos, latencia_ms, time.time()),
            )

    def guardar_log(self, correo_id: str, paso: int, herramienta: str, argumentos: str, observacion: str) -> None:
        with sqlite3.connect(self.ruta) as conexion:
            conexion.execute(
                "INSERT INTO log_pasos(correo_id, paso, herramienta, argumentos, observacion, registrado_en) VALUES (?, ?, ?, ?, ?, ?)",
                (correo_id, paso, herramienta, argumentos, observacion[:1500], time.time()),
            )

