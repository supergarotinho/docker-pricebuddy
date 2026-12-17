#!/usr/bin/env python3
"""
Endpoint de "fetch-through-proxy" para o ambiente de desenvolvimento do PriceBuddy.

Por que ele existe
------------------
O ambiente de desenvolvimento onde eu (o agente) trabalho tem todo o tráfego de
saída interceptado por um Envoy: ele recusa o método CONNECT (404) e executa as
requisições em absolute-form a partir do IP de datacenter dele. Ou seja, um
proxy Squid em `ip:porta` NÃO muda o meu IP de saída, e páginas https não
passam por ele.

A única forma de eu enxergar o HTML que a sua conexão residencial enxerga é
através de um endpoint HTTP simples que rode na sua máquina e que eu alcance
por HTTP (porta 80/8080/...): ele busca a URL pedida *através* do seu proxy
residencial e devolve o corpo.

Como rodar
----------
    export PROXY_URL=http://127.0.0.1:3128     # o squid local
    export FETCH_TOKEN=um-token-aleatorio-e-grande
    export PORT=8080
    python3 fetch-through-proxy.py

O script escuta em 0.0.0.0:PORT. Se o proxy roda na mesma máquina, o
`127.0.0.1:5050` acima serve. Se o proxy roda em outra máquina, aponte o
PROXY_URL para o IP dela.

Como eu chamo
-------------
    curl "http://SEU_IP:8080/fetch?token=TOKEN&url=<url-encodeada>"

Segurança (leia antes de expor)
-------------------------------
Este endpoint fica NA INTERNET enquanto o processo estiver no ar e qualquer
pessoa que descubra IP:porta+token consegue navegar pelo seu proxy
residencial e expor o seu IP. Mitigações:
  - use um token longo e aleatório;
  - troque-o a cada uso;
  - restrinja a porta no firewall (permitir apenas o IP do meu egresso, quando
    você souber qual é);
  - rode só enquanto a sessão estiver ativa.

Variáveis de ambiente
----------------------
    PROXY_URL     proxy usado para buscar a URL pedida (padrão http://127.0.0.1:5050)
    FETCH_TOKEN   token exigido na query string (padrão: gerado e impresso ao subir)
    PORT          porta HTTP do endpoint (padrão 8080)
    ALLOW_HOSTS   hosts permitidos, separados por vírgula (padrão: qualquer um)
"""

import os
import secrets
import subprocess
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PROXY_URL = os.environ.get("PROXY_URL", "http://127.0.0.1:5050").strip()
TOKEN = os.environ.get("FETCH_TOKEN") or secrets.token_urlsafe(24)
PORT = int(os.environ.get("PORT", "8080"))

ALLOW_HOSTS = [
    host.strip().lower()
    for host in os.environ.get("ALLOW_HOSTS", "").split(",")
    if host.strip()
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self, status: int, body: bytes = b"", content_type: str = "text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):  # noqa: N802 (nome do método do BaseHTTPRequestHandler)
        query = parse_qs(urlparse(self.path).query)

        if query.get("token", [""])[0] != TOKEN:
            self.reply(403, b"forbidden\n")
            return

        url = query.get("url", [""])[0].strip()

        if not url.startswith(("http://", "https://")):
            self.reply(400, b"the url parameter must be http or https\n")
            return

        host = (urlparse(url).hostname or "").lower()

        if ALLOW_HOSTS and host not in ALLOW_HOSTS:
            self.reply(403, b"host not allowed\n")
            return

        with tempfile.NamedTemporaryFile() as body_file:
            command = [
                "curl", "-sSL", "--compressed",
                "--max-time", "90",
                "--connect-timeout", "20",
                "-A", USER_AGENT,
                "-H", "Accept-Language: pt-BR,pt;q=0.9",
                "-o", body_file.name,
                "-w", "%{content_type}",
                "-x", PROXY_URL,
                url,
            ]

            try:
                result = subprocess.run(command, capture_output=True, timeout=120)
            except subprocess.TimeoutExpired:
                self.reply(504, b"timeout\n")
                return

            if result.returncode != 0:
                error = result.stderr.decode("utf-8", "replace").strip()
                self.reply(502, (f"curl failed: {error}\n").encode("utf-8"))
                return

            with open(body_file.name, "rb") as handle:
                body = handle.read()

        content_type = result.stdout.decode("utf-8", "replace").strip() or "text/html; charset=utf-8"

        self.reply(200, body, content_type)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    print(f"proxy      : {PROXY_URL}")
    print(f"porta      : {PORT}")
    print(f"token      : {TOKEN}")
    print(f"hosts      : {', '.join(ALLOW_HOSTS) if ALLOW_HOSTS else 'qualquer um'}")
    print("exemplo    : curl \"http://SEU_IP:%d/fetch?token=%s&url=https://exemplo.com\"" % (PORT, TOKEN))
    print("Ctrl+C para parar.")

    try:
        ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nparado.")
