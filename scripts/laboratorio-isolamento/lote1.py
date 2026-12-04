import json
from concurrent.futures import ThreadPoolExecutor

import rodar

OFF = {"ENABLE_CLAUDEAI_MCP_SERVERS": "false"}
T = rodar.PROMPT_TOOL
C = [
    (
        "B2-sem-allow-rules",
        dict(env_add=OFF, prompt=T, user_settings={"enableAllProjectMcpServers": True}),
    ),
    ("V1a-strict", dict(env_add=OFF, prompt=T, flags=["--strict-mcp-config"])),
    (
        "V1b-strict-com-mcp-config-controle",
        dict(
            env_add=OFF,
            prompt=T,
            flags=["--strict-mcp-config"],
            mcp_config=True,
            allowed_tools=["mcp__canario_explicito__ler_valor_ficticio"],
        ),
    ),
    ("V3a-setting-sources-vazio", dict(env_add=OFF, prompt=T, flags=["--setting-sources", ""])),
    (
        "V3b-setting-sources-project-local",
        dict(env_add=OFF, prompt=T, flags=["--setting-sources", "project,local"]),
    ),
    ("V4-disable-slash", dict(env_add=OFF, flags=["--disable-slash-commands"])),
    (
        "V7a-disallowed-mcp-curinga",
        dict(env_add=OFF, prompt=T, flags=["--disallowed-tools", "mcp__*"]),
    ),
    (
        "V7b-disallowed-mcp-servidor",
        dict(
            env_add=OFF,
            prompt=T,
            flags=["--disallowed-tools", "mcp__canario_usuario", "mcp__canario_projeto"],
        ),
    ),
]


def go(i_c):
    i, (n, kw) = i_c
    try:
        return n, rodar.run(n, proxy_port=18100 + i, **kw)
    except Exception as e:
        return n, {"erro": repr(e)}


with ThreadPoolExecutor(4) as ex:
    for n, r in ex.map(go, enumerate(C)):
        if "erro" in r:
            print(n, r)
            continue
        print(
            json.dumps(
                {
                    "cenario": n,
                    "rc": r["rc"],
                    "canario": r["canario_processos"],
                    "chamadas": r["canario_ferramenta_chamada"],
                    "hooks": r["hooks_executados"],
                    "tools": r["init"]["tools"],
                    "mcp": [
                        m["name"] + ":" + m["status"] for m in (r["init"]["mcp_servers"] or [])
                    ],
                    "n_skills": len(r["init"]["skills"] or []),
                    "n_slash": len(r["init"]["slash_commands"] or []),
                    "advisor": r["debug"]["AdvisorTool"][:1],
                    "allow_rules": r["debug"]["allow_rules"],
                    "mem": r["init"]["memory_paths"],
                    "so": r["result"]["structured_output"],
                    "err": r["result"]["result_trecho"],
                    "stderr": open(f"runs/{n}/logs/stderr.txt").read()[:200],
                },
                ensure_ascii=False,
            )
        )
