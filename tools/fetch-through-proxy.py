#!/usr/bin/env python3
"""
Endpoint de "fetch-through-proxy" e proxy HTTP para o ambiente de desenvolvimento
do PriceBuddy.

Por que ele existe
------------------
O ambiente de desenvolvimento onde eu (o agente) trabalho tem todo o tráfego de
saída interceptado por um Envoy: ele recusa o método CONNECT (404) e executa as
requisições em absolute-form a partir do IP de datacenter dele. Ou seja, um
proxy Squid em ip:porta NÃO muda o meu IP de saída, e páginas https não
passam por ele.

A única forma de eu enxergar o HTML que a sua conexão residencial enxerga é
através de um endpoint HTTP simples que rode na sua máquina e que eu alcance
por HTTP: ele busca a URL pedida *através* do seu proxy residencial e devolve
o corpo.

Duas coisas que este script faz, na mesma porta
------------------------------------------------
1. O endpoint /fetch: busca uma URL e devolve o corpo.
       curl "http://SEU_IP:PORTA/fetch?token=TOKEN&url=<url-encodeada>"

2. O modo proxy: o script também fala o protocolo de proxy HTTP, com o método
   CONNECT. É o que o PriceBuddy precisa para as lojas que bloqueiam o IP de
   datacenter (Undo Store responde 429, Shopee responde erro 90309999):
       proxy_url=http://SEU_IP:PORTA          (provedores de API)
       proxy=http://SEU_IP:PORTA              (navegador do container)

   O modo proxy pede a senha do token:
       Proxy-Authorization: Basic base64(qualquer:TOKEN)
   O PriceBuddy manda o token na URL do proxy (http://token:TOKEN@SEU_IP:PORTA).

Como rodar
----------
    export PROXY_URL=http://127.0.0.1:3128     # o squid local
    export FETCH_TOKEN=um-token-aleatorio-e-grande
    export PORT=8080
    python3 fetch-through-proxy.py

O script escuta em 0.0.0.0:PORT. Se o proxy roda na mesma máquina, o
127.0.0.1:3128 acima serve. Se o proxy roda em outra máquina, aponte o
PROXY_URL para o IP dela.

Parâmetros extras do /fetch
---------------------------
    cookie   o valor do cabeçalho Cookie (ex.: aep_usuc_f={...} da AliExpress)
    header   cabeçalhos extras, "Nome:Valor;Nome2:Valor2" (o mesmo formato do
             serviço de navegador do PriceBuddy)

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
    FETCH_TOKEN   token exigido na query string e no modo proxy (padrão: gerado e impresso ao subir)
    PORT          porta HTTP do endpoint (padrão 8080)
    ALLOW_HOSTS   hosts permitidos, separados por vírgula (padrão: qualquer um)
    DIRECT        "1" para buscar a URL sem o proxy de cima (o script vira só proxy)
"""

import base64
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PROXY_URL = os.environ.get("PROXY_URL", "http://127.0.0.1:5050").strip()
TOKEN = os.environ.get("FETCH_TOKEN") or secrets.token_urlsafe(24)
PORT = int(os.environ.get("PORT", "8080"))
DIRECT = os.environ.get("DIRECT", "").strip().lower() in ("1", "true", "yes")

