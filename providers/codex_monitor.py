"""Compatibilidad para el monitor histórico; usa la identidad y CLI comunes."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.budget import main as budget_main


def main():
    """Actualiza Budget Shield con el perfil activo y el adaptador común."""
    sys.argv[:] = [sys.argv[0], "refresh"]
    budget_main()


if __name__ == "__main__":
    main()
