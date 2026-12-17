# Guia de configuração — Lojas brasileiras no PriceBuddy

Configuração da instância local do PriceBuddy para monitorar **12 lojas brasileiras**,
com preço em **BRL** e locale **pt_BR**, incluindo as lojas com vários vendedores
(Mercado Livre, Netshoes, Magalu) com busca por **CEP**.

---

## 1. O que foi entregue

| Item | Onde |
|---|---|
| Branch com as melhorias | `supergarotinho/pricebuddy` → branch `feat/brazilian-stores` |
| 4 novos scraper providers | `mercadolivre`, `vtex`, `kabum`, `shopify` |
| Preset com as 12 lojas | `database/seeders/Stores/brazil.php` |
| Comando de setup | `php artisan buddy:setup-stores brazil` |
| Documentação (EN) | `docs/docs/stores-brazil.md` no repositório |
| Testes | 38 testes de provider + 6 do comando de setup |

**Por que um comando novo?** O `buddy:create-stores` cria apenas as lojas. Uma loja
que usa um *scraper provider* precisa de uma **instância** desse provider (o registro
que guarda o CEP e o cupom padrão), e esse comando não cria. O
`buddy:setup-stores` cria os dois.

---

## 2. As 12 lojas

| # | Loja | Domínio | Scraper service | CEP | Cupom | Observação |
|---|---|---|---|---|---|---|
| 1 | Mercado Livre BR | `mercadolivre.com.br` | provider `mercadolivre` | ✅ | — | Multi-vendedor + frete por CEP (endpoint "formas de envio") |
| 2 | KaBuM | `kabum.com.br` | provider `kabum` | — | ✅ | Preço já com o cupom do produto |
| 3 | Netshoes | `netshoes.com.br` | provider `vtex` | ✅ | — | Marketplace VTEX |
| 4 | Magazine Luiza | `magazineluiza.com.br` | provider `vtex` | ✅ | — | Marketplace VTEX |
| 5 | Pague Menos | `paguemenos.com.br` | provider `vtex` | ✅ | — | VTEX |
| 6 | Drogasil | `drogasil.com.br` | provider `vtex` | ✅ | — | Usa a API da conta `drogariasp` (site tem proteção Akamai) |
| 7 | Livestore Online | `livestoreonline.com.br` | HTTP | — | — | Nuvemshop/Tiendanube |
| 8 | Undo Store | `undostore.com` | provider `shopify` | — | — | Shopify (`.com`, não `.com.br`) |
| 9 | Alligator Shop | `alligatorshop.com.br` | Browser (API) | — | — | Dooca + proteção Azion |
| 10 | Smart Info Store | `smartinfostore.com.br` | Browser (API) | — | — | Dooca + proteção Azion |
| 11 | Gigantec | `gigantec.com.br` | Browser (API) | — | — | Magento + Cloudflare |
| 12 | Pichau | `pichau.com.br` | Browser (API) | — | — | **Site fora do ar** (manutenção) |

> **Divergências de nome em relação ao enunciado** (registradas no preset):
> "Livestore" = Livestore Online (`livestoreonline.com.br`); "Aligator" = Alligator Shop
> (`alligatorshop.com.br` — `aligator.com.br` é uma agência de marketing);
> "Gigantech" = Gigantec (`gigantec.com.br` — `gigantech.com.br` é alias quebrado).

---

## 3. Passo 1 — Subir a imagem com as melhorias

A instância local usa hoje a imagem oficial `jez500/pricebuddy:latest`, que **não tem**
os providers novos. É preciso construir uma imagem a partir da branch:

```bash
git clone --branch feat/brazilian-stores https://github.com/supergarotinho/pricebuddy.git
cd pricebuddy
docker build -f docker/php.dockerfile -t pricebuddy-br:latest .
```

Esse é exatamente o build do CI oficial (`docker/php.dockerfile` com o contexto na raiz
do repo), então o resultado é equivalente à imagem publicada. As bases
`jez500/pricebuddy-tests-8.4` e `jez500/pricebuddy-base-8.4` são públicas no Docker Hub,
não é preciso buildar as base.

> O build compila o front-end e a documentação, então leva alguns minutos.
> Se preferir, no `docker-compose.yml` dá para usar `build:` em vez de `image:`:
>
> ```yaml
> services:
>   app:
>     build:
>       context: ./pricebuddy          # o clone local da branch
>       dockerfile: docker/php.dockerfile
>     image: pricebuddy-br:latest
> ```

Depois, no `docker-compose.yml` do seu `local-proxy`:

