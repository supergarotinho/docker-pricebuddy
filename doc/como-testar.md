# Como testar

Reinstalei o PHP no sandbox e **validei os comandos** antes de te passar.

## Resposta curta

O projeto tem três caminhos; para a sua stack (Docker), o mais direto é um container de testes ao lado do MySQL.

---

## A. Dentro da sua stack Docker (recomendado para você)

A imagem `jez500/pricebuddy:latest` roda `composer install --no-dev` (vejo no `docker/php.dockerfile`), então **o Pest não existe dentro do container `app`**. Use a imagem de testes, `jez500/pricebuddy-tests-8.4:latest`, que já traz PHP 8.4.28 + Composer + Node.

No `docker-compose.yml` do `supergarotinho/local-proxy`, acrescente:

```yaml
    tests:
        image: jez500/pricebuddy-tests-8.4:latest
        working_dir: /app
        volumes:
            - ./pricebuddy:/app
        environment:
            DB_HOST: database
            DB_DATABASE: tests_db
            DB_USERNAME: root
            DB_PASSWORD: root
        depends_on:
            database:
                condition: service_healthy
        command: >
            bash -lc "composer install && php artisan key:generate && vendor/bin/pest"
```

Antes, crie o banco de teste (é separado do `pricebuddy` da aplicação — os testes usam `RefreshDatabase`, que **derruba as tabelas**):

```bash
docker compose exec database mysql -uroot -proot -e "CREATE DATABASE IF NOT EXISTS tests_db"
```

Os assets do front-end são necessários para parte da suíte (os testes de view/Filament leem o `public/build`). Você pode copiá-los da imagem já em produção:

```bash
docker compose cp app:/app/public/build ./pricebuddy/public/build
```

> `DB_HOST`, `DB_DATABASE`, `DB_USERNAME` e `DB_PASSWORD` passados como variáveis **reais** do ambiente vencem o `phpunit.xml` — o próprio `phpunit.xml` do projeto comenta isso ("Real env vars win over the blank DB_PASSWORD in phpunit.xml"), e o `force="true"` só é usado no OIDC. Por isso não precisa editar o `phpunit.xml`.

---

## B. Fluxo oficial do projeto (Lando)

O README e `docs/docs/development.md` apontam o Lando como o ambiente de desenvolvimento:

```bash
lando start
lando artisan key:generate
lando artisan test --parallel     # suíte completa, em paralelo
lando pun check                    # lint + análise estática (obrigatório antes do commit)
lando pun check --fix              # corrige formatação/lint
```

O `.lando.yml` já traz um serviço `tests_db` (MySQL) e o tooling `lando test`, que roda `php artisan config:clear` + `./vendor/bin/pest -c /app/phpunit.xml`. Só use `.env.example-dev` como `.env` (o `.env.example` comum não tem DB e o Laravel cairia em `127.0.0.1`).

---

## C. PHP local, sem container

```bash
composer install
cp .env.example-dev .env     # ou .env.ci
php artisan key:generate
php artisan test --parallel
```

Precisa de MySQL/MariaDB local com o banco `tests_db` criado. Se apontar o `DB_HOST`/`DB_DATABASE` para o `phpunit.xml`, ele usa `tests_db`/`root`/senha vazia — no CI o banco é `mysql` e o `sed -i -e 's/tests_db/mysql/g' phpunit.xml` faz essa troca.

**Atalho só para os testes unitários** (não tocam no banco, rodam em qualquer máquina):

```bash
DB_CONNECTION=sqlite DB_DATABASE=':memory:' vendor/bin/pest tests/Unit/
```

---

## D. Os testes das lojas brasileiras (o que você quer validar)

Validei estes comandos no sandbox:

```bash
# os 6 providers (53 testes)
vendor/bin/pest tests/Unit/Services/Scrapers/Providers/

# regras de estoque com acento (28 testes)
vendor/bin/pest tests/Unit/Enums/StockStatusTest.php

# criação das lojas e dos providers (6 testes)
vendor/bin/pest tests/Feature/Console/SetupStoresTest.php
```

Resultado aqui: **87 passed (300 assertions)**.

Para filtrar um teste, use o nome do método com **underscore** (o Pest casa com regex contra o nome do método):

```bash
vendor/bin/pest --filter="cheapest_variation"     # ✅ achou 1 teste
vendor/bin/pest --filter="cheapest variation"      # ❌ "No tests found"
vendor/bin/pest --filter="ShopeeProviderTest"      # ✅ achou 7
```

Pelo Laravel, com os mesmos filtros: `php artisan test --filter="ShopeeProviderTest"`, e `--parallel` também funciona (rodei com 2 processos).

---

## Pegadinhas

1. **`pun check` é parte do CI** (`.github/workflows/ci.yml`, passo "Check coding standards and static analysis"). Ele substitui Pint e PHPStan — não rode esses. No meu sandbox ele falha por problema de download/checksum do binário, então **essa verificação está pendente**: rode `pun check` na sua máquina antes do PR.
2. **Os testes de feature precisam de MySQL de verdade.** Em SQLite a suíte roda, mas com ~167 falhas de SQL específico de MySQL (idênticas às do upstream — não são do nosso trabalho). Para a suíte completa, use MySQL/MariaDB.
3. **Não aponte os testes para o banco da aplicação** (`pricebuddy`): o `RefreshDatabase` trunca as tabelas.
4. **2 testes falham mesmo com tudo configurado**, por dependerem de rede do ambiente: `SchemaOrgAvailabilityTest > schema org out of stock resolves without match config` e `ScraperProviderStoreTest > non admin meta extraction keeps the saved options of a billed store`. Confirmei que falham igual no commit `827bf89`, antes das nossas mudanças.
5. Os testes que tocam loja de verdade (Shopee, AliExpress, Cia PC, Glacon, Aeroluz) **não** rodam offline: o provider usa `Http::fake`, mas o teste de loja usa o scraper real —esses exigem seu IP residencial.

Comandos do CI, para referência completa:

```bash
cp .env.ci .env && php artisan key:generate
npm install && npm run build
vendor/bin/pun check
sed -i -e 's/tests_db/mysql/g' phpunit.xml
php -d memory_limit=512M artisan test -p
```
