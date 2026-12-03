"""Mascaramento de segredos em textos e relatórios (RNF02).

Escolha de implementação: padrões conhecidos de credenciais, atribuições do tipo
``senha=...`` e valores de variáveis de ambiente cujo nome sugere segredo. O texto
mascarado vira ``[REDACTED]``. É uma defesa em profundidade, não uma garantia de que
qualquer segredo possível será reconhecido.
"""

from __future__ import annotations

import os
import re
from typing import Any

MASK = "[REDACTED]"

_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[abpr]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-~+/]{12,}=*"),
]
_ASSIGN = re.compile(
    r"(?i)\b([A-Za-z_]*(?:password|passwd|senha|secret|token|api[_-]?key|credential)"
    r"[A-Za-z_]*)\s*([:=])\s*(['\"]?)([^\s'\",;]{4,})\3"
)
_ENV_NAME = re.compile(r"(?i)(TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|APIKEY|CREDENTIAL|PRIVATE)")


def _env_secrets() -> list[str]:
    values = [v for k, v in os.environ.items() if _ENV_NAME.search(k) and len(v) >= 8]
    return sorted(set(values), key=len, reverse=True)


def redact(text: str) -> str:
    if not text:
        return text
    for value in _env_secrets():
        text = text.replace(value, MASK)
    for pattern in _PATTERNS:
        text = pattern.sub(MASK, text)
    return _ASSIGN.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}{MASK}{m.group(3)}", text)


def redact_obj(value: Any) -> Any:
    """Aplica :func:`redact` a todas as strings de uma estrutura JSON."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_obj(v) for v in value]
    if isinstance(value, dict):
        return {k: redact_obj(v) for k, v in value.items()}
    return value
