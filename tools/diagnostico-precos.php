<?php

/**
 * Diagnóstico de preço das lojas brasileiras.
 *
 * Mostra os blocos de preço e de estoque da página de um produto, para acertar
 * o seletor da loja no preset. Rode de uma conexão que a loja não bloqueie
 * (residencial) e cole a saída de volta.
 *
 * Uso:
 *   php diagnostico-precos.php
 *   php diagnostico-precos.php http://177.30.57.244:5050
 *
 * O argumento opcional é um proxy HTTP: a página é buscada por ele.
 */

$proxy = $argv[1] ?? null;

$pages = [
    'Pichau' => 'https://www.pichau.com.br/processador-amd-ryzen-9-5900xt-16-core-32-threads-3-3ghz-4-8ghz-turbo-cache-72mb-am4-100-100001581wof',
    'Glacon' => 'https://glacon.com.br/produto/processador-ryzen-7-5700x-8-core-16-threads-3-4ghz-4-6ghz-turbo-cache-36mb-am4-100-100000926wof-amd/',
    'Aeroluz' => 'https://www.aeroluz.com.br/produto/processador-amd-ryzen-9-5900xt-4-8ghz-max-turbo-am4-100-100001581wof-3614',
    'Netshoes' => 'https://www.netshoes.com.br/p/camisa-bahia-iii-2627-sn-torcedor-puma-masculina-PI3-772K-162',
    'CiaPC' => 'https://www.ciapc.com.br/hardware/processadores/socket-am4/processador-amd-ryzen-7-5700x-cache-36mb-3-8ghz-4-6ghz-max-turbo-am4-sem-cooler-sem-video-100-100000926wof',
];

/**
 * A página do produto, com o proxy quando ele é dado.
 */
function fetchPage(string $url, ?string $proxy): array
{
    $options = [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_TIMEOUT => 40,
        CURLOPT_HTTPHEADER => [
            'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
            'Accept-Language: pt-BR,pt;q=0.9',
            'Accept: text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8',
        ],
    ];

    if ($proxy !== null) {
        $options[CURLOPT_PROXY] = $proxy;
    }

    $body = curl_init($url);
    curl_setopt_array($body, $options);
    $html = curl_exec($body);
    $status = curl_getinfo($body, CURLINFO_RESPONSE_CODE);
    $error = curl_error($body);
    curl_close($body);

    return ['status' => $status, 'error' => $error, 'html' => is_string($html) ? $html : ''];
}

/**
 * The price and stock blocks of the page.
 */
function blocks(string $html, string $xpath): array
{
    if ($html === '') {
        return [];
    }

    $document = new DOMDocument;

    libxml_use_internal_errors(true);
    $document->loadHTML('<?xml encoding="UTF-8">'.$html);
    libxml_clear_errors();

    $dom = new DOMXPath($document);
    $found = [];

    foreach ($dom->query($xpath) as $node) {
        $found[] = trim(preg_replace('/\s+/', ' ', $node->ownerDocument->saveHTML($node)));
    }

    return $found;
}

/**
 * The offers of the Schema.org data of the page.
 */
function offers(string $html): array
{
    if (! preg_match_all('~<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>~is', $html, $matches)) {
        return [];
    }

    $offers = [];

    foreach ($matches[1] as $block) {
        $data = json_decode(trim($block), true);

        if (! is_array($data)) {
            continue;
        }

        $nodes = isset($data['@graph']) && is_array($data['@graph']) ? $data['@graph'] : [$data];

        foreach ($nodes as $node) {
            if (! is_array($node)) {
                continue;
            }

            $types = array_map(fn ($type) => strtolower((string) $type), (array) ($node['@type'] ?? []));

            if (in_array('product', $types, true)) {
                $offers[] = $node['offers'] ?? null;
            }
        }
    }

    return $offers;
}

echo 'Proxy: ', $proxy ?? '(direto)', "\n\n";

foreach ($pages as $name => $url) {
    echo str_repeat('=', 70), "\n";
    echo $name, "\n", $url, "\n";
    echo str_repeat('-', 70), "\n";

    $page = fetchPage($url, $proxy);

    echo 'HTTP ', $page['status'], $page['error'] !== '' ? ' | erro: '.$page['error'] : '', "\n";
    echo 'bytes: ', strlen($page['html']), "\n";

    if ($page['status'] >= 400 || $page['html'] === '') {
        echo "A loja não respondeu. Sem o HTML não dá para ver o bloco de preço.\n\n";
        continue;
    }

    $schemaOffers = offers($page['html']);

    if ($schemaOffers !== []) {
        echo "\n-- Schema.org offers --\n";
        echo substr((string) json_encode($schemaOffers, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT), 0, 1200), "\n";
    }

    echo "\n-- blocos com 'price' na class --\n";

    foreach (array_slice(blocks($page['html'], "//*[contains(translate(@class, 'PRICE', 'price'), 'price')]"), 0, 12) as $block) {
        echo '  ', substr($block, 0, 400), "\n";
    }

    echo "\n-- blocos com 'stock' na class --\n";

    foreach (array_slice(blocks($page['html'], "//*[contains(translate(@class, 'STOCK', 'stock'), 'stock')]"), 0, 6) as $block) {
        echo '  ', substr($block, 0, 300), "\n";
    }

    echo "\n-- trechos com 'Pix', 'Boleto' ou 'vista' --\n";

    foreach (array_slice(blocks($page['html'], "//*[contains(translate(text(), 'PIXBOLETA', 'pixboleta'), 'pix') or contains(translate(text(), 'PIXBOLETA', 'pixboleta'), 'boleto') or contains(translate(text(), 'PIXBOLETA', 'pixboleta'), 'vista')]"), 0, 8) as $block) {
        echo '  ', substr($block, 0, 400), "\n";
    }

    echo "\n";
}
