"""Cliente enxuto, SOMENTE LEITURA (GET), da API da Stripe."""

from __future__ import annotations

import asyncio
import re
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

BASE = "https://api.stripe.com"
FUSO = timezone(timedelta(hours=-3))  # Brasília

STATUS_PAGAMENTO = {
    "succeeded": "pago", "processing": "processando", "requires_action": "aguardando o cliente (Pix/boleto/3DS)",
    "requires_payment_method": "sem pagamento (expirado ou recusado)", "requires_confirmation": "aguardando confirmação",
    "requires_capture": "autorizado, falta capturar", "canceled": "cancelado",
}
STATUS_ASSINATURA = {
    "active": "ativa", "trialing": "em teste", "past_due": "em atraso", "unpaid": "não paga", "canceled": "cancelada",
    "incomplete": "incompleta (checkout não concluído)", "incomplete_expired": "expirada sem pagar", "paused": "pausada",
}
STATUS_FATURA = {"draft": "rascunho", "open": "em aberto", "paid": "paga", "uncollectible": "incobrável", "void": "anulada"}


class ErroStripe(Exception):
    """Erro já em texto seguro para mostrar ao usuário."""


def unix(v: str, fim: bool = False) -> int:
    """AAAA-MM-DD -> timestamp unix no fuso de Brasília (início ou fim do dia)."""
    v = (v or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        raise ErroStripe(f"Data inválida: '{v}'. Use AAAA-MM-DD.")
    try:
        d = datetime.strptime(v, "%Y-%m-%d")
    except ValueError:
        raise ErroStripe(f"Data inválida: '{v}'.") from None
    d = d.replace(hour=23, minute=59, second=59, tzinfo=FUSO) if fim else d.replace(tzinfo=FUSO)
    return int(d.timestamp())


class Stripe:
    def __init__(self, chave: str, base: str = BASE, transport: httpx.AsyncBaseTransport | None = None):
        self._chave = chave
        self._http = httpx.AsyncClient(base_url=base, timeout=30, transport=transport,
                                       headers={"Authorization": f"Bearer {chave}", "Accept": "application/json"})

    def _limpo(self, texto: str) -> str:
        return str(texto).replace(self._chave, "••••") if self._chave else str(texto)

    async def get(self, caminho: str, params: list[tuple[str, Any]] | None = None) -> Any:
        """GET. Nunca envia nada que altere dados: este cliente não tem POST/DELETE."""
        q = [(k, v) for k, v in (params or []) if v not in (None, "")]
        r = None
        for tentativa in range(2):
            try:
                r = await self._http.get(caminho, params=q)
            except httpx.HTTPError as e:
                raise ErroStripe(f"Não consegui falar com a Stripe ({type(e).__name__}).") from None
            if r.status_code == 429 and tentativa == 0:
                await asyncio.sleep(3)
                continue
            break
        assert r is not None
        if r.status_code == 401:
            raise ErroStripe("A Stripe recusou a chave (401). Confira STRIPE_API_KEY.")
        if r.status_code == 403:
            raise ErroStripe("A chave não tem permissão para isso (403). Ajuste as permissões da chave restrita na Stripe.")
        if r.status_code == 404:
            raise ErroStripe("Não encontrei isso na Stripe (404).")
        if r.status_code == 429:
            raise ErroStripe("Limite de chamadas da Stripe atingido. Espere um pouco.")
        if r.status_code >= 400:
            try:
                msg = self._limpo(((r.json() or {}).get("error") or {}).get("message") or "")
            except ValueError:
                msg = ""
            raise ErroStripe(f"A Stripe respondeu {r.status_code}. {msg}".strip())
        try:
            return r.json()
        except ValueError:
            raise ErroStripe("Resposta inesperada da Stripe.") from None

    async def lista(self, caminho: str, limite: int, params: list[tuple[str, Any]] | None = None) -> tuple[list[dict], bool]:
        """Itens (mais recentes primeiro) e se há mais além do limite."""
        itens: list[dict] = []
        depois = ""
        mais = False
        while len(itens) < limite:
            lote = min(100, limite - len(itens))
            d = await self.get(caminho, [*(params or []), ("limit", lote), ("starting_after", depois)])
            dados = d.get("data") or []
            itens += dados
            mais = bool(d.get("has_more"))
            if not mais or not dados:
                break
            depois = dados[-1].get("id", "")
        return itens[:limite], mais
