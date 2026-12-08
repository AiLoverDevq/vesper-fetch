#!/usr/bin/env python3
"""Public HTTPS downloader with pinned DNS, safe redirects, size limits and atomic writes."""
import hashlib
import http.client
import ipaddress
import json
import os
import pathlib
import socket
import ssl
import sys
import tempfile
import urllib.parse
import urllib.request

MAX_BYTES = 1800 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024
UA = "Vesper-Fetch/2.0"
MAX_REDIRECTS = 5


def validate_url(url):
    if not isinstance(url, str) or not url or any(ord(c) < 32 or ord(c) == 127 for c in url):
        raise ValueError("URL vazia ou contém caracteres de controle")
    p = urllib.parse.urlsplit(url)
    if p.scheme.lower() != "https" or not p.hostname or p.username or p.password:
        raise ValueError("Somente URLs HTTPS públicas são aceitas")
    try:
        port = p.port
    except ValueError as exc:
        raise ValueError("Porta inválida na URL") from exc
    if port not in (None, 443):
        raise ValueError("Somente HTTPS na porta 443 é permitido")
    host = p.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal", ".localhost")):
        raise ValueError("Host local/interno bloqueado")
    return p


def resolve_public(host, port):
    try:
        records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise OSError(f"Não foi possível resolver o host: {host}") from exc
    addresses = []
    for record in records:
        address = record[4][0].split("%", 1)[0]
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            raise ValueError("Destino IP não público bloqueado")
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise OSError("O host não retornou endereços IP")
    return addresses


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """Resolve once per connection, validates every address and connects to that IP."""

    def __init__(self, host, **kwargs):
        self._context = kwargs.pop("context", ssl.create_default_context())
        super().__init__(host, **kwargs)

    def connect(self):
        if self._tunnel_host:
            raise OSError("HTTPS proxy/tunnel não permitido neste downloader")
        port = self.port or 443
        addresses = resolve_public(self.host, port)
        last_error = None
        for address in addresses:
            try:
                raw = socket.create_connection((address, port), self.timeout, self.source_address)
                self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
                return
            except OSError as exc:
                last_error = exc
        raise OSError(f"Falha ao conectar ao host público: {last_error}")


class PinnedHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(PinnedHTTPSConnection, req, context=self._context)


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        count = getattr(req, "_vesper_redirect_count", 0) + 1
        if count > MAX_REDIRECTS:
            raise ValueError("Limite de redirecionamentos excedido")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            redirected._vesper_redirect_count = count
        return redirected


def download(url, output):
    validate_url(url)
    output = pathlib.Path(output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    total = 0
    fd, temp_name = tempfile.mkstemp(prefix=output.name + ".", suffix=".partial", dir=str(output.parent))
    os.close(fd)
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        PinnedHTTPSHandler(context=ssl.create_default_context()),
        SafeRedirect(),
    )
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    try:
        with opener.open(request, timeout=45) as response, open(temp_name, "wb") as stream:
            final_url = response.geturl()
            validate_url(final_url)
            if response.status < 200 or response.status >= 300:
                raise ValueError(f"Resposta HTTP inesperada: {response.status}")
            length = response.headers.get("Content-Length")
            if length:
                try:
                    expected = int(length)
                except ValueError as exc:
                    raise ValueError("Content-Length inválido") from exc
                if expected < 0 or expected > MAX_BYTES:
                    raise ValueError("Arquivo excede o limite de 1.8 GB")
            while True:
                block = response.read(CHUNK_SIZE)
                if not block:
                    break
                total += len(block)
                if total > MAX_BYTES:
                    raise ValueError("Arquivo excede o limite de 1.8 GB")
                stream.write(block)
                digest.update(block)
            if length and total != expected:
                raise IOError(f"Download incompleto: esperado {expected} bytes, recebido {total}")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, output)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise
    return {"path": str(output), "bytes": total, "sha256": digest.hexdigest(), "final_url": final_url}


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: download.py URL OUTPUT")
    print(json.dumps(download(sys.argv[1], sys.argv[2])))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("download error: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
