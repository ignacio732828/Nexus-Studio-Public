"""Adaptador reservado para servidores locales compatibles; no operativo."""
from providers.errors import ProviderUnavailable

class LocalModelsAdapter:
    provider_id = "local"
    title = "Modelos locales"

    def start_auth(self):
        raise ProviderUnavailable("Configura primero un endpoint local compatible")

    def inspect(self):
        raise ProviderUnavailable("No se ha configurado un servidor local compatible")

    def disconnect(self):
        return None
