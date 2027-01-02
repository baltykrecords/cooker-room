# Cooker Room Song Analyzer: wersja na serwer

Instrukcja dla osoby (lub asystenta AI), która stawia aplikację na serwerze obok istniejących stron.
Serwer docelowy: Oracle Cloud Ampere (`aarch64`), Oracle Linux 9, Docker Compose.

## Co to jest

Jeden kontener (`cooker_web`): FastAPI + silnik analizatora w Pythonie, bez bazy danych. Nie rusza istniejących stron,
ich kontenerów ani bazy. Analizuje **jeden utwór naraz** (reszta czeka w kolejce).

| Zasób | Ile |
|---|---|
| Dysk | obraz ok. 1 GB (w tym modele AI 0,3 GB), do 2 GB na chwilowe pliki |
| RAM | ok. 1–2,7 GB w trakcie analizy (zmierzone: 8 min muzyki = 2,0 GB, 12 min = 2,7 GB); limit kontenera 4 GB |
| CPU | limit 1,5 rdzenia |

## Przed startem

```sh
df -h /                 # potrzebne co najmniej 4 GB wolnego (obraz i cache budowania)
docker system df        # co zajmuje miejsce; cache budowania można wyczyścić: docker builder prune
ss -ltnp | grep 8020    # port 8020 ma być wolny (inny: COOKER_PORT w deploy/.env)
```

## Uruchomienie

1. Skopiuj repozytorium (ten folder i wszystko obok) do `/home/opc/cooker-room`.
2. Ustaw wspólne hasło, co najmniej 10 znaków, najlepiej długie i losowe:

   ```sh
   cd /home/opc/cooker-room
   cp deploy/.env.example deploy/.env
   nano deploy/.env            # COOKER_PASSWORD=...
   chmod 600 deploy/.env
   ```

3. Zbuduj i uruchom (pierwsze budowanie pobiera modele i trwa kilka minut):

   ```sh
   docker compose -f deploy/docker-compose.yml up -d --build
   docker compose -f deploy/docker-compose.yml ps        # stan: healthy
   curl -s http://127.0.0.1:8020/healthz                 # {"ok":true}
   ```

## Adres i HTTPS (reverse proxy)

Kontener słucha tylko na `127.0.0.1:8020`, więc z internetu widać go dopiero przez reverse proxy.
**Najpierw sprawdź, czego używają obecne strony** (`sudo ss -ltnp | grep -E ':80|:443'`, `docker ps`).
Proponowany adres: `cooker.baltykrecords.duckdns.org` (DuckDNS powinien kierować subdomeny na ten sam adres;
sprawdź `ping cooker.baltykrecords.duckdns.org`). Wymagany jest **HTTPS**: hasło nie może iść otwartym tekstem,
a przycisk „Copy for the game” bez HTTPS nie może sam skopiować presetu.

Proxy musi: przyjmować pliki do 100 MB, czekać na wolne wysyłanie i przekazywać `X-Forwarded-For`
oraz `X-Forwarded-Proto` (bez nich wszyscy wyglądają jak jeden adres i dzielą limit prób logowania).

**Nginx na hoście:**

```nginx
server {
    server_name cooker.baltykrecords.duckdns.org;
    client_max_body_size 110m;
    location / {
        proxy_pass http://127.0.0.1:8020;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }
    listen 80;
}
```

Potem certyfikat (`sudo certbot --nginx -d cooker.baltykrecords.duckdns.org`). Na Oracle Linux z SELinux może być
potrzebne `sudo setsebool -P httpd_can_network_connect 1`.

**Caddy na hoście** (certyfikat i nagłówki robi sam):

```
cooker.baltykrecords.duckdns.org {
    request_body {
        max_size 110MB
    }
    reverse_proxy 127.0.0.1:8020
}
```

**Proxy w kontenerze:** `127.0.0.1` wskazuje wtedy na sam kontener proxy. Dołącz `cooker_web` do sieci, w której jest
proxy (np. `baltyk-records_default`, sprawdź `docker network ls`), i kieruj ruch na `cooker_web:8000`:

```yaml
# deploy/docker-compose.override.yml
services:
  cooker_web:
    networks: [default, web]
networks:
  web:
    external: true
    name: baltyk-records_default
```

i uruchom z oboma plikami: `docker compose -f deploy/docker-compose.yml -f deploy/docker-compose.override.yml up -d`.
Uwaga: w tej sieci jest też baza strony głównej, więc rób to tylko, jeśli proxy naprawdę tego wymaga.

## Pod ścieżką na istniejącej stronie (np. `/narzedzia/analizator`), Caddy w kontenerze

W `deploy/.env` dodaj (nazwę sieci Caddy pokaże `docker inspect <kontener-caddy>`):

```
COOKER_BASE_PATH=/narzedzia/analizator
COOKER_PROXY_NETWORK=baltyk-records_default
COMPOSE_FILE=docker-compose.yml:docker-compose.caddy.yml
```

W Caddyfile, w bloku domeny, przed dotychczasowym `reverse_proxy` (który trafia do `handle`):

