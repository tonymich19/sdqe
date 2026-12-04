"""Registro das integrações por tecnologia."""

from sdqe.adapters.base import TechAdapter
from sdqe.adapters.command import CommandAdapter, CommandConfig
from sdqe.adapters.node_test import NodeTestAdapter
from sdqe.adapters.python_pytest import PythonPytestAdapter

REGISTRY: dict[str, type[TechAdapter]] = {
    PythonPytestAdapter.name: PythonPytestAdapter,
    NodeTestAdapter.name: NodeTestAdapter,
    CommandAdapter.name: CommandAdapter,
}


def get_adapter(
    name: str,
    executable: str | None = None,
    timeout_s: float = 300.0,
    command: CommandConfig | None = None,
) -> TechAdapter:
    if name not in REGISTRY:
        raise ValueError(f"integração desconhecida: {name!r}; disponíveis: {sorted(REGISTRY)}")
    if name == CommandAdapter.name:
        return CommandAdapter(executable=executable, timeout_s=timeout_s, config=command)
    return REGISTRY[name](executable=executable, timeout_s=timeout_s)


__all__ = [
    "REGISTRY",
    "CommandAdapter",
    "CommandConfig",
    "NodeTestAdapter",
    "PythonPytestAdapter",
    "TechAdapter",
    "get_adapter",
]
