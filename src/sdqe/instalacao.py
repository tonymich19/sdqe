"""Mensagens do instalador (``scripts/instalar.sh``), testáveis sem instalar nada (AC-002).

* ``auth``: lê ``claude auth status --json`` da entrada e mostra só se há login e o método.
  Nunca mostra e-mail, organização, chaves ou tokens (HIST-012).
* ``versao``: avisa quando a versão do Claude CLI não está entre as validadas (HIST-021).

Uso: ``claude auth status --json | python -m sdqe.instalacao auth`` e
``python -m sdqe.instalacao versao "$(claude --version)"``.
"""

from __future__ import annotations

import json
import sys

from sdqe.llm.isolamento import VALIDATED_CLI_VERSIONS, parse_version

UNREADABLE = "Autenticação: não foi possível ler `claude auth status`"


def auth_lines(raw: str) -> list[str]:
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return [UNREADABLE]
    if not isinstance(data, dict):
        return [UNREADABLE]
    logged = bool(data.get("loggedIn"))
    method = data.get("authMethod")
    method = method if isinstance(method, str) and method else "não informado"
    lines = [f"Autenticado: {'sim' if logged else 'não'} (método: {method})"]
    if not logged:
        lines.append("Rode `claude auth login` (OAuth da sua conta) antes das etapas com IA.")
    return lines


def version_warning(version_text: str) -> str | None:
    v = parse_version(version_text)
    if v is not None and v in VALIDATED_CLI_VERSIONS:
        return None
    ok = ", ".join(sorted(VALIDATED_CLI_VERSIONS))
    return (
        f"Aviso: Claude CLI {v or '?'} não está entre as versões validadas para isolamento "
        f"({ok}). As etapas com IA ficam bloqueadas até validar. "
        "Veja docs/validacao-isolamento-cli.md"
    )


def main(argv: list[str]) -> int:
    if argv[:1] == ["auth"]:
        print("\n".join(auth_lines(sys.stdin.read())))
        return 0
    if argv[:1] == ["versao"]:
        msg = version_warning(argv[1] if len(argv) > 1 else "")
        if msg:
            print(msg)
        return 0
    print("uso: python -m sdqe.instalacao auth|versao <texto>", file=sys.stderr)
    return 2


if __name__ == "__main__":  # pragma: no cover - chamado pelo instalar.sh
    raise SystemExit(main(sys.argv[1:]))