```
    redir /narzedzia/analizator /narzedzia/analizator/ 308
    handle_path /narzedzia/analizator/* {
        reverse_proxy cooker_web:8000
    }
    handle {
        reverse_proxy web:8000
    }
```

## Kolejka

Analizy idą po jednej, w kolejności zgłoszeń. Każdy widzi, ile jest w toku i ile czeka, a czekający swoje miejsce
i szacowany czas (liczony z poprzednich analiz). Czekać może naraz `COOKER_MAX_QUEUE` utworów. Kto zamknie kartę,
traci miejsce po `COOKER_AWAY_SECONDS`.

## Sprawdzenie po wdrożeniu

1. Wejdź na stronę, zaloguj się wspólnym hasłem.
2. Wrzuć utwór 3–4 min. Na tym serwerze czas analizy **nie był jeszcze mierzony** (na x86 to ok. 1–2 min).
3. Export preset → Copy for the game → w grze: Control → Music sync → Import preset.
4. Sprawdź, że obie dotychczasowe strony dalej działają.

## Dane i bezpieczeństwo

- `POST /sync/<kod>` działa bez logowania, bo pisze tam Roblox Studio (Studio Test). Przyjmuje tylko podpisany kod
  i krótki opis stanu odtwarzania; trzymany jest ostatni, w pamięci.
- Wgrana muzyka i rozdzielone ścieżki są usuwane **najpóźniej po godzinie** (`COOKER_AUDIO_MINUTES`), od razu po
  wgraniu kolejnego utworu w tej samej karcie i przy każdym restarcie. Projekt i preset zostają u użytkownika.
- Otwarte edycje żyją w pamięci: po restarcie kontenera trzeba wczytać zapisany projekt. Kto nie zapisał,
  zobaczy po powrocie na stronę okno z kodem presetu i projektem (kopia leży w jego przeglądarce do 14 dni).
- W wolumenie `cooker_data` są tylko własne palety (wspólne dla zespołu) i klucz logowania.
- Zmiana hasła w `.env` + `up -d` wylogowuje wszystkich.
- `deploy/.env` nie może trafić do gita ani do paczki ZIP.
- Zostaw dostęp tylko dla zespołu: licencje wag Spleetera i danych treningowych musicnn nie są wyjaśnione dla usługi
  publicznej (`THIRD_PARTY_LICENSES.md`).

## Aktualizacja i wyłączenie

```sh
cd /home/opc/cooker-room          # podmień pliki (git pull albo nowa paczka), deploy/.env zostaje
sh deploy/update.sh               # buduje, czeka, aż minie czas na zapisanie pracy, i podmienia (sh deploy/update.sh 20: 20 minut)
docker image prune -f             # stary obraz, żeby nie zapełniał dysku
docker compose -f deploy/docker-compose.yml logs --tail 100     # dziennik
docker compose -f deploy/docker-compose.yml down                # wyłączenie; wolumen zostaje
```

**Czekania nie da się pominąć przez nieuwagę.** Pilnuje go sama aplikacja, a nie skrypt: gdy Docker każe jej się wyłączyć
(`up -d`, `restart`, `stop`, `down`) i ktoś ma otwarty utwór, aplikacja pokazuje mu odliczanie i działa dalej, aż czas minie albo ostatnia taka osoba zamknie stronę.
Polecenie w terminalu wygląda wtedy, jakby się zawiesiło: to normalne, nie przerywaj go. Gdy nikt nie ma otwartego utworu
(sama strona startowa się nie liczy), wszystko dzieje się od razu. Domyślnie jest 10 minut (`COOKER_UPDATE_MINUTES`, od 5 do 30). Nie używaj `docker kill`, `docker rm -f` ani `-t 0`:
tylko one odcinają ludzi bez ostrzeżenia, tak samo jak restart całego serwera.

Przed restartem całego serwera najpierw `docker compose -f deploy/docker-compose.yml stop`. Samo ostrzeżenie:
`docker exec cooker_web python -m cooker.web.notice 10`, odwołanie: `... notice off`.
W ostatnich 2 minutach nie da się zacząć nowej analizy. Skrypt zostawia poprzedni obraz jako `cooker-room-cooker_web:previous`.

## Ustawienia (`deploy/.env`)

| Zmienna | Domyślnie | Znaczenie |
|---|---|---|
| `COOKER_PASSWORD` | brak, wymagane | wspólne hasło |
| `COOKER_PORT` | 8020 | port na hoście |
| `COOKER_MAX_MINUTES` | 10 | najdłuższy utwór |
| `COOKER_MAX_MB` | 100 | największy plik |
| `COOKER_UPDATE_MINUTES` | 10 | ile minut na zapisanie pracy przed wyłączeniem (5–30) |
| `COOKER_AUDIO_MINUTES` | 60 | po ilu minutach muzyka znika z serwera |
| `COOKER_BASE_PATH` | `/` | ścieżka, pod którą proxy udostępnia aplikację |
| `COOKER_MAX_QUEUE` | 8 | ile analiz może czekać w kolejce |
| `COOKER_AWAY_SECONDS` | 180 | po ilu sekundach bez kontaktu z przeglądarką miejsce przepada |
