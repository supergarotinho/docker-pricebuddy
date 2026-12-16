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
