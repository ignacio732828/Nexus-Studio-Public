"""Instalación y control de Nexus desde el escritorio Linux."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener
import webbrowser

from core import storage
from web import server

ROOT = Path(__file__).resolve().parents[1]
URL = f"http://127.0.0.1:{server.PORT}"
OPENER = build_opener(ProxyHandler({}))


def runtime():
    path = storage.DB.parent / ".launcher"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def health_info():
    try:
        with OPENER.open(URL + "/api/health", timeout=0.35) as response:
            result = json.loads(response.read(4096))
    except (OSError, URLError, ValueError):
        return None
    return result


def health():
    result = health_info()
    return bool(result and result.get("app") == "nexus-studio"
                and result.get("instance") == server.instance_id()
                and result.get("bundle") == server.STARTUP_BUNDLE)


def run_server():
    path = runtime()
    with (path / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        pidfile = path / "pid"
        pidfile.write_text(str(os.getpid()), encoding="ascii")
        try:
            signal.signal(signal.SIGTERM, signal.default_int_handler)
            server.serve()
        finally:
            pidfile.unlink(missing_ok=True)


def start(*, browser=True):
    path = runtime()
    previous = health_info()
    if (previous and previous.get("app") == "nexus-studio"
            and previous.get("instance") == server.instance_id() and not health()):
        stop()
        if health_info():
            raise RuntimeError("La versión anterior de Nexus sigue activa. Detén el servidor y vuelve a abrir Nexus.")
    if not health():
        with (path / "server.log").open("ab") as log:
            child = subprocess.Popen(
                [sys.executable, "-u", "-m", "core.launcher", "_serve"],
                cwd=ROOT, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True,
            )
        deadline = time.monotonic() + 5
        while not health():
            # Un segundo lanzador puede haberse retirado porque el primero tiene el lock.
            if child.poll() not in (None, 0) or time.monotonic() >= deadline:
                raise RuntimeError(f"Nexus no respondió en {URL}. Comprueba el puerto y {path / 'server.log'}.")
            time.sleep(0.1)
    if browser and not webbrowser.open(URL):
        raise RuntimeError(f"Nexus está iniciado. Abre {URL} en el navegador.")


def stop():
    path = runtime()
    with (path / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            pass
        else:
            existing = health_info()
            if existing and existing.get("app") == "nexus-studio" and existing.get("instance") == server.instance_id():
                raise RuntimeError("Nexus se inició manualmente. Deténlo desde el proceso que lo inició.")
            return
        try:
            pid = int((path / "pid").read_text(encoding="ascii"))
            fd = os.pidfd_open(pid)
        except (OSError, ValueError) as error:
            raise RuntimeError("No se pudo identificar el proceso gestionado. Reintenta en unos segundos.") from error
        try:
            args = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
            cwd = Path(f"/proc/{pid}/cwd").resolve(strict=True)
            if cwd != ROOT or args[1:5] != [b"-u", b"-m", b"core.launcher", b"_serve"]:
                raise RuntimeError("El PID registrado no corresponde al servidor gestionado.")
            signal.pidfd_send_signal(fd, signal.SIGTERM)
            poll = select.poll()
            poll.register(fd, select.POLLIN)
            if not poll.poll(5000):
                raise RuntimeError("Nexus todavía está deteniéndose.")
        except FileNotFoundError:
            return
        finally:
            os.close(fd)


def desktop_exec(*args):
    def quote(arg):
        for char in ("\\", '"', "`", "$"):
            arg = arg.replace(char, "\\" + char)
        return '"' + arg.replace("%", "%%") + '"'

    # El formato Desktop Entry aplica primero su propio escape de barra inversa.
    return " ".join(quote(str(arg)) for arg in args).replace("\\", "\\\\")


def install():
    directory = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "applications"
    directory.mkdir(parents=True, exist_ok=True)
    cwd = str(ROOT).replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
    for suffix, title, action in (("", "Nexus Studio", "start"), ("-stop", "Detener Nexus Studio", "stop")):
        entry = directory / f"nexus-studio{suffix}.desktop"
        command = desktop_exec(sys.executable, "-m", "core.launcher", action)
        entry.write_text(
            f"[Desktop Entry]\nType=Application\nName={title}\n"
            f"Exec={command}\nPath={cwd}\nIcon=applications-development\n"
            "Terminal=false\nCategories=Utility;\n", encoding="utf-8",
        )
    print(f"Entradas instaladas en {directory}.")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description="Lanzador local de Nexus Studio")
    parser.add_argument("command", choices=("install", "start", "stop", "_serve"))
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "install":
            install()
        elif args.command == "start":
            start(browser=not args.no_browser)
        elif args.command == "stop":
            stop()
        else:
            run_server()
    except (OSError, RuntimeError) as error:
        print(error, file=sys.stderr)
        if args.command in ("start", "stop") and os.environ.get("DISPLAY"):
            try:
                subprocess.run(["zenity", "--error", "--title=Nexus Studio", f"--text={error}"],
                               check=False)
            except OSError:
                pass
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
