import json
from pathlib import Path

from correo.base import ProveedorCorreo


class ProveedorCorreoSimulado(ProveedorCorreo):
    def __init__(self, ruta_bandeja: str | Path | None = None):
        base = Path(__file__).resolve().parents[1]
        self.ruta_bandeja = Path(ruta_bandeja) if ruta_bandeja else base / "datos" / "bandeja_sintetica.json"
        self.ruta_estado = base / "datos" / "estado_simulado.json"
        self.ruta_eventos = base / "datos" / "eventos_simulados.json"
        self.ruta_estado.parent.mkdir(parents=True, exist_ok=True)
        self._estado = self._leer_json(self.ruta_estado, {"spam": [], "importantes": []})
        self._estado.setdefault("spam", [])
        self._estado.setdefault("importantes", [])

    @staticmethod
    def _leer_json(ruta: Path, defecto):
        if not ruta.exists():
            return defecto
        with ruta.open("r", encoding="utf-8") as archivo:
            return json.load(archivo)

    def _guardar_estado(self) -> None:
        with self.ruta_estado.open("w", encoding="utf-8") as archivo:
            json.dump(self._estado, archivo, ensure_ascii=False, indent=2)

    def listar_nuevos(self, max_n: int = 20) -> list[dict]:
        datos = self._leer_json(self.ruta_bandeja, [])
        spam = set(self._estado["spam"])
        nuevos = [correo for correo in datos if correo["id"] not in spam][:max_n]
        for correo in nuevos:
            correo["cuerpo_texto"] = correo.get("cuerpo_texto", "")[:1500]
        return nuevos

    def mover_a_spam(self, id: str) -> str:
        if id not in self._estado["spam"]:
            self._estado["spam"].append(id)
            self._guardar_estado()
        return f"Correo {id} movido a la carpeta Correo no deseado"

    def marcar_importante(self, id: str) -> str:
        if id not in self._estado["importantes"]:
            self._estado["importantes"].append(id)
            self._guardar_estado()
        return f"Correo {id} marcado como importante"

    def crear_evento(self, titulo: str, inicio_iso: str, fin_iso: str | None, descripcion: str) -> str:
        from calendario.ics import generar_ics
        ruta = generar_ics(
            titulo,
            inicio_iso,
            fin_iso,
            descripcion,
            self.ruta_estado.parent / "calendario",
        )
        eventos = self._leer_json(self.ruta_eventos, [])
        eventos.append({
            "titulo": titulo,
            "inicio_iso": inicio_iso,
            "fin_iso": fin_iso,
            "descripcion": descripcion,
        })
        with self.ruta_eventos.open("w", encoding="utf-8") as archivo:
            json.dump(eventos, archivo, ensure_ascii=False, indent=2)
        return f"Evento creado: {titulo} ({inicio_iso}) · ICS: {ruta}"

