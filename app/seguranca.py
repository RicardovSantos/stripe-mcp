"""Mascaramento de segredos na saída."""

from __future__ import annotations

import re
from typing import Any

CHAVE_SENSIVEL = re.compile(
    r"(pass|pwd|secret|token|key|private|credential|auth|cookie|session|salt|signature|client_secret)",
    re.IGNORECASE,
)

PADROES_TEXTO = [
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]{8,}"), r"\1••••"),
    (re.compile(r"\b(sk|pk|rk|whsec)_(live|test)?_?[A-Za-z0-9]{12,}\b"), "••••(chave)"),
    (re.compile(r"\bwhsec_[A-Za-z0-9]{12,}\b"), "••••(segredo)"),
]


def mascarar_texto(texto: str) -> str:
    for padrao, troca in PADROES_TEXTO:
        texto = padrao.sub(troca, texto)
    return texto


def valor_mascarado(v: str) -> str:
    return f"•••• ({len(v)} caracteres)" if v else ""


def mascarar(obj: Any) -> Any:
    """Percorre JSON e esconde segredos: chaves sensíveis e padrões em texto."""
    if isinstance(obj, dict):
        saida = {}
        for k, v in obj.items():
            if isinstance(v, (str, int, float)) and not isinstance(v, bool) and v != "" \
                    and CHAVE_SENSIVEL.search(str(k)) and not str(v).startswith("••••"):
                saida[k] = valor_mascarado(str(v))
            else:
                saida[k] = mascarar(v)
        return saida
    if isinstance(obj, list):
        return [mascarar(v) for v in obj]
    if isinstance(obj, str):
        return mascarar_texto(obj)
    return obj
