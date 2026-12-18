"""Transporte ligero para Codex App Server, reutilizable por identidad."""
import asyncio
import json
import shutil
import subprocess
from providers.errors import LoginRequired, ProviderUnavailable

async def rpc(method, params=None, *, timeout=35):
    executable = shutil.which("codex")
    if not executable:
        raise ProviderUnavailable("Codex CLI no está instalado")
    process = await asyncio.create_subprocess_exec(
        executable, "app-server", "--stdio",
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL)
    async def send(message):
        process.stdin.write((json.dumps(message) + "\n").encode())
        await process.stdin.drain()
    async def read_response(request_id):
        async with asyncio.timeout(timeout):
            while True:
                line = await process.stdout.readline()
                if not line:
                    raise ProviderUnavailable("Codex App Server cerró la conexión")
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if message.get("id") != request_id:
                    continue
                if "error" in message:
                    raise ProviderUnavailable(message["error"].get("message", "Error de App Server"))
                return message.get("result") or {}
    try:
        await send({"id": 1, "method": "initialize", "params": {
            "clientInfo": {"name": "nexus-studio", "title": "Nexus Studio", "version": "0.3.0"}}})
        await read_response(1)
        await send({"method": "initialized", "params": {}})
        await send({"id": 2, "method": method, "params": params or {}})
        return await read_response(2)
    except TimeoutError as exc:
        raise ProviderUnavailable("Tiempo de espera agotado con Codex") from exc
    finally:
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=3)
            except TimeoutError:
                process.kill()
                await process.wait()


async def rpc_many(calls, *, timeout=35):
    executable = shutil.which("codex")
    if not executable:
        raise ProviderUnavailable("Codex CLI no está instalado")
    process = await asyncio.create_subprocess_exec(
        executable, "app-server", "--stdio", stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    try:
        process.stdin.write((json.dumps({"id": 1, "method": "initialize", "params": {
            "clientInfo": {"name": "nexus-studio", "title": "Nexus Studio", "version": "0.3.0"}}}) + "\n").encode())
        await process.stdin.drain()
        async with asyncio.timeout(timeout):
            while True:
                line = await process.stdout.readline()
                if not line:
                    raise ProviderUnavailable("Codex App Server cerró la conexión")
                msg = json.loads(line)
                if msg.get("id") == 1:
                    if "error" in msg:
                        raise ProviderUnavailable("No se pudo inicializar Codex App Server")
                    break
            process.stdin.write(b'{"method":"initialized","params":{}}\n')
            for index, (method, params) in enumerate(calls, 2):
                process.stdin.write((json.dumps({"id": index, "method": method,
                                                  "params": params or {}}) + "\n").encode())
            await process.stdin.drain()
            results = {}
            while len(results) < len(calls):
                line = await process.stdout.readline()
                if not line:
                    raise ProviderUnavailable("Codex App Server cerró la conexión")
                msg = json.loads(line)
                request_id = msg.get("id")
                if isinstance(request_id, int) and 2 <= request_id < 2 + len(calls):
                    index = request_id - 2
                    result = msg.get("result")
                    if (calls[index][0] == "account/read" and isinstance(result, dict)
                            and "account" in result and result["account"] is None and "error" not in msg):
                        raise LoginRequired("Inicia sesión en Codex")
                    results[index] = msg
            for response in results.values():
                if "error" in response:
                    raise ProviderUnavailable(response["error"].get("message", "Error de App Server"))
            return [results[index].get("result") or {} for index in range(len(calls))]
    except TimeoutError as exc:
        raise ProviderUnavailable("Tiempo de espera agotado con Codex") from exc
    finally:
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=3)
            except TimeoutError:
                process.kill()
                await process.wait()

