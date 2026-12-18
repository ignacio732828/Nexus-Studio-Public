"""Contratos neutrales para proveedores. No almacena tokens ni credenciales."""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderIdentity:
    external_id: str
    label: str
    plan: str | None = None


@dataclass(frozen=True)
class ProviderSnapshot:
    identity: ProviderIdentity | None
    available: bool
    authenticated: bool
    sessions_isolated: bool
    capabilities: tuple[str, ...]
    models: tuple[dict, ...]
    observed_at: str
    quotas: dict | None = None


class ProviderAdapter(Protocol):
    provider_id: str
    title: str

    def inspect(self) -> ProviderSnapshot: ...
    def start_auth(self) -> dict: ...
    def disconnect(self) -> None: ...
