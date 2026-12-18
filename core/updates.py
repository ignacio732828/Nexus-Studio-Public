"""Consulta y aplicación explícita de actualizaciones Git aprobadas."""
import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHA = re.compile(r"^[0-9a-f]{40,64}$", re.I)


def git(*args, check=True, hooks=False, timeout=60):
    command = ["git"]
    if hooks:
        command.extend(["-c", "core.hooksPath=/dev/null"])
    command.extend(args)
    return subprocess.run(command, cwd=ROOT, text=True, capture_output=True,
                          timeout=timeout, check=check)


def installed_revision():
    """Identify the local checkout without querying a remote."""
    try:
        lines = git("rev-parse", "--show-prefix", "HEAD", timeout=2).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        return None
    if len(lines) == 2 and not lines[0] and SHA.fullmatch(lines[1]):
        return lines[1]
    return None


def status():
    branch = git("branch", "--show-current").stdout.strip()
    revision = git("rev-parse", "HEAD").stdout.strip()
    dirty = bool(git("status", "--porcelain", "--untracked-files=normal").stdout.strip())
    remote = git("ls-remote", "origin", "refs/heads/main", check=False)
    latest = remote.stdout.split()[0] if remote.returncode == 0 and remote.stdout.split() else None
    return {"branch": branch, "revision": revision, "dirty": dirty,
            "approved_main_revision": latest, "update_available": bool(latest and latest != revision)}


def apply(revision):
    if not SHA.fullmatch(revision):
        raise ValueError("Indica una revisión aprobada mediante SHA completo")
    current = status()
    if current["branch"] != "main":
        raise RuntimeError("Las actualizaciones solo se aplican desde main")
    if current["dirty"]:
        raise RuntimeError("Hay cambios locales; no se modificó el checkout")
    if revision.lower() != (current["approved_main_revision"] or "").lower():
        raise RuntimeError("La revisión no coincide con main publicado en origin. Confirma su aprobación antes de actualizar")
    git("fetch", "--no-tags", "origin", revision, hooks=True)
    git("merge", "--ff-only", "FETCH_HEAD", hooks=True)
    return git("rev-parse", "HEAD").stdout.strip()


def main():
    parser = argparse.ArgumentParser(description="Verificación manual y controlada de Nexus Studio")
    parser.add_argument("command", choices=("status", "check", "apply"))
    parser.add_argument("revision", nargs="?")
    args = parser.parse_args()
    try:
        if args.command == "apply":
            if not args.revision: parser.error("apply requiere el SHA completo previamente aprobado")
            print("Actualización fast-forward completada:", apply(args.revision))
            print("Reinicia el servidor manualmente para cargar la versión nueva.")
        else:
            result = status()
            print("Rama:", result["branch"])
            print("Revisión local:", result["revision"])
            print("Cambios locales:", "sí" if result["dirty"] else "no")
            print("main remoto:", result["approved_main_revision"] or "no disponible")
            print("Actualización disponible:", "sí" if result["update_available"] else "no")
            if result["update_available"]:
                print("Inspecciona y aprueba el cambio antes de ejecutar apply con su SHA completo.")
    except (RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Nexus Update: {exc}\n")


if __name__ == "__main__":
    main()
