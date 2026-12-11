import asyncio
import httpx
import pytest

from app.stripe_api import ErroStripe, Stripe, unix
from app.seguranca import mascarar


def cliente(handler):
    return Stripe("sk_test_abcdefghijklmnop", transport=httpx.MockTransport(handler))


def run(c):
    return asyncio.run(c)


def test_so_faz_get():
    metodos = []

    def h(req):
        metodos.append(req.method)
        return httpx.Response(200, json={"data": [], "has_more": False})
    c = cliente(h)
    run(c.get("/v1/balance"))
    run(c.lista("/v1/refunds", 5))
    assert set(metodos) == {"GET"}
    assert not hasattr(c, "post") and not hasattr(c, "delete")


def test_lista_pagina_e_corta_no_limite():
    paginas = {"": {"data": [{"id": f"a{i}"} for i in range(100)], "has_more": True},
               "a99": {"data": [{"id": f"b{i}"} for i in range(100)], "has_more": True}}

    def h(req):
        return httpx.Response(200, json=paginas[req.url.params.get("starting_after", "")])
    itens, mais = run(cliente(h).lista("/v1/payment_intents", 150))
    assert len(itens) == 150 and mais is True


def test_erros_sem_vazar_chave():
    assert "recusou a chave" in str(pytest.raises(ErroStripe, run, cliente(lambda r: httpx.Response(401, json={})).get("/x")).value)
    assert "permissão" in str(pytest.raises(ErroStripe, run, cliente(lambda r: httpx.Response(403, json={})).get("/x")).value)
    msg = str(pytest.raises(ErroStripe, run, cliente(lambda r: httpx.Response(400, json={"error": {"message": "chave sk_test_abcdefghijklmnop inválida"}})).get("/x")).value)
    assert "sk_test_abcdefghijklmnop" not in msg


def test_datas():
    assert unix("2026-11-05") < unix("2026-11-05", True)
    with pytest.raises(ErroStripe):
        unix("05/11/2026")


def test_mascara_chaves():
    s = str(mascarar({"chave": "sk_live_" + "a" * 30, "texto": "use rk_live_" + "b" * 30 + " ok", "whsec": "whsec_" + "c" * 30}))
    assert "a" * 30 not in s and "b" * 30 not in s and "c" * 30 not in s


def test_app_exige_segredo(monkeypatch):
    import importlib
    monkeypatch.setenv("MCP_SECRET", "x" * 30)
    monkeypatch.setenv("STRIPE_API_KEY", "sk_test_abcdefghijklmnop")
    from app import server
    importlib.reload(server)
    app = server.criar_app()

    async def chamar(path, headers=None):
        out = []

        async def send(m):
            out.append(m)

        async def receive():
            return {"type": "http.request", "body": b""}
        await app({"type": "http", "path": path, "headers": headers or [], "method": "GET", "query_string": b"", "raw_path": path.encode()}, receive, send)
        return out[0]["status"]
    assert asyncio.run(chamar("/health")) == 200
    assert asyncio.run(chamar("/errado/mcp")) == 404
    assert asyncio.run(chamar("/mcp")) == 404
