# Cooker Room Song Analyzer

[English](README.md) · **Polski** · wersja 0.4.1 · [historia wersji](CHANGELOG.pl.md)

Wczytujesz piosenkę i dostajesz pokaz świateł dla Cooker Roomu, klubu w Robloxie. Program znajduje rytm, instrumenty
i części utworu, a potem układa do nich światła, lasery, ogień i konfetti. Oglądasz pokaz z góry, poprawiasz, co chcesz,
i wklejasz wynik do gry. Działa na Twoim komputerze, gdzie zostaje też muzyka, albo w przeglądarce, na naszym serwerze.

> **Uwaga:** pokazy zawierają migające światło, które może wywołać napad padaczkowy. Uprzedź gości.

## Start
1. Windows: dwuklik na `start_windows.bat`. macOS i Linux: `bash start_mac_linux.sh`. Potrzebny jest Python 3.11 lub nowszy; wszystkie kroki i programy niewymagające Pythona opisuje [instalacja](docs/pl/install.md).
2. **Open track** i wybierz MP3, WAV, FLAC lub OGG.
3. Naciśnij **spację** i oglądaj. Sprawdź części utworu w zakładce **Sections**.
4. **Export preset → Copy for the game**, potem w grze **Control → Music sync → Import preset**.

## Co potrafi
- **Słyszy** tempo, takty, perkusję, bas, wokal, pianino i inne instrumenty, akordy oraz części takie jak zwrotka, pre-chorus, refren i drop
- **Układa** pokaz: osiem choreografii refrenu, kolory dobrane do piosenki, figury laserów, ruchomych głów i parkietu
- **Proponuje** duże momenty (ogień, konfetti, iskry, strob, mgła), które zaznaczasz lub odznaczasz
- **Pozwala poprawić** wszystko na osi czasu, z cofaniem, własnymi paletami i porównaniem z poprzednią wersją
- **Sprawdza** pokaz pod kątem pustych i jednostajnych fragmentów i je naprawia
- **Eksportuje** preset, który gra czyta jako dane

## Dokumentacja
| Strona | Co tam jest |
|---|---|
| [Instalacja](docs/pl/install.md) | Windows, macOS, Linux, gotowe programy, aktualizacja, wersja webowa |
| [Okno programu](docs/pl/guide.md) | Szybki start, górny pasek, podgląd, oś czasu, skróty |
| [Zakładki](docs/pl/tabs.md) | Każde ustawienie w zakładkach po prawej |
| [Efekty i figury](docs/pl/effects.md) | Co kiedy się dzieje, figury laserów, przykładowe pokazy |
| [W grze](docs/pl/game.md) | Odtwarzanie pokazu, test z Roblox Studio |
| [Gdy coś nie pasuje](docs/pl/help.md) | Problemy i to, czego program nie rozpoznaje |
| [Historia wersji](CHANGELOG.pl.md) | Co się zmieniało i starsze wersje |

## Dla programistów
[Architektura](docs/ARCHITECTURE.md) · [Format presetu](docs/PRESET_FORMAT.md) · [Co zmierzono](docs/VALIDATION.md) · [Audyt wersji 2.0](docs/AUDIT.md) (po angielsku) · [Serwer](deploy/README.md) · [Strona klubu](site/README.md) · [Licencje](THIRD_PARTY_LICENSES.md)

    python -m unittest discover -s tests -t .    # wszystkie testy
    python -m tests.evaluate                     # dokładność na utworach syntetycznych
    python -m tests.real_arrangement FOLDER      # opis nagrań w pliku
    python -m tools.compare_shows map.json old.json new.json out
