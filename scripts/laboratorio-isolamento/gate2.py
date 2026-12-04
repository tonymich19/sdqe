"""Sonda na mesma sessão: 1ª mensagem sintética, verificação, 2ª mensagem (dado fictício do 'projeto')."""

import json
import os
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
from lote3 import DESL, PERFIL

base = str(LAB / "runs" / "gate2")
os.makedirs(base + "/cfg", exist_ok=True)
os.makedirs(base + "/cwd", exist_ok=True)
env = {
    k: os.environ[k]
    for k in ["PATH", "HOME", "NO_PROXY", "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "HTTPS_PROXY"]
    if k in os.environ
}
env.update(DESL)
env["LANG"] = "C.UTF-8"
env["CLAUDE_CONFIG_DIR"] = base + "/cfg"
dbg = base + "/debug.log"
cmd = [
    "claude",
    "-p",
    "--input-format",
    "stream-json",
    "--output-format",
    "stream-json",
    "--verbose",
    "--no-session-persistence",
    "--tools",
    "",
    "--debug-file",
    dbg,
    "--json-schema",
    json.dumps(
        {"type": "object", "properties": {"status": {"type": "string"}}, "required": ["status"]}
    ),
    *PERFIL,
]
if len(sys.argv) > 1:
    json.dump(
        {
            "mcpServers": {
                "canario_explicito": {
                    "command": sys.executable,
                    "args": [
                        str(LAB / "canario_mcp.py"),
                        "canario_explicito",
                        base + "/canario.jsonl",
                    ],
                }
            }
        },
        open(base + "/mcp.json", "w"),
    )
    cmd += ["--mcp-config", base + "/mcp.json"]
p = subprocess.Popen(
    cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=base + "/cwd", env=env
)


def send(t):
    p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": t}}) + "\n")
    p.stdin.flush()


def until_result():
    evs = []
    for line in p.stdout:
        ev = json.loads(line)
        evs.append(ev)
        if ev.get("type") == "result":
            return evs


send("Sonda SDQE: responda status ok.")
e1 = until_result()
init = [e for e in e1 if e.get("subtype") == "init"][0]
r1 = e1[-1]
viol = []
if init["tools"] != ["StructuredOutput"]:
    viol.append("tools")
if init["mcp_servers"]:
    viol.append("mcp")
if init.get("skills"):
    viol.append("skills")
d = open(dbg).read()
import re

if re.search(
    r"MCP server \"[^\"]+\": (Starting connection|Successfully connected)|\[MCP\] Server \"[^\"]+\" connected",
    d,
):
    viol.append("debug_mcp")
print("sonda:", r1.get("structured_output"), "violacoes:", viol, "custo", r1.get("total_cost_usd"))
if viol:
    p.kill()
    print("interrompido antes de enviar o dado do projeto; mensagens enviadas: 1 (sintetica)")
    sys.exit(2)
send(
    "Dado ficticio do projeto: CA-001 reservar 6 com estoque 5 deve ser recusado. Responda status com uma palavra."
)
e2 = until_result()
r2 = e2[-1]
inits2 = [e for e in e2 if e.get("subtype") == "init"]
print(
    "chamada real:",
    r2.get("structured_output"),
    "novo init no 2o turno:",
    [(i["tools"], i["mcp_servers"]) for i in inits2],
    "custo acumulado",
    r2.get("total_cost_usd"),
    "modelUsage",
    list((r2.get("modelUsage") or {}).keys()),
)
p.stdin.close()
p.wait()
d2 = open(dbg).read()
print(
    "conexoes MCP no debug ao fim:",
    len(re.findall(r"MCP server \"[^\"]+\": Successfully connected", d2)),
)
