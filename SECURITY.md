# Segurança

## Modelo de ameaça (resumo)

O servidor é **somente leitura** sobre a sua conta Stripe: o cliente da API só faz `GET`, então não existe ferramenta que cobre, reembolse, cancele ou transfira.

| Risco | Defesa |
|---|---|
| Acesso sem credencial | `MCP_SECRET` com no mínimo 24 caracteres; sem ele (e sem `STRIPE_API_KEY`) o servidor **recusa subir**. Comparação em tempo constante (`hmac.compare_digest`) |
| Descoberta do endpoint | Qualquer caminho sem o segredo responde 404; `/health` devolve só status |
| Vazamento da chave da Stripe | A chave fica só em variável de ambiente, fora da URL, e é mascarada em saída e erros (`sk_`, `rk_`, `whsec_`) |
| Dinheiro movimentado por engano ou por texto injetado | Não há chamada de escrita no código. Use ainda uma **chave restrita** só com leitura, que bloqueia escrita na própria Stripe |
| Dados do pagador | O e-mail aparece; número de cartão e documentos nunca |
| Texto de terceiros virar instrução | Descrições e nomes vindos da Stripe são tratados como dados |
| Container com privilégio demais | A imagem roda como usuário sem privilégios (uid 10001) |

## O que **não** está coberto

- O segredo vai na URL (`/<MCP_SECRET>/mcp`) por compatibilidade com clientes MCP que não enviam cabeçalho. Logs de proxy reverso podem registrar a URL: trate-a como senha e **não** a monitore em ferramentas externas. O cabeçalho `Authorization: Bearer` também é aceito e é preferível quando o cliente suporta.
- A proteção contra DNS rebinding do SDK está desligada (o servidor roda atrás de proxy com domínio próprio); o segredo é a defesa.
- Não há TLS embutido: use proxy reverso com HTTPS.
- Não há limite de requisições de entrada: use o do proxy. A Stripe aplica o próprio limite de taxa na API.
- O segredo é único e compartilhado, sem rotação automática. Para trocar, mude `MCP_SECRET` e reinicie.

## Reportar uma vulnerabilidade

Abra uma *security advisory* privada em **Security → Report a vulnerability** neste repositório. Não abra issue pública com detalhes de exploração.
