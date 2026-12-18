"""Registro explícito de adaptadores disponibles y pendientes."""
from providers.codex import CodexAdapter
from providers.gemini import GoogleGeminiAdapter
from providers.local import LocalModelsAdapter

ADAPTERS = {adapter.provider_id: adapter for adapter in
            (CodexAdapter(), GoogleGeminiAdapter(), LocalModelsAdapter())}
