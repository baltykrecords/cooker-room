# Strona Cooker Roomu

Zwykłe pliki, bez budowania: `public/` podaje mały kontener Caddy (`docker compose up -d`). Proxy przed nim zdejmuje
z adresu `/cookerroom` i przekazuje resztę do `cookerroom_site:80`. Sieć proxy jest wpisana w `docker-compose.yml`.

Teksty są w `public/index.html` w trzech językach (`pl`, `en`, `pt-BR`). Wybrany język jest wspólny ze stronami Bałtyku
(`?lang=` w adresie, potem `baltyk_lang` w `localStorage`).

Fonty: Oxanium i Barlow na licencji OFL, teksty licencji leżą w `public/fonts/`.
