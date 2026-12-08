"""Excepciones de dominio traducidas a codigos HTTP por la API."""

from __future__ import annotations


class BackendError(Exception):
    """Excepcion base para errores controlados del backend."""

    def __init__(self, message: str, code: str = "backend_error") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class NotFoundError(BackendError):
    """Recurso solicitado no encontrado."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="not_found")


class ValidationDomainError(BackendError):
    """Error de validacion en parametros o reglas de entrada."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="validation_error")


class ConflictError(BackendError):
    """Operacion invalida para el estado actual del recurso."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="conflict")


class ServiceUnavailableError(BackendError):
    """Fallo temporal al comunicarse con una base de datos."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="service_unavailable")
