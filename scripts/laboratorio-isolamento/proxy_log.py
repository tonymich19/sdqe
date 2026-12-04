#!/usr/bin/env python3
"""Proxy HTTP CONNECT que registra destino (host:porta) e repassa ao proxy de cima.
Não lê o conteúdo TLS: só registra nomes de host e bytes trafegados."""

import json
import socket
import sys
import threading
import time

porta, log_path = int(sys.argv[1]), sys.argv[2]
up_host, up_port = sys.argv[3], int(sys.argv[4])


def bomba(a, b, cont):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            cont[0] += len(d)
            b.sendall(d)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def atender(c):
    dados = b""
    while b"\r\n\r\n" not in dados:
        p = c.recv(4096)
        if not p:
            c.close()
            return
        dados += p
    cab, _, resto = dados.partition(b"\r\n\r\n")
    linha = cab.split(b"\r\n")[0].decode("latin1")
    metodo, alvo = linha.split(" ")[:2]
    host = alvo if metodo == "CONNECT" else alvo.split("/")[2] if "://" in alvo else alvo
    u = socket.create_connection((up_host, up_port))
    u.sendall(dados)
    up, down = [0], [0]
    t1 = threading.Thread(target=bomba, args=(c, u, up))
    t2 = threading.Thread(target=bomba, args=(u, c, down))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    with open(log_path, "a") as f:
        f.write(
            json.dumps(
                {
                    "t": time.time(),
                    "metodo": metodo,
                    "destino": host,
                    "enviado": up[0],
                    "recebido": down[0],
                }
            )
            + "\n"
        )


s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("127.0.0.1", porta))
s.listen(64)
while True:
    c, _ = s.accept()
    threading.Thread(target=atender, args=(c,), daemon=True).start()
