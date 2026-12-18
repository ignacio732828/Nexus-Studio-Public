"""Errores neutrales compartidos por adaptadores de proveedor."""

class ProviderUnavailable(RuntimeError):
    """Proveedor ausente, no autenticado o temporalmente inaccesible."""


class LoginRequired(ProviderUnavailable):
    """El proveedor confirmó que falta una sesión oficial."""
