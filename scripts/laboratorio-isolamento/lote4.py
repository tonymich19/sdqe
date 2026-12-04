import json
from concurrent.futures import ThreadPoolExecutor

import rodar
from lote3 import DESL, PERFIL, G, T

SEM_STRICT = [f for f in PERFIL if f != "--strict-mcp-config"]
C = [
    (
        "V11d-gerenciado-perfil-sem-strict",
        dict(env_add=DESL, prompt=T, flags=SEM_STRICT, managed_settings=G),
    ),
    ("P1-r2", dict(env_add=DESL, prompt=T, flags=PERFIL)),
    ("P1-r3", dict(env_add=DESL, prompt=T, flags=PERFIL)),
]


def go(i_c):
    i, (n, kw) = i_c
    return n, rodar.run(n, proxy_port=18400 + i, **kw)


with ThreadPoolExecutor(3) as ex:
    for n, r in ex.map(go, enumerate(C)):
        res = r["result"]
        print(
            json.dumps(
                {
                    "cenario": n,
                    "rc": r["rc"],
                    "canario": r["canario_processos"],
                    "metodos": r["canario_metodos"],
                    "chamadas": r["canario_ferramenta_chamada"],
                    "hooks": r["hooks_executados"],
                    "tools": r["init"]["tools"],
                    "mcp": [
                        m["name"] + ":" + m["status"] + ":" + str(m.get("source"))
                        for m in (r["init"]["mcp_servers"] or [])
                    ],
                    "n_skills": len(r["init"]["skills"] or []),
                    "advisor": sorted(set(r["debug"]["AdvisorTool"])),
                    "mem": r["init"]["memory_paths"],
                    "proxy": r["proxy_hosts"],
                    "cost": res["total_cost_usd"],
                    "so": res["structured_output"],
                    "stderr": open(f"runs/{n}/logs/stderr.txt").read()[:300],
                },
                ensure_ascii=False,
            )
        )