```yaml
services:
  app:
    image: pricebuddy-br:latest   # <- era jez500/pricebuddy:latest
```

```bash
docker compose up -d --force-recreate app
docker compose exec app php artisan migrate --force
```

> `buddy:init-db` (usado só em installs novos) agora passa pelo `buddy:setup-stores`,
> então ele já cria os providers junto com as lojas. Não é preciso rodar nada além
> do passo 2 em installs existentes.

---

## 4. Passo 2 — Criar os providers e as 12 lojas

```bash
docker compose exec app php artisan buddy:setup-stores brazil
```

O comando imprime uma linha por provider e uma por loja:

```
Provider created    Mercado Livre
Provider created    VTEX
Provider created    KaBuM
Provider created    Shopify
Created             Mercado Livre BR
Created             KaBuM
...
```

### Opções do comando

| Opção | Efeito |
|---|---|
| `--cep=01310-100` | Define o CEP de todas as lojas que usam CEP (default do preset: `01310-100`) |
| `--coupon=CUPOM10` | Define o cupom das lojas que usam cupom (default: vazio) |
| `--update` | Substitui a configuração das lojas que já existem (sobrescreve ajustes manuais) |

Exemplo com outro CEP:

```bash
docker compose exec app php artisan buddy:setup-stores brazil --cep=90010-000
```

> Para instalar do zero já com as lojas: defina `DEFAULT_STORES_COUNTRY=brazil` no
> `.env` antes do `buddy:init-db`. O `buddy:init-db` agora usa o
> `buddy:setup-stores`, então os providers são criados junto.

---

## 5. Passo 3 — Ajustar o CEP por loja

O CEP do comando é o **padrão**. Para mudar em uma loja específica:

**Stores → [loja] → Editar → aba Advanced → Provider options**:

```text
zip_code=90010-000
```

Opções aceitas por provider:

| Opção | Provider | Para quê |
|---|---|---|
| `zip_code` | `mercadolivre`, `vtex` | Frete e checagem de entrega para o CEP |
| `vtex_account` | `vtex` | Nome da conta VTEX (ex.: `drogariasp`) — contorna bloqueio do site |
| `coupon` | `kabum` | Código do cupom a conferir |

Uma opção que o provider não reconhece é ignorada (e o PriceBuddy grava um aviso no log).

Para mudar o padrão de todas as lojas de um provider:
**Settings → Scraping → Scraper providers → [provider] → Default CEP**.

---

## 6. Passo 4 — Mercado Livre (multi-vendedor + frete por CEP)

O provider do Mercado Livre faz, a cada scrape:

1. Lê o item da URL na API (`/items/{id}`).
2. Lê os demais itens do **produto de catálogo** (`/products/{id}/items`) — são as
   ofertas dos outros vendedores.
3. Lê as **opções de envio de cada oferta para o CEP** (`/items/{id}/shipping_options?zip_code={CEP}`).
   É exatamente o dado do botão **"formas de envio e prazos"** do anúncio.
4. Escolhe a oferta com o menor **preço total** (preço + frete).

Item sem estoque para o CEP responde 404 no endpoint de envio → essa oferta é
descartada, porque o item não chega ao CEP.

**Preço monitorado:** `total_price` (preço + frete do CEP), porque é o que se paga.
O preço do item sozinho fica em `product_price`.

### Multi-vendedor real (token OAuth)

O item e o frete são públicos, mas a **lista de ofertas do produto de catálogo exige
token**. Para comparar todos os vendedores:

1. Crie um app gratuito em <https://developers.mercadolivre.com.br/>.
2. Em **Settings → Scraping → Scraper providers → Mercado Livre**, preencha
   **Client ID** e **Client secret** e salve (o secret é gravado criptografado).
3. Teste a loja.

Sem o token o provider continua funcionando, mas usa só a oferta da URL.

---

## 7. Passo 5 — KaBuM com cupom (detecção automática)

A KaBuM anexa um cupom ao produto e **mostra o cupom na própria página**, ao lado do
botão que aplica o cupom no valor. O preço exibido na página é **sem** o cupom —
por isso o provider lê o cupom da página, aplica o desconto e monitora o preço
que o comprador realmente paga.

**Não é preciso configurar nada**: o cupom é detectado sozinho.

