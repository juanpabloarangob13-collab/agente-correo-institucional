from notificadores.base import Notificador


class ConsolaNotificador(Notificador):
    def enviar(self, texto: str) -> None:
        print(texto)

