# Servidor local del formulario de alta de producto.

from __future__ import annotations

import http.server
from pathlib import Path
import sys


PORT = 8080
DIRECTORY = Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIRECTORY), **kwargs)

    def log_message(self, format: str, *args) -> None:
        print(f"[WebForm] {args[0]}")


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    with http.server.HTTPServer(("", port), Handler) as httpd:
        print(f"Formulario disponible en http://localhost:{port}/index.html")
        print("Pulsa Ctrl+C para detener el servidor.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor detenido.")


if __name__ == "__main__":
    main()
