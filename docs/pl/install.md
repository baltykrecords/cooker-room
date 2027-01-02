# Instalacja

[← README](../../README.pl.md) · **Polski** · [In English](../en/install.md)

| System | Python (64-bit) | Uruchamianie | Samodzielna aplikacja |
|---|---|---|---|
| Windows 10 lub 11 | 3.11 lub nowszy | `start_windows.bat` | tak, patrz niżej, albo `build_windows.bat` |
| macOS, Apple Silicon (M1 i nowsze) | 3.11 lub nowszy | `bash start_mac_linux.sh` | nie ma, uruchom ze źródeł |
| macOS, Intel | 3.11, 3.12 lub 3.13 | `bash start_mac_linux.sh` | tak, patrz niżej |
| Linux (x86_64) | 3.11 lub nowszy | `bash start_mac_linux.sh` | tak, patrz niżej |

Najlepiej Python 3.12–3.14. Na 3.15 program działa, ale bez modeli AI (ONNX Runtime nie ma jeszcze wersji dla 3.15).

## Gotowe programy (bez instalowania Pythona)
Wersja 0.3.7 (wtedy nazywała się 3.7): [Windows i Linux](https://github.com/baltykrecords/cooker-room/actions/runs/52943773428), [macOS Intel](https://github.com/baltykrecords/cooker-room/actions/runs/52978367398). Plik jest na dole strony, w sekcji **Artifacts**
(trzeba być zalogowanym na GitHubie; pliki są trzymane 90 dni). Starszy kod: [historia wersji](../../CHANGELOG.pl.md). Nie mają tego, co doszło później (figury, Studio Test, kolory efektów); do tego uruchom program [ze źródeł](#ze-źródeł-każdy-system) albo użyj strony. Nowe może zbudować osoba z dostępem do repozytorium: **Actions → Build apps → Run workflow**.

**Na Maki z Apple Silicon (M1 i nowsze) gotowego programu nie ma**, bo GitHub nie przydzielił maszyny do jego zbudowania.
Program działa tam ze źródeł: [instrukcja dla macOS](#macos).

| Plik | Dla kogo |
|---|---|
| `CookerAnalyzer-Windows` | Windows 10 lub 11 |
| `CookerAnalyzer-macOS-Intel` | starsze Maki z procesorem Intel |
| `CookerAnalyzer-Linux` | 64-bitowy Linux (budowany na Ubuntu 22.04) |

- **Windows:** rozpakuj ZIP do osobnego folderu i uruchom `CookerAnalyzer.exe`. Program nie jest podpisany, więc Windows
  może ostrzegać: kliknij **Więcej informacji → Uruchom mimo to**.
- **macOS:** rozpakuj dwa razy (GitHub pakuje plik w jeszcze jeden ZIP) i przeciągnij **Cooker Room Analyzer** do
  Aplikacji. Program nie jest podpisany kontem deweloperskim Apple, więc pierwsze uruchomienie zostanie zablokowane.
  Wejdź w **Ustawienia systemowe → Prywatność i ochrona**, przewiń w dół i kliknij **Otwórz mimo to**.
- **Linux:** rozpakuj ZIP, potem `tar -xzf CookerAnalyzer-Linux.tar.gz` i uruchom `./CookerAnalyzer/CookerAnalyzer`.
- Przy pierwszym uruchomieniu program proponuje pobranie modeli AI (około 290 MB, raz).

## Ze źródeł (każdy system)
**Pobranie:** na GitHubie **Code → Download ZIP** i rozpakuj, albo
`git clone https://github.com/baltykrecords/cooker-room.git`.

Pierwsze uruchomienie wymaga internetu: program instaluje biblioteki do folderu `.venv` obok siebie i pyta o każdy
model AI (razem około 290 MB). Potem działa bez internetu.

## Windows
1. Zainstaluj Pythona: w Wierszu polecenia `winget install Python.Python.3.14` albo instalator z python.org.
2. Kliknij dwukrotnie `start_windows.bat`.

Samodzielny `.exe`: dwuklik na `build_windows.bat`. Wynik jest w `dist\CookerAnalyzer\` (trzymaj cały folder razem).

## macOS
1. Zainstaluj Pythona: `brew install python@3.13` albo instalator z python.org.
2. Otwórz **Terminal**, wpisz `cd ` (ze spacją), przeciągnij folder programu do okna i naciśnij Enter.
3. `bash start_mac_linux.sh`

## Linux
1. Zainstaluj Pythona i dwie biblioteki systemowe:

   | Dystrybucja | Polecenie |
   |---|---|
   | Ubuntu, Debian, Mint | `sudo apt install python3 python3-venv libportaudio2 libxcb-cursor0` |
   | Fedora | `sudo dnf install python3 portaudio xcb-util-cursor` |
   | Arch | `sudo pacman -S python portaudio xcb-util-cursor` |

2. W folderze programu: `bash start_mac_linux.sh`

Bez PortAudio program działa, tylko nie gra dźwięku. Ubuntu 22.04 ma Pythona 3.10, a to za stara wersja.

## Aktualizacja i naprawa
- **Aktualizacja:** `git pull` albo rozpakuj nowy ZIP na stary folder (zostaną `models` i `.venv`). Jeśli nowa wersja
  potrzebuje innych bibliotek, usuń `.venv` i uruchom jeszcze raz.
- **Instalacja się nie udała albo program nie startuje:** usuń folder `.venv` i uruchom skrypt ponownie.
- **Sprawdzenie instalacji:** `CookerAnalyzer.exe --selftest piosenka.mp3 raport.txt`

Sprawdzone: starsze wersje były używane na Windows. Na Linuksie przeszła czysta instalacja i testy (Ubuntu; polecenia
dla Fedory i Archa nie były sprawdzane). Na macOS sprawdzono tylko wersje bibliotek, nikt tam programu nie uruchamiał.

## Wersja przez przeglądarkę
Ten sam program w przeglądarce, na naszym serwerze. Jak go postawić: [deploy/README.md](../../deploy/README.md).
| | Na stronie |
|---|---|
| Dostęp | Hasło; **Wyloguj** jest w prawym górnym rogu. |
| Język | PL, EN, PT, w prawym górnym rogu. |
| Utwory | Do 10 minut i 100 MB, chyba że serwer ustawiono inaczej. |
| Kolejka | Analizowany jest jeden utwór naraz. Widzisz swoje miejsce; czekać może do 8 osób. |
| Twoja muzyka | Trafia na serwer i znika z niego najpóźniej po godzinie albo gdy otworzysz następny utwór. |
| Twoja praca | **Zapisz projekt** pobiera plik. Pokaz przetrwa odświeżenie strony, ale przepada, gdy zamkniesz kartę, po 24 godzinach bez używania i przy aktualizacji serwera. Przed aktualizacją pasek u góry odlicza czas, a niezapisana praca sama zapisuje się do pliku. Jeśli i tak nie zapiszesz, po powrocie na stronę w tej samej przeglądarce zobaczysz kod presetu do skopiowania. |
| Własne palety | Widzą je wszyscy, którzy korzystają z serwera. |
| [Studio Test](game.md#studio-test) | Wymaga jednego ustawienia w Roblox Studio. |

Nazwy przycisków po polsku: [lista](names.md).

Strona klubu leży w [site/](../../site/README.md).

Na własnym komputerze (macOS i Linux):

    pip install -r cooker/web/requirements.txt && python setup_models.py
    COOKER_PASSWORD=dlugie-haslo python -m cooker.web          # potem http://127.0.0.1:8000
