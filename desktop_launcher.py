from __future__ import annotations

import os
import socket
import threading
import time

import Pyro5.api
import Pyro5.nameserver
import uvicorn
import webview

from ngda.distributed.agent import run_agent_loop

try:
    from ngda.web.app import app
except ImportError:
    try:
        from ngda.server.app import app
    except ImportError:
        try:
            from ngda.api.app import app
        except ImportError:
            from ngda.app import app


def find_free_port() -> int:
    """Aloca uma porta TCP livre no localhost para permitir múltiplas instâncias."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _can_reach_ns(host: str, port: int = 9090) -> bool:
    try:
        Pyro5.api.locate_ns(host=host, port=port)
        return True
    except Exception:
        return False


def ensure_nameserver(host: str = "127.0.0.1", port: int = 9090) -> None:
    """Garante que exista um Name Server Pyro5 ativo em host:port; se não houver, inicia um."""
    cfg = Pyro5.api.config
    for attr, val in (("HOST", host), ("NS_HOST", host), ("NS_PORT", port)):
        try:
            setattr(cfg, attr, val)
        except Exception:
            pass

    if _can_reach_ns(host, port):
        print(f"[NGDA] Name Server Pyro5 já está ativo em {host}:{port}.")
        return

    print(f"[NGDA] Iniciando Name Server Pyro5 local em {host}:{port}...")
    ns_thread = threading.Thread(
        target=Pyro5.nameserver.start_ns_loop,
        kwargs={"host": host, "port": port},
        daemon=True,
    )
    ns_thread.start()

    # Até 12s (60 * 0.2s) para não engasgar em HDD lento / 4GB RAM
    for _ in range(60):
        if _can_reach_ns(host, port):
            print(f"[NGDA] Name Server Pyro5 pronto em {host}:{port}.")
            return
        time.sleep(0.2)

    print(f"[NGDA] AVISO: Name Server não respondeu em {host}:{port} após aguardar.")


def main() -> None:
    host = "127.0.0.1"
    ns_port = 9090
    pid = os.getpid()
    hostname = socket.gethostname()
    agent_name = f"{hostname}-{pid}"

    ensure_nameserver(host=host, port=ns_port)

    stop_event = threading.Event()
    agent_thread = threading.Thread(
        target=run_agent_loop,
        args=(agent_name, host, stop_event),
        daemon=True,
    )
    agent_thread.start()

    # Pequena espera para o agente registrar no Name Server antes de abrir a UI
    for _ in range(25):
        try:
            ns = Pyro5.api.locate_ns(host=host, port=ns_port)
            if agent_name in ns.list():
                break
        except Exception:
            pass
        time.sleep(0.2)

    api_port = find_free_port()
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=api_port,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    api_thread = threading.Thread(target=server.run, daemon=True)
    api_thread.start()

    time.sleep(1.5)

    webview.create_window(
        title=f"NGDA — Games Explorer [{agent_name}]",
        url=f"http://127.0.0.1:{api_port}/",
        width=1120,
        height=720,
        min_size=(820, 540),
    )

    try:
        webview.start()
    finally:
        stop_event.set()
        server.should_exit = True
        agent_thread.join(timeout=2.0)


if __name__ == "__main__":
    main()