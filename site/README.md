# Strona Cooker Roomu

Zwykłe pliki, bez budowania: `public/` podaje mały kontener Caddy (`docker compose up -d`). Proxy przed nim zdejmuje
z adresu `/cookerroom` i przekazuje resztę do `cookerroom_site:80`. Sieć proxy jest wpisana w `docker-compose.yml`.

Każdy język ma własny adres i własny plik: `public/index.html` (polski), `public/en/` i `public/pt/` (portugalski
brazylijski). `public/lang.js` przenosi na język wybrany na stronach Bałtyku (`?lang=` w adresie, potem `baltyk_lang`
w `localStorage`, potem język przeglądarki). Zmieniając tekst albo opis dla wyszukiwarek, zmień go w trzech plikach.

Fonty: Oxanium i Barlow na licencji OFL, teksty licencji leżą w `public/fonts/`.
