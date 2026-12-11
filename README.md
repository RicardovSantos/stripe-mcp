<p align="center"><img src="docs/images/banner.svg" alt="stripe-mcp" width="100%"></p>

<p align="center">
  <a href="https://github.com/RicardovSantos/stripe-mcp/actions/workflows/ci.yml"><img src="https://github.com/RicardovSantos/stripe-mcp/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.12-3776ab" alt="Python 3.12">
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-green" alt="MIT">
</p>

Servidor [MCP](https://modelcontextprotocol.io) que deixa o Claude (ou qualquer cliente MCP) conferir a sua [Stripe](https://stripe.com): cartão, Pix e boleto, assinaturas, faturas, reembolsos, contestações, saldo e webhooks. É **somente leitura**: o cliente da API só faz `GET`, então não existe ferramenta que cobre, reembolse, cancele ou transfira.

<p align="center"><img src="docs/images/fluxo-leitura.svg" alt="Do pedido ao dado da Stripe" width="90%"></p>

## Por que eu fiz este MCP

| Problema | Solução |
|---|---|
| Para saber se a assinatura de um cliente do meu SaaS foi paga, ou se os webhooks chegaram, eu precisava abrir o painel da Stripe. | Servidor só de leitura (o cliente da API só faz GET), com busca pela referência que o próprio app grava nos metadados. |

## Ferramentas

| Ferramenta | O que faz |
|---|---|
| `testar_conexao`, `saldo` | Confere a chave e mostra a conta, o modo (real ou teste) e o saldo |
| `listar_pagamentos`, `ver_pagamento`, `resumo_periodo` | Pagamentos com filtros, detalhe com taxa e líquido, totais do período |
| `buscar_por_referencia` | Acha o pagamento pelo id gravado nos metadados da cobrança (veja abaixo) |
| `listar_assinaturas`, `ver_assinatura`, `listar_faturas` | Assinaturas de cartão e faturas mensais |
| `listar_reembolsos`, `listar_contestacoes`, `buscar_cliente` | Demais leituras |
| `listar_eventos`, `ver_webhooks` | O que a Stripe tentou avisar e quais destinos de webhook existem |

### Referências nos metadados

Se a sua aplicação grava ids próprios nos metadados das cobranças, `buscar_por_referencia` os encontra. As chaves esperadas são `ref_charge_id` (Pix/boleto avulsos), `ref_subscription_id` e `ref_tenant_id` (assinaturas). Para usar outros nomes, substitua essas três chaves em `app/server.py`.

## Começando

```bash
git clone https://github.com/RicardovSantos/stripe-mcp
cd stripe-mcp
cp .env.example .env        # preencha STRIPE_API_KEY e MCP_SECRET
docker compose up --build   # ou: pip install -r requirements.txt && python -m app.server
```

Endpoint: `http://127.0.0.1:8000/<MCP_SECRET>/mcp`. Para expor na internet, coloque um proxy reverso com HTTPS na frente. No Claude: *Configurações → Conectores → Adicionar conector personalizado*. Clientes que enviam cabeçalho também podem usar `Authorization: Bearer <MCP_SECRET>`.

### Variáveis de ambiente

| Variável | Obrigatória | Onde obter / para quê |
|---|---|---|
| `STRIPE_API_KEY` | **sim** | Stripe Dashboard → *Developers → API keys*. Crie uma **chave restrita** só com permissões de leitura. Guarde no painel de segredos do host, **nunca** no repositório |
| `MCP_SECRET` | **sim** | Segredo do endpoint, mínimo 24 caracteres. Gere com `python -c "import secrets;print(secrets.token_urlsafe(32))"`. Sem ele o servidor não sobe |
| `PORT` | não | Padrão `8000` |

Comece com uma chave de **teste** (`sk_test_...` ou `rk_test_...`) para conhecer as ferramentas sem tocar em dados reais.

## Testes

```bash
pip install -r requirements.txt pytest
python -m pytest -q
```

Os testes usam transporte HTTP simulado: não precisam de rede nem de chave real. O CI roda testes e varredura de segredos (gitleaks) a cada push.

## Segurança e limitações

Veja [SECURITY.md](SECURITY.md). Em resumo: só `GET`, chave mascarada e fora da URL, segredo obrigatório comparado em tempo constante, 404 para qualquer caminho sem o segredo, imagem sem root. Limitações assumidas: o segredo pode ir na URL (logs de proxy podem registrá-la), a proteção contra DNS rebinding do SDK está desligada, e não há TLS embutido.

## Licença

[MIT](LICENSE) · Ricardo Santos
