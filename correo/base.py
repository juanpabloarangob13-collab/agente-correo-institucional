from abc import ABC, abstractmethod


class ProveedorCorreo(ABC):
    @abstractmethod
    def listar_nuevos(self, max_n: int = 20) -> list[dict]:
        ...

    @abstractmethod
    def mover_a_spam(self, id: str) -> str:
        ...

    @abstractmethod
    def marcar_importante(self, id: str) -> str:
        ...

    @abstractmethod
    def crear_evento(self, titulo: str, inicio_iso: str, fin_iso: str | None, descripcion: str) -> str:
        ...

