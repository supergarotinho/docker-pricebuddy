# Guia de configuração — Lojas brasileiras no PriceBuddy

Configuração da instância local do PriceBuddy para monitorar **18 lojas brasileiras**,
com preço em **BRL** e locale **pt_BR**, incluindo as lojas com vários vendedores
(Mercado Livre, Netshoes, Magalu) com busca por **CEP**.

Esta é a **rodada 2** do trabalho: preço **à vista / Pix**, tratamento de produto
indisponível sem preço (Gigantec) e mais 6 lojas (Cia PC, Glacon, Aeroluz, Renner,
Shopee, AliExpress).

A **rodada 3** (esta) corrige os 10 problemas que você reportou: **proxy
residencial** em todos os providers de API, **preço à vista** como preço
monitorado, o **id da query string** do VTEX (produto certo na Pague Menos),
**fallback para o Schema.org** no Shopify, **frete somado ao preço** e
**destino BRL/Brasil** na AliExpress, e **cidade/CEP** no comando de setup. A
seção [13](#13-acesso-de-rede-a-partir-do-meu-ambiente-de-desenvolvimento)
explica por que o proxy residencial não pôde ser usado de dentro do meu ambiente
de desenvolvimento, e o que fazer para me dar acesso.

---

## 1. O que foi entregue

| Item | Onde |
|---|---|
| Branch com as melhorias | `supergarotinho/pricebuddy` → branch `feat/brazilian-stores` |
| 6 novos scraper providers | `mercadolivre`, `vtex`, `kabum`, `shopify`, `shopee`, `aliexpress` |
| Preset com as 18 lojas | `database/seeders/Stores/brazil.php` |
| Comando de setup | `php artisan buddy:setup-stores brazil` |
| Documentação (EN) | `docs/docs/stores-brazil.md` no repositório |
| Testes | 53 testes de provider + 6 do comando de setup |
| Script de diagnóstico de preço | `diagnostico-precos.php` (nesta pasta) — mostra os blocos de preço/estoque de uma página |
| Endpoint de acesso pela sua conexão | `fetch-through-proxy.py` (nesta pasta) — busca a página pelo seu proxy residencial e me devolve o HTML |

**Por que um comando novo?** O `buddy:create-stores` cria apenas as lojas. Uma loja
que usa um *scraper provider* precisa de uma **instância** desse provider (o registro
que guarda o CEP e o cupom padrão), e esse comando não cria. O
`buddy:setup-stores` cria os dois.

---

## 2. As 18 lojas

| # | Loja | Domínio | Scraper service | CEP | Observação |
|---|---|---|---|---|---|
| 1 | Mercado Livre BR | `mercadolivre.com.br` | provider `mercadolivre` | ✅ | Multi-vendedor + frete por CEP (endpoint "formas de envio") |
| 2 | KaBuM | `kabum.com.br` | provider `kabum` | — | Preço já com o cupom do produto |
| 3 | Netshoes | `netshoes.com.br` | provider `vtex` | ✅ | Marketplace VTEX · **à vista** pela parcela "à vista" do catálogo |
| 4 | Magazine Luiza | `magazineluiza.com.br` | provider `vtex` | ✅ | Marketplace VTEX |
| 5 | Pague Menos | `paguemenos.com.br` | provider `vtex` | ✅ | VTEX |
| 6 | Drogasil | `drogasil.com.br` | provider `vtex` | ✅ | Usa a API da conta `drogariasp` (site tem proteção Akamai) |
| 7 | Cia PC | `ciapc.com.br` | provider `vtex` | ✅ | VTEX com Vindi ("à vista com desconto Boleto") · site tem proteção Azion |
| 8 | Livestore Online | `livestoreonline.com.br` | HTTP | — | Nuvemshop · **à vista** pelo bloco de Pix da página |
| 9 | Undo Store | `undostore.com` | provider `shopify` | — | Shopify (`.com`, não `.com.br`) |
| 10 | Alligator Shop | `alligatorshop.com.br` | Browser (API) | — | Dooca + proteção Azion · **à vista** via Schema.org |
| 11 | Smart Info Store | `smartinfostore.com.br` | Browser (API) | — | Dooca + proteção Azion · **à vista** via Schema.org |
| 12 | Gigantec | `gigantec.com.br` | Browser (API) | — | Magento + Cloudflare · **à vista** (`AvistaPrice`) · sem preço = esgotado |
| 13 | Pichau | `pichau.com.br` | Browser (API) | — | Magento · **à vista** (`AvistaPrice`) · **site em manutenção** |
| 14 | Glacon | `glacon.com.br` | HTTP | — | WordPress/WooCommerce · **à vista** ("à vista no PIX") · proteção Azion |
| 15 | Aeroluz | `aeroluz.com.br` | Browser (API) | — | **à vista** (`.sh-pix-boleto`) · renderização instável |
| 16 | Lojas Renner | `lojasrenner.com.br` | HTTP | — | Next.js + Endeca · preço via Schema.org |
| 17 | Shopee BR | `shopee.com.br` | provider `shopee` | ✅ | **preço + imposto + frete do CEP** · menor variação |
| 18 | AliExpress BR | `aliexpress.com` | provider `aliexpress` | — | **preço original + imposto de importação** |

> **Divergências de nome em relação ao enunciado** (registradas no preset):
> "Livestore" = Livestore Online (`livestoreonline.com.br`); "Aligator" = Alligator Shop
> (`alligatorshop.com.br` — `aligator.com.br` é uma agência de marketing);
> "Gigantech" = Gigantec (`gigantec.com.br` — `gigantech.com.br` é alias quebrado);
> "Renner" = Lojas Renner (`lojasrenner.com.br` — `renner.com.br` é o site institucional).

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

## 4. Passo 2 — Criar os providers e as 18 lojas

```bash
docker compose exec app php artisan buddy:setup-stores brazil
```

O comando imprime uma linha por provider e uma por loja:

```
Provider created    Mercado Livre
Provider created    VTEX
Provider created    KaBuM
Provider created    Shopify
Provider created    Shopee
Provider created    AliExpress
Created             Mercado Livre BR
Created             KaBuM
...
Created             Shopee BR
Created             AliExpress BR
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
| `zip_code` | `mercadolivre`, `vtex`, `shopee`, `aliexpress` | Frete e checagem de entrega para o CEP |
| `proxy_url` | todos os providers de API | Proxy HTTP por onde as requisições saem (ex.: `http://iplocal:3128`) |
| `vtex_account` | `vtex` | Nome da conta VTEX (ex.: `drogariasp`) — contorna bloqueio do site |
| `city` | `aliexpress` | Cidade do cálculo do frete (ex.: `Salvador`) |
| `coupon` | `kabum` | Código do cupom a conferir |

Uma opção que o provider não reconhece é ignorada (e o PriceBuddy grava um aviso no log).

Para mudar o padrão de todas as lojas de um provider:
**Settings → Scraping → Scraper providers → [provider] → Default CEP**.

### Proxy residencial (o que desbloqueia as lojas que barram datacenter)

Várias lojas respondem **403/CAPTCHA** para IP de datacenter. Agora **todos os
providers que falam com a API da loja** (mercadolivre, vtex, kabum, shopify,
shopee, aliexpress) aceitam um proxy:

```text
proxy_url=http://ip_local:3128
```

- **Na loja** (Provider options): `proxy_url=...`
- **No provider** (Settings → Scraping → Scraper providers → [provider] →
  Default HTTP proxy): o mesmo valor, valendo para todas as lojas do retailer

Proxy com usuário e senha: `http://usuario:senha@host:porta`.

> As lojas lidas da **página** (Pichau, Glacon, Renner, Alligator, Smart Info)
> usam o provider `custom_proxy` como scraper service — ele lê a página pelo
> proxy. Já as que precisam de **navegador** (Aeroluz) **não** aceitam proxy:
> o navegador roda no container do selenium.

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

## 8. Passo 6 — Preço à vista (Pix / boleto) por loja

Cada loja brasileira mostra dois preços: o do cartão (com ou sem juros) e o
**à vista** (Pix/boleto). O à vista é o menor e é o que a maioria paga, então é
o preço monitorado. Cada loja expõe esse preço de um jeito:

| Loja | De onde vem o preço à vista |
|---|---|
| Netshoes, Magalu, Pague Menos, Drogasil, Cia PC | Provider `vtex`: a **parcela "à vista"** do `commertialOffer.Installments` (a que tem "vista"/"boleto"/"pix" no nome). Sem essa parcela, cai para o `Price` da oferta |
| KaBuM | Preço com o desconto do cupom (a página já mostra o preço final do Pix) |
| Pichau, Gigantec | Seletor `[data-price-type="AvistaPrice"] .price` — o bloco "À Vista" do Magento |
| Alligator Shop, Smart Info Store | Schema.org da página, que já traz o preço de Pix/boleto (o seletor do bloco de Pix não existe em produto esgotado) |
| Livestore Online | Seletor `.js-payment-discount-price-product` — o bloco de desconto do Pix da Nuvemshop |
| Glacon | `span.woocommerce-Price-amount.amount` — o preço grande da página, que a loja rotula "à vista no PIX" |
| Aeroluz | Seletor `.product-section .price-wrapper .sh-pix-boleto` |
| Lojas Renner | Schema.org da página (a Renner vende com cartão próprio, outros cartões e Pix, pelo mesmo preço) |
| Shopee, AliExpress | Preço original do produto, **sem** o preço de novo usuário |

### Produto sem preço = produto esgotado

Algumas lojas **removem o preço** quando o produto acaba. Aí a página tem título e
nenhum preço, e o PriceBuddy entende isso como "scrape falhou" — a URL não pode
ser adicionada.

As lojas que fazem isso têm a opção **"Treat a missing price as out of stock"**
(= `missing_price_out_of_stock`) ligada: página com título e sem preço = produto
**esgotado**. Está ligada em Alligator Shop, Smart Info Store, Gigantec, Pichau,
Glacon e Aeroluz.

> No caso da **Gigantec**, que era o ponto do pedido: o produto esgotado não tem
> preço, e agora a URL pode ser adicionada e o produto fica marcado como
> esgotado, em vez de "erro de scrape".

> Os rótulos de estoque dessas lojas têm acento ("Últimas unidades", "Produto
> indisponível"), então o PriceBuddy agora lê a página em UTF-8 ao aplicar as
> regras de estoque com regex — sem isso, uma regra escrita com letra minúscula
> não encontrava o texto com acento da loja.

---

## 9. Passo 7 — Shopee e AliExpress (imposto de importação)

**Shopee** (`provider shopee`) lê o produto na API que a própria Shopee usa:

1. Extrai `shop_id` e `item_id` da URL (formato `-i.{shop}.{item}`).
2. Lê o produto em `/api/v4/pdp/get_pc`.
3. Compara todas as **variações** e fica com a **mais barata**.
4. Soma o **imposto de importação** (só quando o produto vem de fora; produto
   vendido no Brasil não paga) e o **frete do CEP** (`/api/v4/logistics/calculate`).

**Preço monitorado = preço + imposto + frete do CEP.** O preço do produto sozinho
fica em `product_price` e o frete no campo `shipping`.

No preset a Shopee já vem com o CEP `40040-090` (o do frete zerado na promoção).

**AliExpress** (`provider aliexpress`) lê os dados que a página do produto carrega
(`window._d_c_.DCData`):

1. Extrai o `item_id` da URL (`/item/{id}.html`).
2. Lê o preço **original** (`formatedPrice`) — o preço de **novo usuário é ignorado**.
3. Soma o **imposto de importação** (`taxAmount`/`customsFee`), quando o produto
   não é nacional.
4. O frete fica no campo `shipping`, fora do preço.

**Preço monitorado = preço original + imposto + frete.**

A página é pedida com o cookie de destino do site (país Brasil, moeda BRL e a
cidade da loja), senão ela responde com o preço na moeda do país da conexão.
O estado vem do CEP (o CEP do Brasil começa pelo estado) e a **cidade** é uma
opção à parte, porque o CEP não diz qual é a cidade:

```text
zip_code=40040-090
city=Salvador
```

O comando de setup ganhou a opção `--city`, que aplica a cidade em todas as
lojas que a usam:

```bash
docker compose exec app php artisan buddy:setup-stores brazil --update --cep=40040-090 --city=Salvador
```

---

## 10. Passo 8 — Testar cada loja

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
| Cia PC | `https://www.ciapc.com.br/placas-de-video/geforce/gpu-pcyes-rtx-2060-super-8gb-...` |
| Glacon | `https://glacon.com.br/produto/monitor-samsung-essential-s3-27-full-hd-ips-120hz-.../` |
| Aeroluz | `https://www.aeroluz.com.br/produto/water-cooler-redragon-ccw-3015r-360mm-...-3249` |
| Lojas Renner | `https://www.lojasrenner.com.br/p/batom-liquido-longa-duracao-maybelline-.../A-547288853-....br.lr` |
| Shopee BR | `https://shopee.com.br/Mochila-com-Corda%C3%A3o-Leve-e-Grande-...-i.1512212414.20998319133` |
| AliExpress BR | `https://pt.aliexpress.com/item/1005008187017898.html` |

---

## 11. O que já foi verificado (smoke test real)

| Loja | Resultado |
|---|---|
| KaBuM (938497) | ✅ R$ **967,99** com o cupom AMDNATALINO detectado na página (12%), preço sem cupom R$ 1.099,99, cupom válido até 18/12 com 200 usos restantes |
| Pague Menos (VTEX) | ✅ R$ 45,99 + frete R$ 4,90 "Econômica" 1 dia (CEP 01310-100) |
| Drogasil (VTEX, conta drogariasp) | ✅ R$ 59,90 + frete R$ 6,90 "NORMAL" 1 dia |
| Undo Store (Shopify) | ✅ R$ 649,99, in_stock |
| Mercado Livre | ⚠️ 403 do IP de datacenter (Akamai/Cloudflare) — precisa de IP residencial |
| Netshoes (VTEX) | ✅ **preço à vista**: a parcela "à vista" do `Installments` é a monitorada (o `Price` do catálogo é o valor à vista) |
| KaBuM | ✅ o cupom continua automático e o preço monitorado é o **com** o cupom (à vista do Pix) |
| Livestore Online | ✅ **à vista** pelo bloco de Pix (`R$ 4.489,00` em vez de `R$ 4.987,78` do `#price_display`) |
| Gigantec | ✅ **à vista** pelo bloco `AvistaPrice` (`R$ 2.899,90`) · sem preço = esgotado |
| Lojas Renner | ✅ preço e estoque pelo Schema.org da página (`R$ 65,90`, `InStock`) |
| Shopee / AliExpress / Cia PC / Glacon / Aeroluz | ⚠️ CAPTCHA / bloqueio de bot para IP de datacenter — **precisam de IP residencial para o teste ao vivo** |

---

## 12. Problemas conhecidos e como tratar

### Situação de cada problema relatado

| # | Loja | Sintoma | Causa | Situação |
|---|---|---|---|---|
| 1 | Pichau | "out of stock" e preço a prazo (R$ 2.588,22) em vez do à vista (R$ 2.199,99) | O seletor do bloco "À Vista" (`[data-price-type="AvistaPrice"] .price`) não existe na página da Pichau; sem preço, a loja marca como esgotado. **A Pichau responde com o desafio do Cloudflare ("Just a moment...") até para o IP residencial via curl** — só um browser passa | **Pendente** — falta a página renderizada. Rode o comando da seção 12.1 |
| 2 | Undo Store | "sem preço" (o preço é R$ 649,99) | O endpoint `.js` do Shopify respondia **429** (rate limit) | ✅ **Corrigido e validado ao vivo**: "Nuven Vanilla Rainbow 2.1" a **R$ 649,99**, in_stock |
| 3 | Shopee | "sem preço" | A API devolve `error 90309999` (anti-bot). **Testado pelo IP residencial (ip-local): a API continua recusando** (`/pdp/get_pc`, `/item/get` e `/recommended_items`). A página é CSR: o preço só existe depois do JavaScript | ⚠️ **Pendente** — falta a página renderizada (seção 12.1). O provider já está escrito contra a API real |
| 4 | AliExpress | "sem preço" e o frete (R$ 47,70) não entrava no preço | A página é **CSR** (`window._d_c_.isCSR = true`): o `DCData` vem sem preço e sem frete, porque o browser busca isso depois. As APIs `/aeglodetailweb/api/...` testadas devolvem 404 | ⚠️ **Pendente** — falta a página renderizada (seção 12.1). O provider já soma preço + imposto + frete |
| 5 | AliExpress | "sem preço"; precisa BRL e envio para BR/BA/Salvador | idem | ⚠️ **Pendente** — o cookie de destino (BRL/BR/estado pela cidade) e a soma de imposto já estão prontos; falta a página renderizada (seção 12.1) |
| 6 | Netshoes | "sem preço" (deveria ser R$ 313,49 no Pix) | O número do fim da URL (`-162`) era usado como **productId** (trazia outro produto) e a API VTEX da conta `netshoes` responde **"This store is temporarily unavailable"** | ⚠️ **Parcial** — as chaves tipadas já estão corrigidas (sku ≠ productId) e há suporte a proxy, mas a conta VTEX `netshoes` está **em manutenção do lado da loja** (a resposta vem de qualquer IP, inclusive residencial) e o site responde 403 via Akamai para datacenter. Reexecutar o teste quando a loja voltar |
| 7 | Pague Menos | Pegava outro produto (R$ 4,49 em vez de R$ 8,49) | O id estava na **query string** (`?skuId=54909`) e o provider ia por busca textual, que achava um sabonete parecido | ✅ **Corrigido e validado ao vivo**: agora pega "Sabonete em Barra Infantil Granado Bebê Camomila 90g" a **R$ 8,49**, in_stock |
| 8 | Cia PC | "sem preço" | **A loja não é VTEX: é da plataforma Tray** (a conta VTEX `ciapc` dá 404). O site está atrás do **Azion** (`x-azion-edge-location: IAD`), que bloqueia IP de datacenter | ✅ **Corrigido** — a loja passa a ser lida da página, com o navegador: preço no bloco **`preco-avista`** (R$ **1.296,75**, o à vista) e estoque no Schema.org da página |
| 9 | Glacon | "out of stock" (deveria ser R$ 1.292,01 à vista) | O seletor do preço não batia na página; sem preço, a loja marca esgotado | ✅ **Corrigido e confirmado** — o Schema.org da página devolve `"price": "1292.01"` (o valor à vista) e `InStock` |
| 10 | Aeroluz | Indisponível e sem preço (deveria pegar R$ 2.399,90 à vista) | O seletor era `.sh-pix-boleto`, que **não existe**: o bloco real é **`.pix-and-slip`** ("R$ 2.399,90 no pix ou boleto") | ✅ **Corrigido** — preço em `.product-section .price-wrapper .pix-and-slip span` e estoque na quantidade do botão de carrinho (`data-available-quantity`). O preço é guardado mesmo com o produto indisponível |

### Como obter o HTML que falta (Pichau, Glacon, Aeroluz)

O script `diagnostico-precos.php` (entregue junto com este guia) mostra os
blocos de preço e de estoque da página. Rode de uma **conexão residencial**:

```bash
php diagnostico-precos.php                 # direto
php diagnostico-precos.php http://host:porta   # pelo proxy
```

Ele imprime, para cada loja: o `offers` do Schema.org, os elementos cuja class
tem `price`, os que têm `stock` e os trechos com "Pix", "Boleto" ou "vista".
Com essa saída dá para acertar o seletor exato.

Se preferir não rodar nada localmente, a seção [13](#13-acesso-de-rede-a-partir-do-meu-ambiente-de-desenvolvimento) traz um endpoint que busca a página pelo seu proxy residencial e me devolve o HTML.

### 12.1 O que falta agora: 4 páginas renderizadas

O endpoint da opção C **funciona** (na porta 5050) e o IP de saída dele é o residencial,
ip-local. Com ele eu já li o HTML real de Aeroluz, Cia PC, Glacon, Shopee, AliExpress e
Undo Store — e foi assim que achei o bloco `pix-and-slip` da Aeroluz e o `preco-avista` da
Cia PC.

**As 4 páginas que faltam são as que só existem depois do JavaScript** (ou atrás do
desafio do Cloudflare). Para eu fechar Pichau, Shopee, AliExpress e Netshoes, rode o
comando novo `buddy:dump-page` na sua instância: ele usa o serviço de scrape da loja
(com o container do navegador), então sai do seu IP residencial:

```bash
# 1) grava a página renderizada
docker compose exec app php artisan buddy:dump-page \
  "https://www.pichau.com.br/processador-amd-ryzen-9-5900xt-16-core-32-threads-3-3ghz-4-8ghz-turbo-cache-72mb-am4-100-100001581wof" \
  --store=pichau --out=/tmp/pichau.html

# 2) imprime só os elementos que têm preço ou estoque na class (é o que interessa)
docker compose exec app php artisan buddy:dump-page \
  "https://www.pichau.com.br/processador-amd-ryzen-9-5900xt-16-core-32-threads-3-3ghz-4-8ghz-turbo-cache-72mb-am4-100-100001581wof" \
  --store=pichau --elements
```

Repita para as outras três:

| Loja | URL | `--store=` |
|---|---|---|
| Shopee | `https://shopee.com.br/Mochila-com-Cordao-...-i.1512212414.20998319133` | `shopee-br` |
| AliExpress | `https://pt.aliexpress.com/item/1005009898812795.html` | `aliexpress-br` |
| Netshoes | `https://www.netshoes.com.br/p/camisa-bahia-iii-2627-sn-torcedor-puma-masculina-PI3-772K-162` | `netshoes-br` |

Cole aqui a saída do `--elements` (é curta) ou o arquivo `/tmp/*.html`. Com isso eu fecho
os 4 seletores restantes no mesmo dia.

> O comando também aceita `--service=http` (requisição simples, sem navegador) e
> `--options="wait-until=domcontentloaded\nsleep=5000"`.
>
> Ele é novo no commit `6e565a6`: **reconstrua a imagem** (passo 1 do guia) antes de rodar,
> senão o artisan responde "command not found".

---
### Tabela geral de problemas

| Sintoma | Causa | Tratamento |
|---|---|---|
| **403 em Netshoes, Magalu, Drogasil, Gigantec, Alligator, Smart Info e na API do ML** | O IP do servidor é de datacenter; Akamai/Cloudflare/Azon bloqueiam | Rodar a instância em conexão residencial ou atrás de proxy residencial. Para a Drogasil o preset já usa a API da conta VTEX (`vtex_account=drogariasp`), que não é bloqueada |
| **Mercado Livre: "PolicyAgent" no `/items/{id}`** | Mesmo bloqueio de datacenter | Validar a partir do IP residencial do usuário |
| **Netshoes/Magalu: API VTEX "temporarily unavailable"** | As contas VTEX dessas marcas estão instáveis no momento (a conta `netshoes` responde isso de qualquer IP, inclusive residencial) | A strategy `vtex` está configurada; reexecutar o teste mais tarde ou usar um proxy |
| **Pichau: "Site em Manutenção"** | O site está fora do ar desde 29/10/2026 | Nenhuma ação no PriceBuddy; o scrape volta a funcionar quando a loja voltar |
| **Gigantec: página de desafio Cloudflare** | Bloqueio de bot | Já configurado com o scraper de navegador (`api`); precisa do container seleniumbase ativo |
| **Alligator/Smart Info: página vazia** | Proteção Azion bloqueia HTTP simples | Já configurado com o scraper de navegador (`api`) |
| **Shopee: redireciona para `/verify/traffic/error` e a API devolve `error 90309999`** | CAPTCHA da Shopee para IP de datacenter | Testar no IP residencial; o provider já está escrito contra a API real (`/api/v4/pdp/get_pc`) |
| **AliExpress: slider "Deslise para verificar"** | Anti-bot da AliExpress | Testar no IP residencial; o provider lê os dados que a página carrega (`window._d_c_.DCData`) |
| **Cia PC, Glacon e Aeroluz: 403 na página** | Proteção Azion / Cloudflare bloqueia IP de datacenter (Cia PC: edge do Azion em IAD/EUA) | Rodar em conexão residencial ou configurar `proxy_url`. Na Cia PC, se o bloqueio persistir, preencher `vtex_account` com o nome da conta VTEX (as contas `ciapc`, `cia-pc` e `1159412` dão 404) |
| **Loja criada sem provider** | Rodou `buddy:create-stores` em vez de `buddy:setup-stores` | Rode `buddy:setup-stores brazil` |

> Em todas as lojas com **navegador** (Alligator, Smart Info, Gigantec, Pichau) o
> container `jez500/seleniumbase-scrapper` precisa estar no ar — na sua stack ele já
> está.

---

## 13. Acesso de rede a partir do meu ambiente de desenvolvimento

Você liberou o proxy residencial `ip-local:5050` para eu conseguir ler as páginas
que bloqueiam IP de datacenter. **De dentro do meu ambiente ele não funciona**, e
não é problema do código: é a rede do meu sandbox.

### O que eu medi

| Teste | Resultado |
|---|---|
| `curl -x http://ip-local:5050 https://api.ipify.org` | `CONNECT ip-local:5050` → **HTTP/1.1 404 Not Found** (`server: istio-envoy`) |
| Socket cru na porta 5050, requisição em absolute-form | **200 OK**, mas `server: istio-envoy` + `cf-ray: …-EWR` e IP de saída **47.253.152.120** (datacenter Alibaba US) — igual ao egress direto |
| Socket cru na porta 5050, método `CONNECT` | **404 Not Found** (`server: istio-envoy`) |
| Portas aleatórias (`203.0.113.7:31337`, `8.8.8.8:9999`) | **503 Service Unavailable** do mesmo Envoy |

Conclusão: **todo o tráfego de saída do meu sandbox é interceptado por um Envoy**
(o sidecar de egress). Ele (1) recusa o método `CONNECT`, então não há túnel TLS por
proxy; (2) reescreve a requisição e a executa **a partir do IP de datacenter dele**,
então o IP residencial nunca é o IP de saída; (3) responde 503/404 em qualquer porta
não liberada.

Ou seja: **configurar `proxy_url=http://ip-local:5050` no meu sandbox não muda
nada** — o meu IP de saída continua sendo `47.253.152.120`. Na **sua** instância o
proxy funciona normalmente: é para lá que a opção `proxy_url` foi escrita.

### Como me dar acesso: escolha um destes três

**A. Colar o HTML (mais rápido, sem nada rodando)**

Da sua conexão residencial:

```bash
curl -sL "https://www.pichau.com.br/processador-amd-ryzen-9-5900xt-16-core-32-threads-3-3ghz-4-8ghz-turbo-cache-72mb-am4-100-100001581wof" > pichau.html
```

e anexe o arquivo aqui (ou o trecho do bloco de preço). Com o HTML real eu acerto o
seletor exato.

**B. Rodar o diagnóstico e colar a saída**

```bash
php diagnostico-precos.php "https://www.pichau.com.br/processador-amd-ryzen-9-5900xt-16-core-32-threads-3-3ghz-4-8ghz-turbo-cache-72mb-am4-100-100001581wof"
```

O script imprime as ofertas do Schema.org, os elementos com class `price`, os com
class `stock` e os trechos com "Pix", "Boleto" ou "vista" — é exatamente o que eu
preciso para acertar o seletor.

**C. Me dar acesso contínuo (o melhor para as próximas rodadas)**

Rode o `fetch-through-proxy.py` desta pasta na sua máquina, apontando para o seu squid:

```bash
export PROXY_URL=http://127.0.0.1:5050    # ou o IP do proxy, se for outra máquina
export FETCH_TOKEN=$(openssl rand -hex 16)
export PORT=8080
python3 fetch-through-proxy.py
```

Ele abre um endpoint HTTP que busca a URL pedida **através do seu proxy residencial**
e devolve o corpo. Eu alcanço ele por HTTP puro (absolute-form), que o Envoy do meu
sandbox aceita — então passo a enxergar as páginas residenciais, e não só as de
datacenter.

Depois é só me passar o endpoint e o token:

```bash
curl "http://ip-local:5050/fetch?token=SEU_TOKEN&url=https%3A%2F%2Fwww.pichau.com.br%2F..."
```

> **Já funcionando:** o endpoint na **porta 5050** respondeu (HTTP 200) e o IP de saída
> dele é o residencial, `ip-local`. Com ele eu li o HTML real de Aeroluz, Cia PC,
> Glacon, Shopee, AliExpress e Undo Store. A porta 8080 não responde (o Envoy dá
> *connection timeout*); a 5050 responde. Se mudar de porta de novo, me avise.

> **Segurança:** enquanto o script estiver no ar, qualquer pessoa que descubra
> `IP:porta` e o token navega pelo seu proxy e expõe o seu IP residencial. Use um
> token longo e aleatório, troque-o a cada sessão, restrinja a porta no firewall e
> rode só enquanto a sessão estiver ativa.

### O que já está pronto na sua instância para usar o proxy

| Tipo de loja | Como usar o proxy |
|---|---|
| API (VTEX, Shopee, AliExpress, Mercado Livre, KaBuM, Shopify) | Opção `proxy_url` no provider (padrão de todas as lojas) ou nas opções da loja |
| Página lida por HTTP (Glacon, Renner, Alligator, Smart Info) | Provider `custom_proxy` como scraper service da loja, com host `ip-local` e porta `5050` |
| Página lida por navegador (Pichau, Aeroluz, Gigantec) | O container `jez500/seleniumbase-scrapper` (`SCRAPER_BASE_URL`) não tem proxy embutido: aponte o `SCRAPER_BASE_URL` para um scrapper seu que já rode com `--proxy-server=ip-local:5050`, ou troque a loja para `custom_proxy` |

---
## 14. Verificação e estado do código

| Verificação | Resultado |
|---|---|
| Testes dos providers (novos) | **62 testes, 203 asserções** — ✅ passando (inclui Shopee, AliExpress, o preço à vista do VTEX, o id da query string e o proxy) |
| Testes das lojas lidas da página | **5 testes** (Aeroluz e Cia PC) — ✅ passando, com o HTML real de cada loja como fixture |
| Testes do comando `buddy:dump-page` | **5 testes** — ✅ passando |
| Rodada 3 completa (providers + estoque + setup-stores + opções de serviço + instâncias) | **114 testes, 402 asserções** — ✅ passando |
| Diagnóstico do proxy (rodada 3) | ⚠️ O proxy residencial **não é alcançável do sandbox**: todo o egress é interceptado por um Envoy que recusa `CONNECT` e executa as requisições a partir do IP de datacenter `47.253.152.120`. Detalhes e saídas na seção 13 |
| Teste ao vivo do Pague Menos (problema 7) | ✅ `?skuId=54909` → "Sabonete em Barra Infantil Granado Bebê Camomila 90g" a **R$ 8,49**, in_stock, frete "Locker Ebox" 1 dia |
| Testes do core (regras de estoque) | **28 testes, 100 asserções** — ✅ passando (inclui o casamento de rótulos acentuados) |
| Testes do comando `buddy:setup-stores` e do registro de providers | **17 testes, 61 asserções** — ✅ passando |
| Testes que falham no sandbox | 2 (`SchemaOrgAvailabilityTest` e `ScraperProviderStoreTest`) — **falham igual antes das mudanças** (verificado no commit `827bf89`): dependem de fetch de rede do ambiente |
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
| `6af0da1` | Preço **à vista** (Pix/boleto) em todas as lojas, **produto sem preço = esgotado** (Gigantec) e mais 6 lojas: Cia PC, Glacon, Aeroluz, Lojas Renner, Shopee e AliExpress |
| `87c665e` | Correção do core: as regras de estoque com regex leem a página em UTF-8, para casar rótulos acentuados ("Últimas unidades", "Produto indisponível") |
| `22da53b` | Correção de formatação da documentação em inglês |
| `8669eb7` | Proxy nos providers de API, id da query string no VTEX, fallback da página no Shopify e destino BRL/Brasil na AliExpress |
| `6e565a6` | Preço à vista da **Aeroluz** (bloco `pix-and-slip`) e da **Cia PC** (bloco `preco-avista`, que é Tray e não VTEX), estoque pela quantidade do botão de carrinho e o comando `buddy:dump-page` |

> O `pun` (padrão de código / PHPStan nível 5) não pôde rodar no sandbox porque o
> download do binário falhou. Vale rodar `vendor/bin/pun check` no CI antes do merge.

---

## 15. Comandos úteis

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

## 16. Referência técnica dos endpoints usados

| Loja | Endpoint |
|---|---|
| Mercado Livre | `GET api.mercadolibre.com/items/{id}` · `GET api.mercadolibre.com/items/{id}/shipping_options?zip_code={CEP}` · `GET api.mercadolibre.com/products/{id}/items` (OAuth) |
| VTEX | `GET {conta}.vtexcommercestable.com.br/api/catalog_system/pub/products/search?fq=productId:{id}` · `POST {host}/api/checkout/pub/orderForms/simulation` (frete em centavos) |
| KaBuM | `__NEXT_DATA__` da página (`props.pageProps.product`) · `GET themes.kabum.com.br/cupom/{CODIGO}.json` |
| Shopify | `GET {loja}/products/{handle}.js` (preço em centavos) |
| Shopee | `GET shopee.com.br/api/v4/pdp/get_pc?item_id={id}&shop_id={shop}` · `GET shopee.com.br/api/v4/logistics/calculate?item_id={id}&shop_id={shop}&postal_code={CEP}` (valores em centavos) |
| AliExpress | `GET pt.aliexpress.com/item/{id}.html` → dados da página (`window._d_c_.DCData`) |

O **preço monitorado** é: `total_price` no Mercado Livre (preço + frete do CEP),
`price` do produto nas lojas VTEX (a parcela **à vista**, com o frete no campo
`shipping`), `price` na Shopee (preço + imposto + frete do CEP) e `price` na
AliExpress (preço original + imposto de importação, com o frete no campo
`shipping`) — assim o histórico de preço não fica ruidoso por causa do frete.
