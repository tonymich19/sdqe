"""Registro das integrações por tecnologia."""

from sdqe.adapters.base import TechAdapter
from sdqe.adapters.node_test import NodeTestAdapter
from sdqe.adapters.python_pytest import PythonPytestAdapter

REGISTRY: dict[str, type[TechAdapter]] = {
    PythonPytestAdapter.name: PythonPytestAdapter,
    NodeTestAdapter.name: NodeTestAdapter,
}


def get_adapter(name: str, executable: str | None = None, timeout_s: float = 300.0) -> TechAdapter:
    try:
        cls = REGISTRY[name]
    except KeyError as exc:
        raise ValueError(
            f"integração desconhecida: {name!r}; disponíveis: {sorted(REGISTRY)}"
        ) from exc
    return cls(executable=executable, timeout_s=timeout_s)


__all__ = ["REGISTRY", "NodeTestAdapter", "PythonPytestAdapter", "TechAdapter", "get_adapter"]