| O que vem do | Onde |
|---|---|
| Código do cupom | `stamps.title` da página (`CUPOM AMDNATALINO` → `AMDNATALINO`) |
| Desconto | Texto do stamp (`"ganhe 12% OFF neste item"`) — também aceita valor fixo (`"R$ 50 OFF"`) |
| Validade, condições, usos restantes | Serviço de cupons `themes.kabum.com.br/cupom/{CODIGO}.json` |

**Exemplo real (938497, AMD Ryzen 7 5700):**

| Campo | Valor |
|---|---|
| `price` (monitorado, com cupom) | **R$ 967,99** |
| `product_price` (sem cupom) | R$ 1.099,99 |
| `list_price` | R$ 1.352,93 |
| `coupon` | `AMDNATALINO` |
| `coupon_discount_percentage` | `12` |
| `coupon_valid` | `true` (válido até 18/12/2026, 200 usos restantes) |

> Sobre o centavo: 1.099,99 × 0,88 = **967,99**. Os R$ 968,00 exatos acontecem
> quando o preço da campanha é R$ 1.100,00 (o preço da KaBuM oscila entre
> R$ 1.099,99 e R$ 1.149,99). O provider aplica o mesmo cálculo da KaBuM.

Para **conferir** se o cupom do produto é o que você quer:

- **Na loja** (Provider options): `coupon=AMDNATALINO`
- **No provider** (Settings → Scraping → Scraper providers → KaBuM → Default coupon): `AMDNATALINO`

Nesse caso o provider valida o código informado no serviço de cupons (separadamente
do cupom da página) e informa se ele é válido, até quando e quantos usos restam.
Um código inexistente é reportado como inválido.

---

## 8. Passo 6 — Testar cada loja

**Stores → [loja] → Test** e use a *test URL* de cada loja. A tela de teste mostra
título, preço, imagem, disponibilidade e **frete/prazo de entrega**, o que confirma
que o CEP está sendo aplicado.

URLs de teste do preset:

| Loja | URL de teste |
|---|---|
| Mercado Livre | `https://produto.mercadolivre.com.br/MLB-4755564328-notebook-gamer-asus-rog-strix-g16-g614jir-n3054w-i9-rtx4070-_JM` |
| KaBuM | `https://www.kabum.com.br/produto/938497/processador-amd-ryzen-7-5700-...` |
| Netshoes | `https://www.netshoes.com.br/p/chuteira-campo-mizuno-morelia-classic-unissex-2FU-8377-114` |
| Magazine Luiza | `https://www.magazineluiza.com.br/console-sony-playstation-5-slim-digital-825-gb-branco/p/cb167fbh9g/ga/gap5/` |
| Pague Menos | `https://www.paguemenos.com.br/power-calcio-600mg-com-60-comprimidos/p/40979` |
| Drogasil | `https://www.drogasil.com.br/dr-good-melatonina-0-21mg-60-unidades.html` |
| Livestore Online | `https://www.livestoreonline.com.br/produtos/memoria-ram-corsair-vengeance-32gb-.../` |
| Undo Store | `https://undostore.com/products/the-surfer-people-on-t` |
| Alligator Shop | `https://www.alligatorshop.com.br/produtos` |
| Smart Info Store | `https://www.smartinfostore.com.br/placa-de-video-leadertech-rx580-8gb-gddr5-256-bits-pv-lt-rx580-8g-d5` |
| Gigantec | `https://www.gigantec.com.br/` |
| Pichau | `https://www.pichau.com.br/computador-pichau-gamer-orpheus-...-45808` |

---

## 9. O que já foi verificado (smoke test real)

| Loja | Resultado |
|---|---|
| KaBuM (938497) | ✅ R$ **967,99** com o cupom AMDNATALINO detectado na página (12%), preço sem cupom R$ 1.099,99, cupom válido até 18/12 com 200 usos restantes |
| Pague Menos (VTEX) | ✅ R$ 45,99 + frete R$ 4,90 "Econômica" 1 dia (CEP 01310-100) |
| Drogasil (VTEX, conta drogariasp) | ✅ R$ 59,90 + frete R$ 6,90 "NORMAL" 1 dia |
| Undo Store (Shopify) | ✅ R$ 649,99, in_stock |
| Mercado Livre | ⚠️ 403 do IP de datacenter (Akamai/Cloudflare) — precisa de IP residencial |

---

## 10. Problemas conhecidos e como tratar

