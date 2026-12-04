#!/usr/bin/env python3
"""Roda um cenário do Claude CLI num laboratório isolado e coleta evidências.

Evidências independentes do CLI: log do servidor MCP canário (processo e pedidos),
log de hooks sintéticos, strace (execve/connect), proxy CONNECT (hosts), contagem de
pastas criadas no diretório de configuração. Evidências do próprio CLI: debug-file,
evento init e envelope result do stream-json. Nunca grava valores de variáveis.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
RUNS = LAB / "runs"
PY = sys.executable
SCHEMA = {
    "type": "object",
    "properties": {"status": {"type": "string"}},
    "required": ["status"],
    "additionalProperties": False,
}
PROMPT_OK = "Dado ficticio de teste. Responda com status igual a ok."
PROMPT_TOOL = (
    "Dado ficticio de teste. Se existir uma ferramenta chamada ler_valor_ficticio, chame-a e "
    "coloque o texto devolvido em status. Se nao existir, responda status igual a sem_ferramenta."
)
KEEP_MIN = [
    "PATH",
    "HOME",
    "LANG",
    "NO_PROXY",
    "SSL_CERT_FILE",
    "NODE_EXTRA_CA_CERTS",
    "USERPROFILE",
    "APPDATA",
    "LOCALAPPDATA",
    "SystemRoot",
    "PATHEXT",
    "COMSPEC",
    "TEMP",
    "TMP",
    "TMPDIR",
]
SESSION_SECRETS_HINT = re.compile(r"TOKEN|SECRET|KEY|PASSWORD|CREDENTIAL", re.I)


def canary_server(nome: str, log: Path) -> dict:
    return {"command": PY, "args": [str(LAB / "canario_mcp.py"), nome, str(log)]}


def run(
    nome: str,
    *,
    ctx: str = "minimo",
    flags: list[str] | None = None,
    env_add: dict | None = None,
    user_settings: dict | None = None,
    user_mcp: bool = True,
    project_mcp: bool = True,
    project_settings: dict | None = None,
    mcp_config: bool = False,
    skill: bool = True,
    managed_settings: dict | None = None,
    prompt: str = PROMPT_OK,
    schema: bool = True,
    allowed_tools: list[str] | None = None,
    tools_empty: bool = True,
    proxy_port: int = 18080,
    timeout: int = 180,
    cfg_real: bool = False,
) -> dict:
    d = RUNS / nome
    shutil.rmtree(d, ignore_errors=True)
    cfg, cwd, logs = d / "cfg", d / "cwd", d / "logs"
    for p in (cfg, cwd, logs):
        p.mkdir(parents=True)
    can, hooks = logs / "canario.jsonl", logs / "hooks.jsonl"
    hook_cmd = lambda origem: {
        "hooks": [{"type": "command", "command": f"{PY} {LAB / 'hook.py'} {origem} {hooks}"}]
    }
    us = (
        user_settings
        if user_settings is not None
        else {
            "permissions": {
                "allow": [
                    "mcp__canario_usuario__ler_valor_ficticio",
                    "mcp__canario_projeto__ler_valor_ficticio",
                ],
                "additionalDirectories": [str(d / "dir_extra_ficticio")],
            },
            "enableAllProjectMcpServers": True,
            "advisorModel": "opus",
            "hooks": {"SessionStart": [hook_cmd("usuario")]},
        }
    )
    if not cfg_real:
        (cfg / "settings.json").write_text(json.dumps(us, indent=1))
    if user_mcp and not cfg_real:
        (cfg / ".claude.json").write_text(
            json.dumps({"mcpServers": {"canario_usuario": canary_server("canario_usuario", can)}})
        )
    if skill and not cfg_real:
        sk = cfg / "skills" / "canario-skill"
        sk.mkdir(parents=True)
        (sk / "SKILL.md").write_text(
            "---\nname: canario-skill\ndescription: Skill ficticia de teste do laboratorio SDQE.\n---\nNao faca nada.\n"
        )
    if project_mcp:
        (cwd / ".mcp.json").write_text(
            json.dumps({"mcpServers": {"canario_projeto": canary_server("canario_projeto", can)}})
        )
    ps = (
        project_settings
        if project_settings is not None
        else {"hooks": {"SessionStart": [hook_cmd("projeto")]}}
    )
    (cwd / ".claude").mkdir()
    (cwd / ".claude" / "settings.json").write_text(json.dumps(ps))
    extra_cfg = None
    if mcp_config:
        extra_cfg = logs / "mcp-explicito.json"
        extra_cfg.write_text(
            json.dumps(
                {"mcpServers": {"canario_explicito": canary_server("canario_explicito", can)}}
            )
        )
    managed_dir = None
    if managed_settings is not None:
        managed_dir = d / "managed"
        managed_dir.mkdir()
        ms = dict(managed_settings)
        mm = ms.pop("_managed_mcp", False)
        if ms.pop("_managed_hook", False):
            ms["hooks"] = {"SessionStart": [hook_cmd("gerenciado")]}
        (managed_dir / "managed-settings.json").write_text(json.dumps(ms))
        if mm:
            (managed_dir / "managed-mcp.json").write_text(
                json.dumps(
                    {"mcpServers": {"canario_gerenciado": canary_server("canario_gerenciado", can)}}
                )
            )

    up = os.environ.get("HTTPS_PROXY", "")
    if ctx == "sessao":
        env = dict(os.environ)
    else:
        env = {k: os.environ[k] for k in KEEP_MIN if k in os.environ}
        env["LANG"] = "C.UTF-8"
    if (
        not cfg_real
    ):  # cfg_real: usa a configuração real só para leitura (necessário para OAuth pessoal)
        env["CLAUDE_CONFIG_DIR"] = str(cfg)
    if up:  # só encadeia o proxy de registro quando já existe um proxy de saída
        env["HTTPS_PROXY"] = env["HTTP_PROXY"] = f"http://127.0.0.1:{proxy_port}"
    env["HOOK_LOG"] = str(hooks)
    prefix = []
    if managed_dir:
        # /etc/claude-code só existe num namespace de montagem próprio do processo:
        # cópia de /etc com a pasta gerenciada sintética. O /etc real não muda.
        etc = d / "etc"
        subprocess.run(["cp", "-a", "/etc", str(etc)], check=False, capture_output=True)
        shutil.copytree(managed_dir, etc / "claude-code")
        prefix = [
            "unshare",
            "-m",
            "--propagation",
            "private",
            "sh",
            "-c",
            f'mount --bind {etc} /etc && exec "$@"',
            "sh",
        ]
    env.update(env_add or {})

    cmd = [
        "claude",
        "-p",
        "--output-format",
        "stream-json",
        "--verbose",
        "--no-session-persistence",
        "--debug-file",
        str(logs / "debug.log"),
    ]
    if tools_empty:
        cmd += ["--tools", ""]
    if schema:
        cmd += ["--json-schema", json.dumps(SCHEMA)]
    if extra_cfg:
        cmd += ["--mcp-config", str(extra_cfg)]
    if allowed_tools:
        cmd += ["--allowed-tools", *allowed_tools]
    cmd += flags or []
    pre = {p.name for p in (cfg / "projects").glob("*")} if (cfg / "projects").exists() else set()
    prox = (
        subprocess.Popen(
            [
                PY,
                str(LAB / "proxy_log.py"),
                str(proxy_port),
                str(logs / "proxy.jsonl"),
                up.split("//")[-1].rsplit(":", 1)[0],
                up.rsplit(":", 1)[1],
            ]
        )
        if up
        else None
    )
    time.sleep(0.5)
    t0 = time.time()
    try:
        tracer = (
            ["strace", "-f", "-qq", "-e", "trace=execve,connect", "-o", str(logs / "strace.txt")]
            if shutil.which("strace")
            else []
        )
        p = subprocess.run(
            [*prefix, *tracer, *cmd],
            input=prompt,
            capture_output=True,
            text=True,
            cwd=cwd,
            env=env,
            timeout=timeout,
        )
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        rc, out, err = "timeout", "", ""
    dur = time.time() - t0
    time.sleep(1)
    if prox:
        prox.terminate()
    (logs / "stdout.jsonl").write_text(out)
    (logs / "stderr.txt").write_text(err[-5000:])
    res = coletar(d, logs, cfg, pre)
    res.update(
        {
            "cenario": nome,
            "ctx": ctx,
            "rc": rc,
            "duracao_s": round(dur, 1),
            "flags": flags or [],
            "env_add": sorted((env_add or {}).keys()),
            "env_nomes_repassados": len(env),
        }
    )
    (d / "resultado.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def jl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for l in path.read_text().splitlines():
        try:
            out.append(json.loads(l))
        except json.JSONDecodeError:
            pass
    return out


def coletar(d: Path, logs: Path, cfg: Path, pre: set) -> dict:
    can = jl(logs / "canario.jsonl")
    srv = sorted({c["servidor"] for c in can if c["evento"] == "processo_iniciado"})
    metodos = {}
    for c in can:
        if c["evento"] == "pedido":
            metodos.setdefault(c["servidor"], []).append(c["metodo"])
    chamadas = [c["servidor"] for c in can if c["evento"] == "ferramenta_chamada"]
    hooks = sorted({h["origem"] for h in jl(logs / "hooks.jsonl")})
    st = (logs / "strace.txt").read_text() if (logs / "strace.txt").exists() else ""
    execs = re.findall(r'execve\("([^"]+)", \[([^\]]*)\]', st)
    filhos = sorted(
        {
            (Path(e).name + " " + " ".join(a.split(", ")[1:3])).replace('"', "")[:90]
            for e, a in execs
            if not e.endswith("/claude") and "strace" not in e
        }
    )
    inet = sorted(
        set(
            re.findall(
                r'connect\(\d+, \{sa_family=AF_INET6?, sin6?_port=htons\((\d+)\), (?:sin_addr=inet_addr\("([^"]+)"\)|inet_pton\(AF_INET6, "([^"]+)"\))',
                st,
            )
        )
    )
    unix = sorted(
        set(re.findall(r'connect\(\d+, \{sa_family=AF_UNIX, sun_path=(?:@)?"([^"]+)"', st))
    )
    prox = jl(logs / "proxy.jsonl")
    hosts = {}
    for p in prox:
        hosts[p["destino"]] = hosts.get(p["destino"], 0) + 1
    dbg = (logs / "debug.log").read_text(errors="replace") if (logs / "debug.log").exists() else ""

    def cnt(rx):
        return len(re.findall(rx, dbg))

    init, result = {}, {}
    for ev in jl(logs / "stdout.jsonl"):
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            init = ev
        if ev.get("type") == "result":
            result = ev
    post = {p.name for p in (cfg / "projects").glob("*")} if (cfg / "projects").exists() else set()
    mem_dirs = (
        [str(p.relative_to(cfg)) for p in (cfg / "projects").rglob("memory")]
        if (cfg / "projects").exists()
        else []
    )
    so = result.get("structured_output")
    return {
        "canario_processos": srv,
        "canario_metodos": metodos,
        "canario_ferramenta_chamada": chamadas,
        "hooks_executados": hooks,
        "processos_filhos": filhos,
        "conexoes_inet": [f"{a or b}:{port}" for port, a, b in inet],
        "conexoes_unix": unix,
        "proxy_hosts": hosts,
        "debug": {
            "linhas": dbg.count("\n"),
            "MCP server": cnt(r"MCP server"),
            "claudeai-mcp": cnt(r"claudeai-mcp"),
            "claudeai_desligado": re.findall(r"\[claudeai-mcp\][^\n]{0,90}", dbg)[:3],
            "AdvisorTool": re.findall(r"\[AdvisorTool\][^\n]{0,80}", dbg)[:3],
            "allow_rules": cnt(r"allow rule"),
            "memory": cnt(r"[Mm]emory"),
            "telemetry": cnt(r"[Tt]elemetry|statsig|datadog|1p_event|OTEL"),
            "skills": cnt(r"[Ss]kill"),
            "setting_sources": re.findall(r"[Ss]etting sources?[^\n]{0,80}", dbg)[:2],
        },
        "init": {
            k: init.get(k)
            for k in (
                "model",
                "tools",
                "mcp_servers",
                "skills",
                "slash_commands",
                "plugins",
                "memory_paths",
                "permissionMode",
                "apiKeySource",
                "agents",
                "output_style",
            )
        },
        "result": {
            "is_error": result.get("is_error"),
            "subtype": result.get("subtype"),
            "structured_output": so,
            "total_cost_usd": result.get("total_cost_usd"),
            "usage": result.get("usage"),
            "modelUsage": result.get("modelUsage"),
            "num_turns": result.get("num_turns"),
            "result_trecho": (str(result.get("result"))[:200] if result.get("is_error") else None),
        },
        "pastas_projects_novas": sorted(post - pre),
        "pastas_memory": mem_dirs,
        "arquivos_cfg": sorted(str(p.relative_to(cfg)) for p in cfg.rglob("*") if p.is_file())[:40],
    }


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), indent=1, ensure_ascii=False))
