"""CLI para administrar los mismos perfiles que usa la API local."""
import argparse
import sqlite3
from core import identity, storage


def main():
    parser = argparse.ArgumentParser(
        description="Nexus Identity Manager"
    )
    parser.add_argument("action", choices=["init", "list", "add", "rename",
        "select", "verify", "connect", "disconnect", "archive"])
    parser.add_argument("--provider")
    parser.add_argument("--name")
    parser.add_argument("--id", help="ID público de perfil")
    args = parser.parse_args()

    try:
        storage.initialize()
        if args.action == "add":
            if not args.provider or not args.name:
                parser.error("add requiere --provider y --name")
            identity.create(args.provider, args.name)
        elif args.action in ("rename", "select", "verify", "connect", "disconnect", "archive"):
            if not args.id:
                parser.error(f"{args.action} requiere --id")
            if args.action == "rename":
                if not args.name:
                    parser.error("rename requiere --name")
                identity.rename(args.id, args.name)
            elif args.action == "select":
                identity.select(args.id)
            elif args.action == "verify":
                identity.verify(args.id)
            elif args.action == "connect":
                result = identity.connect(args.id)
                print(result.get("message", "Inicio de sesión iniciado"))
            elif args.action == "disconnect":
                identity.disconnect(args.id)
            else:
                identity.archive(args.id)
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as error:
        parser.exit(1, f"Nexus Identity: {error}\n")

    print("\n===== NEXUS IDENTITY MANAGER =====")

    for row in identity.status()["profiles"]:
        active = " · ACTIVA" if row["active"] else ""
        print(f"[{row['public_id']}] {row['name']}{active}")
        print(f"    Proveedor: {row['provider']}")
        print(f"    Estado: {row['auth_state']}")
        print(f"    Identidad: {row['identity_label'] or 'No verificada'}")
        print(f"    Última verificación: {row['last_verified'] or 'No disponible'}")
        if row["last_error"]:
            print(f"    Detalle: {row['last_error']}")

        print("    Sesión: " + (row["session_scope"] or "No verificada"))
        print("    Credenciales almacenadas: NO")
        print("    Solicitudes a modelos: 0")


if __name__ == "__main__":
    main()
