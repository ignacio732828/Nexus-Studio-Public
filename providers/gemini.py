"""Adaptador reservado para integración oficial con Gemini; no operativo."""
from providers.errors import ProviderUnavailable

class GoogleGeminiAdapter:
    provider_id = "google_gemini"
    title = "Google Gemini"

    def start_auth(self):
        raise ProviderUnavailable("La conexión requiere credenciales de proyecto. Nexus no solicita ni guarda API keys")

    def inspect(self):
        raise ProviderUnavailable("Integración pendiente: Gemini API exige credenciales de proyecto y condiciones de facturación propias")

    def disconnect(self):
        raise ProviderUnavailable("No hay sesión de Gemini administrada por Nexus")
