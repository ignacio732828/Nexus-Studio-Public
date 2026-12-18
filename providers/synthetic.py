"""Proveedor determinista de demostración, sin red, archivos ni inferencia."""
from datetime import datetime, timezone

from providers.base import ProviderIdentity, ProviderSnapshot


class SyntheticProvider:
    provider_id = "synthetic"
    model_id = "echo"

    def inspect(self):
        return ProviderSnapshot(
            identity=ProviderIdentity("nexus-demo", "Identidad sintética"),
            available=True, authenticated=True, sessions_isolated=True,
            capabilities=("text.direct",), models=({"id": self.model_id},),
            observed_at=datetime.now(timezone.utc).isoformat(),
            quotas={"ordinaryUsageAllowed": True, "rateLimits": {
                "primary": {"usedPercent": 0}, "secondary": {"usedPercent": 0},
                "credits": {"unlimited": True}, "spendControlReached": False}},
        )

    def execute(self, model, prompt, cancel, deadline):
        if not cancel.is_set():
            return f"Simulación local · eco determinista\n\n{prompt}"
