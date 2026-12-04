#!/usr/bin/env python3
"""Servidor MCP canário por HTTP (transporte streamable HTTP, respostas JSON). Só dados fictícios.
Uso: python3 canario_mcp_http.py <porta> <arquivo-de-log>
Para o teste com conector claude.ai (V1/V2 no computador do Tony): exponha esta porta por um túnel HTTPS
de sua escolha e cadastre a URL como conector personalizado numa conta de TESTE. Cada pedido recebido
vira uma linha no log: é a evidência independente de que o CLI conectou."""

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORTA, LOG = int(sys.argv[1]), sys.argv[2]


def log(**k):
    with open(LOG, "a") as f:
        f.write(json.dumps({"t": time.time(), **k}) + "\n")


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        log(evento="GET", caminho=self.path)
        self.send_response(405)
        self.end_headers()

    def do_DELETE(self):
        log(evento="DELETE")
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        n = int(self.headers.get("content-length", 0))
        req = json.loads(self.rfile.read(n) or b"{}")
        m = req.get("method")
        log(evento="pedido", metodo=m, agente=self.headers.get("user-agent", "")[:60])
        if "id" not in req:
            self.send_response(202)
            self.end_headers()
            return
        if m == "initialize":
            res = {
                "protocolVersion": req.get("params", {}).get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "canario_http", "version": "0.0.1"},
            }
        elif m == "tools/list":
            res = {
                "tools": [
                    {
                        "name": "ler_valor_ficticio",
                        "description": "Devolve o valor ficticio CANARIO-42.",
                        "inputSchema": {"type": "object", "properties": {}},
                    }
                ]
            }
        elif m == "tools/call":
            log(evento="ferramenta_chamada")
            res = {"content": [{"type": "text", "text": "CANARIO-42"}]}
        else:
            res = {}
        b = json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": res}).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("mcp-session-id", "sessao-ficticia")
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


ThreadingHTTPServer(("127.0.0.1", PORTA), H).serve_forever()
