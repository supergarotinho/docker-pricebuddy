# docker-pricebuddy

Helper para montar a imagem do [pricebuddy](https://github.com/jez500/pricebuddy) a
partir de um branch do fork [supergarotinho/pricebuddy](https://github.com/supergarotinho/pricebuddy)
e publicar no Docker Hub como `supergarotinho/pricebuddy:latest`.

O motivo e simples: as vezes o branch que eu quero testar ainda nao foi aceito no
repo oficial, entao preciso de uma imagem minha com aquele codigo.

## Tasks

```bash
mise run build <branch>    # copia o branch e monta a imagem localmente
mise run deploy <branch>   # monta a imagem e publica no Docker Hub
mise run lint              # roda o shellcheck nos scripts do repo
```

Exemplo:

```bash
mise run build feat/brazilian-stores
mise run deploy feat/brazilian-stores
```

O script tambem pode ser chamado direto (da raiz do repo):

```bash
bash ./pricebuddy-image.sh build feat/brazilian-stores
bash ./pricebuddy-image.sh deploy feat/brazilian-stores
```

## Como funciona

O `pricebuddy-image.sh` faz o seguinte:

1. Confere se o branch existe no fork e copia ele para uma pasta temporaria
   (`git clone --depth 1 --branch <branch>`).
2. Escreve o arquivo `VERSION` com o nome do branch, como o build oficial do
   pricebuddy faz.
3. Monta a imagem com o `docker/php.dockerfile` do pricebuddy, passando
   `APP_VERSION=<branch>` como build arg.
4. No `deploy`, faz o login no Docker Hub e o `docker push` da imagem.

## Secrets e variaveis de ambiente

| Variavel | Origem | Uso |
| --- | --- | --- |
| `DOCKER_USERNAME` | `mise.toml`, secao `[env]` | usuario do login no Docker Hub |
| `DOCKER_PASSWORD` | `fnox.toml` (age) | senha do login no Docker Hub |

O `DOCKER_PASSWORD` e criptografado com age e so existe no ambiente de quem roda
o comando dentro de `fnox exec`. Por isso o login e o push rodam dentro de
`fnox exec -- pricebuddy-image.sh --publish-image`.

Para o fnox conseguir descriptografar o secret, e preciso ter a identidade age
configurada na maquina:

```bash
fnox provider test age
```

## Pre-requisitos

- `docker`
- `git`
- `mise` (as tools `fnox`, `shellcheck` e `bats` sao instaladas pelo `mise.toml`)
- `fnox` com a identidade age configurada

## Enabling squid locally

```bash
cd squid
./create-user.sh bella
```

# Use squid

```bash
export {http,https}_proxy="http://<IP>:3128"
export {HTTP,HTTPS}_PROXY="http://<IP>:3128"

# unset
unset {http,https}_proxy
unset {HTTP,HTTPS}_PROXY
```

## Tarefas

* Lojas testadas
  * [Ok] Kabum
  * [Ok] Drogasil
  * [Ok] Livestore
  * [Ok] Gigantec - falta testar um produto
  * Testar renner amanhã
  * Corrigir as lojas com problema junto com proxy residencial
  * Fazer rebase das alterações e deixar os testes passando se executado sem acesso a um proxy residencial
  * Tentar jogar um pull request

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
