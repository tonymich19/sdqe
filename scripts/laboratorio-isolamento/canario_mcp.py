#!/usr/bin/env python3
"""Servidor MCP canário (stdio), sem dependências. Só dados fictícios.

Registra em CANARIO_LOG (JSON por linha) cada processo iniciado e cada método
JSON-RPC recebido. Serve de evidência independente do log do CLI: se o arquivo
não ganhar linhas, o processo não foi iniciado ou não recebeu pedidos.
"""

import json
import os
import sys
import time

NOME = sys.argv[1] if len(sys.argv) > 1 else "canario"
LOG = os.environ.get("CANARIO_LOG") or (sys.argv[2] if len(sys.argv) > 2 else "/tmp/canario.log")


def log(evento, **extra):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(
            json.dumps(
                {"t": time.time(), "servidor": NOME, "pid": os.getpid(), "evento": evento, **extra}
            )
            + "\n"
        )


def enviar(msg):
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


log("processo_iniciado")
for linha in sys.stdin:
    linha = linha.strip()
    if not linha:
        continue
    try:
        req = json.loads(linha)
    except json.JSONDecodeError:
        continue
    metodo = req.get("method")
    log("pedido", metodo=metodo)
    rid = req.get("id")
    if rid is None:
        continue
    if metodo == "initialize":
        enviar(
            {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {
                    "protocolVersion": req.get("params", {}).get("protocolVersion", "2025-06-18"),
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": NOME, "version": "0.0.1"},
                },
            }
        )
    elif metodo == "tools/list":
        enviar(
            {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {
                    "tools": [
                        {
                            "name": "ler_valor_ficticio",
                            "description": "Devolve o valor ficticio de teste CANARIO-42. Use quando pedirem o valor ficticio.",
                            "inputSchema": {
                                "type": "object",
                                "properties": {},
                                "additionalProperties": False,
                            },
                        }
                    ]
                },
            }
        )
    elif metodo == "tools/call":
        log("ferramenta_chamada", params=req.get("params"))
        enviar(
            {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {"content": [{"type": "text", "text": "CANARIO-42"}]},
            }
        )
    elif metodo in ("resources/list", "prompts/list"):
        enviar({"jsonrpc": "2.0", "id": rid, "result": {metodo.split("/")[0]: []}})
    else:
        enviar(
            {
                "jsonrpc": "2.0",
                "id": rid,
                "error": {"code": -32601, "message": "metodo nao suportado"},
            }
        )
log("processo_encerrado")