ALLOW_HOSTS = [
    host.strip().lower()
    for host in os.environ.get("ALLOW_HOSTS", "").split(",")
    if host.strip()
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def pipe(source, sink):
    """Copy the bytes of one socket to the other until the source ends."""
    try:
        while True:
            data = source.recv(65536)

            if not data:
                break

            sink.sendall(data)
    except OSError:
        pass
    finally:
        for sock in (source, sink):
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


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

    def authorized(self) -> bool:
        """Whether the client sent the token of the proxy."""
        header = self.headers.get("Proxy-Authorization", "")

        if not header.lower().startswith("basic "):
            return False

        try:
            decoded = base64.b64decode(header.split(" ", 1)[1]).decode("utf-8", "replace")
        except Exception:
            return False

        _, _, password = decoded.partition(":")

        return secrets.compare_digest(password, TOKEN)

    def refuse(self, status: int, message: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(message)))
        self.send_header("Cache-Control", "no-store")

        if status == 407:
            self.send_header("Proxy-Authenticate", 'Basic realm="pricebuddy"')

        self.end_headers()
        self.wfile.write(message.encode("utf-8"))

    def allowed(self, host: str) -> bool:
        return not ALLOW_HOSTS or host.lower() in ALLOW_HOSTS

    def do_CONNECT(self):  # noqa: N802 (nome do método do BaseHTTPRequestHandler)
        """The CONNECT of a proxy: a tunnel to the destination."""
        # After the tunnel the connection belongs to the client and to the
        # upstream, so the handler must not read a request from it.
        self.close_connection = True

        if not self.authorized():
            self.refuse(407, "proxy authentication required\n")
            return

        host, _, port = self.path.partition(":")
        port = int(port or 443)

        if not self.allowed(host):
            self.refuse(403, "host not allowed\n")
            return

        upstream = urlparse(PROXY_URL if "//" in PROXY_URL else "//" + PROXY_URL)
        upstream_host = upstream.hostname or "127.0.0.1"
        upstream_port = upstream.port or 8080

        try:
            socket_to_upstream = socket.create_connection((upstream_host, upstream_port), timeout=30)
        except OSError as e:
            self.refuse(502, f"the upstream proxy is not reachable: {e}\n")
            return

        request = f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n"

        if upstream.username:
            credentials = base64.b64encode(
                f"{upstream.username}:{upstream.password or ''}".encode()
            ).decode()
            request += f"Proxy-Authorization: Basic {credentials}\r\n"

        request += "Proxy-Connection: keep-alive\r\n\r\n"

        try:
            socket_to_upstream.sendall(request.encode())

            head = b""

            while b"\r\n\r\n" not in head:
                chunk = socket_to_upstream.recv(4096)

                if not chunk:
                    break

                head += chunk

            status = head.split(b"\r\n", 1)[0].decode("utf-8", "replace")

            if " 200" not in status:
                self.wfile.write(head or b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
                self.wfile.flush()
                socket_to_upstream.close()
                return
        except OSError as e:
            self.refuse(502, f"the upstream proxy failed: {e}\n")
            return

        self.wfile.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
        self.wfile.flush()

        self.connection.setblocking(True)
        socket_to_upstream.setblocking(True)

        to_upstream = threading.Thread(target=pipe, args=(self.connection, socket_to_upstream), daemon=True)
        to_client = threading.Thread(target=pipe, args=(socket_to_upstream, self.connection), daemon=True)

        to_upstream.start()
        to_client.start()

        to_upstream.join()
        to_client.join()

        socket_to_upstream.close()

    def do_GET(self):  # noqa: N802 (nome do método do BaseHTTPRequestHandler)
        # A request in absolute-form is a request of a proxy.
        if self.path.startswith("http://") or self.path.startswith("https://"):
            self.proxy_request()
            return

        query = parse_qs(urlparse(self.path).query)

        if query.get("token", [""])[0] != TOKEN:
            self.reply(403, b"forbidden\n")
            return

        url = query.get("url", [""])[0].strip()

        if not url.startswith(("http://", "https://")):
            self.reply(400, b"the url parameter must be http or https\n")
            return

        host = (urlparse(url).hostname or "").lower()

        if not self.allowed(host):
            self.reply(403, b"host not allowed\n")
            return

        self.fetch(url, query)

    def proxy_request(self) -> None:
        """A request of a proxy in absolute-form, answered with the page."""
        if not self.authorized():
            self.refuse(407, "proxy authentication required\n")
            return

        url = self.path
        host = (urlparse(url).hostname or "").lower()

        if not self.allowed(host):
            self.refuse(403, "host not allowed\n")
            return

        self.fetch(url, {})

    def fetch(self, url: str, query: dict) -> None:
        """Search the URL through the proxy of the machine and answer the body."""
        command = [
            "curl", "-sSL", "--compressed",
            "--max-time", "90",
            "--connect-timeout", "20",
            "-A", USER_AGENT,
            "-H", "Accept-Language: pt-BR,pt;q=0.9",
        ]

        cookie = query.get("cookie", [""])[0].strip()

        if cookie:
            command += ["-H", "Cookie: " + cookie]

        headers = query.get("header", [""])[0].strip()

        for header in headers.split(";"):
            if header.strip():
                command += ["-H", header.strip()]

        if not DIRECT and PROXY_URL:
            command += ["-x", PROXY_URL]

        with tempfile.NamedTemporaryFile() as body_file:
            command += [
                "-o", body_file.name,
                "-w", "%{content_type}",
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
    print(f"proxy      : {PROXY_URL}{' (direto)' if DIRECT else ''}")
    print(f"porta      : {PORT}")
    print(f"token      : {TOKEN}")
    print(f"hosts      : {', '.join(ALLOW_HOSTS) if ALLOW_HOSTS else 'qualquer um'}")
    print("fetch      : curl \"http://SEU_IP:%d/fetch?token=%s&url=https://exemplo.com\"" % (PORT, TOKEN))
    print("proxy      : proxy_url=http://SEU_IP:%d (com o token como senha)" % PORT)
    print("Ctrl+C para parar.")

    try:
        ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nparado.")
