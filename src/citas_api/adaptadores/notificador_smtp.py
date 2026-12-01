"""Adaptador de notificaciones: la pasarela convierte cada correo en un SMS."""

import smtplib
from email.message import EmailMessage


class NotificadorSMTP:
    def __init__(self, host: str, puerto: int):
        self._host = host
        self._puerto = puerto

    def enviar(self, telefono: str, asunto: str, texto: str) -> None:
        msg = EmailMessage()
        msg["From"] = "avisos@reservasalud.test"
        msg["To"] = telefono.lstrip("+") + "@sms.reservasalud.test"
        msg["Subject"] = asunto
        msg.set_content(texto)
        # «with» cierra la conexión (QUIT) aunque send_message lance una excepción.
        with smtplib.SMTP(self._host, self._puerto, timeout=10) as smtp:
            smtp.send_message(msg)