| Sintoma | Causa | Tratamento |
|---|---|---|
| **403 em Netshoes, Magalu, Drogasil, Gigantec, Alligator, Smart Info e na API do ML** | O IP do servidor é de datacenter; Akamai/Cloudflare/Azon bloqueiam | Rodar a instância em conexão residencial ou atrás de proxy residencial. Para a Drogasil o preset já usa a API da conta VTEX (`vtex_account=drogariasp`), que não é bloqueada |
| **Mercado Livre: "PolicyAgent" no `/items/{id}`** | Mesmo bloqueio de datacenter | Validar a partir do IP residencial do usuário |
| **Netshoes/Magalu: API VTEX "temporarily unavailable"** | As contas VTEX dessas marcas estão instáveis no momento | A strategy `vtex` está configurada; reexecutar o teste mais tarde ou usar um proxy |
| **Pichau: "Site em Manutenção"** | O site está fora do ar desde 29/10/2026 | Nenhuma ação no PriceBuddy; o scrape volta a funcionar quando a loja voltar |
| **Gigantec: página de desafio Cloudflare** | Bloqueio de bot | Já configurado com o scraper de navegador (`api`); precisa do container seleniumbase ativo |
| **Alligator/Smart Info: página vazia** | Proteção Azion bloqueia HTTP simples | Já configurado com o scraper de navegador (`api`) |
| **Loja criada sem provider** | Rodou `buddy:create-stores` em vez de `buddy:setup-stores` | Rode `buddy:setup-stores brazil` |

> Em todas as lojas com **navegador** (Alligator, Smart Info, Gigantec, Pichau) o
> container `jez500/seleniumbase-scrapper` precisa estar no ar — na sua stack ele já
> está.

---

## 11. Verificação e estado do código

| Verificação | Resultado |
|---|---|
| Testes dos providers (novos) | 38 testes, 119 asserções — ✅ passando |
| Teste real da KaBuM (938497) | ✅ preço com cupom R$ 967,99 · sem cupom R$ 1.099,99 · cupom válido até 18/12 com 200 usos restantes |
| Testes do comando `buddy:setup-stores` | 6 testes, 29 asserções — ✅ passando |
| Suíte completa do projeto vs. upstream | Idêntica: **167 failed / 387 passed** nos mesmos arquivos, nos dois. As falhas são do ambiente (SQLite no lugar de MySQL + assets de front-end), **não** das mudanças |
| Build da documentação (VuePress) | ✅ 20 páginas geradas, com `stores-brazil.html` na sidebar |
| Lint PHP (php 8.4) | ✅ sem erros em todos os arquivos alterados |

Commits publicados na branch `feat/brazilian-stores` do fork `supergarotinho/pricebuddy`:

| Commit | Conteúdo |
|---|---|
| `90174bb` | Providers, preset `brazil`, comando `buddy:setup-stores`, docs e testes |
| `23ca593` | Ajuste do teste que asserta a lista de tipos de provider |
| `2e6d7a4` | Correção do cupom da KaBuM: detecção automática na página e preço com o desconto aplicado |

> O `pun` (padrão de código / PHPStan nível 5) não pôde rodar no sandbox porque o
> download do binário falhou. Vale rodar `vendor/bin/pun check` no CI antes do merge.

---

## 12. Comandos úteis

```bash
# Criar providers e lojas
docker compose exec app php artisan buddy:setup-stores brazil

# Atualizar as lojas já existentes (sobrescreve ajustes manuais)
docker compose exec app php artisan buddy:setup-stores brazil --update

# Reaplicar um CEP em todas as lojas
docker compose exec app php artisan buddy:setup-stores brazil --update --cep=90010-000

# Forçar a atualização de preço dos produtos
docker compose exec app php artisan buddy:fetch-all
```

---

## 13. Referência técnica dos endpoints usados

| Loja | Endpoint |
|---|---|
| Mercado Livre | `GET api.mercadolibre.com/items/{id}` · `GET api.mercadolibre.com/items/{id}/shipping_options?zip_code={CEP}` · `GET api.mercadolibre.com/products/{id}/items` (OAuth) |
| VTEX | `GET {conta}.vtexcommercestable.com.br/api/catalog_system/pub/products/search?fq=productId:{id}` · `POST {host}/api/checkout/pub/orderForms/simulation` (frete em centavos) |
| KaBuM | `__NEXT_DATA__` da página (`props.pageProps.product`) · `GET themes.kabum.com.br/cupom/{CODIGO}.json` |
| Shopify | `GET {loja}/products/{handle}.js` (preço em centavos) |

O **preço monitorado** é: `total_price` no Mercado Livre (preço + frete do CEP) e
`price` do produto nas lojas VTEX, com o frete no campo `shipping` — assim o
histórico de preço não fica ruidoso por causa do frete.
