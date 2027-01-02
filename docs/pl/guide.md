# Okno programu: od piosenki do gotowego pokazu

[← README](../../README.pl.md) · **Polski** · [In English](../en/guide.md)

Zakładki po prawej mają osobną stronę: [Zakładki](tabs.md).

## Szybki start
1. **Open track** (albo przeciągnij plik na okno). MP3, WAV, FLAC lub OGG, do 15 minut.
2. Poczekaj na kartę **Your show is ready**. Pierwsza analiza piosenki trwa zwykle od kilkudziesięciu sekund do kilku minut.
3. Sprawdź części utworu w zakładce **Sections**. Źle rozpoznaną część popraw w kolumnie **Type**.
4. **Spacja**: odtwórz i oglądaj.
5. Zakładka **[Special effects](tabs.md#special-effects)**: odznacz to, czego nie chcesz.
6. **Export preset** → **Copy for the game** → w grze **Control → Music sync**.

Przy pierwszym uruchomieniu program proponuje krótki **samouczek**. Można go pominąć (**Skip**) i otworzyć później
z **Help and info**. Program otwiera się od razu na całym ekranie.

### Karta „Your show is ready”
| Przycisk | Co robi |
|---|---|
| **Play the show** | Zamyka kartę i od razu odtwarza pokaz. |
| **See the suggestions** | Otwiera zakładkę **Special effects**, gdzie wybierasz duże momenty (ogień, konfetti, strob…). |
| **Remove strobes** | Usuwa z pokazu wszystkie stroby (można cofnąć przez **Undo**). |
| **Close** | Tylko zamyka kartę. Nic nie odtwarza i nic nie zmienia. |

## Górny pasek
| Element | Co robi |
|---|---|
| **Open track** | Analizuje plik audio i układa pokaz. |
| **Cancel** | Widoczny tylko w trakcie analizy. Przerywa ją, nic się nie zmienia. |
| **Open project** | Otwiera zapisaną pracę (plik `.cooker.json`). Jeśli plik audio został przeniesiony, program poprosi o wskazanie go. |
| **Save project** | Zapisuje analizę, pokaz, ustawienia i Twoje zmiany. |
| **Import preset** | Wczytuje gotowy preset (wersje 1–4) do edycji. Najpierw otwórz tę samą piosenkę. Włącza tryb Manual assisted. |
| **Export preset** | Pokazuje raport sprawdzenia, potem **Copy for the game** (do schowka) albo **Save to file**. Przy błędach (ERROR) eksport jest zablokowany. |
| **Help and info** | Cztery strony: **How to use** (skróty i rozwiązania częstych problemów), **All functions** (każda funkcja, z wyszukiwarką), **What changed** (każda wersja) i **About the app**. Stąd uruchomisz też samouczek. |
| Numer wersji | Na stronie, w prawym górnym rogu. Kropka oznacza nowości; kliknij, żeby je przeczytać. |
| **Mode** | **Professional** (domyślny) i **Automatic** (prawie to samo, trochę spokojniejszy sufit i tuby): program układa cały pokaz. **Manual assisted**: program tylko podpowiada, podpowiedzi nie trafiają do gry, dopóki ich nie zatwierdzisz (**Keep suggestion** / **Keep all**). |
| **Palette** | Główne kolory piosenki (noszą je refreny). **Auto (per song)** dobiera je do utworu. |
| **+** | Tworzy własną paletę: nazwa i 6 kolorów (Main, Second, Accent, Highlight, Deep, Flash). Zapisuje się na tym komputerze; na stronie trafia na nasz serwer i widzą ją wszyscy. |
| **Density** | Ile dzieje się naraz: **Minimal**, **Balanced**, **Dynamic**, **Intense**. |
| **Energy** | Jak mocno bije pokaz: **Match the track** (z głośności, perkusji i tempa), **Relaxed**, **Club**, **Peak** (cała sala na stopę; gdy stroby są wyłączone, proponuje je dodać). |

Jeśli okno jest wąskie, reszta paska chowa się pod strzałką `»`.

## Podgląd klubu (lewa strona)
Klub widziany z góry, światła w tych samych miejscach co w grze.

| Element | Co robi |
|---|---|
| **Play / Pause**, **Stop**, **Restart** | Odtwarzanie. |
| Zegar | Aktualny czas (godz:min:s.ms). |
| **0.5× … 1.5×** | Szybkość odtwarzania. |
| **Loop** | Zapętla zaznaczone zdarzenia, a gdy nic nie jest zaznaczone, bieżącą część utworu. |
| **Jump to** | Wpisz czas (np. `1:23.45`) i naciśnij Enter. |
| **Volume** | Głośność. Zmienia tylko to, co słyszysz w programie; program ją zapamiętuje. |
| **Pin A**, **View A** | Pin A zapamiętuje obecny pokaz. Po zmianie **View A** odtwarza zapamiętany od tego samego miejsca, a **View edit** wraca do bieżącego. Eksport zawsze dotyczy bieżącego. |
| **Expand** (F11) | Duży podgląd; **Restore** albo F11 przywraca okno. |
| Pasek nad podglądem | Tempo w tym miejscu, uderzenie w takcie i aktualna figura laserów. |
| **Studio Test**, **Copy Lua** | Utwór gra razem z grą w Roblox Studio (w przeglądarce i w programie na Windows). Zobacz [Studio Test](game.md#studio-test). |
| **Calm preview** | Spokojniejszy podgląd bez migania (tylko dla Ciebie, nie zmienia pokazu). |
| **Floor, Ceiling, Movers, Tubes, Lasers, Effects** | Ukrywa lub pokazuje grupy w podglądzie (nie zmienia pokazu). |

To rzut z góry, więc nie widać wysokości wiązek, a ich ruch jest przybliżony.

## Oś czasu (dół okna)
Od góry: linijka czasu, części utworu z pewnością w %, fala dźwięku z numerami taktów, paski instrumentów, akordy
i ścieżki świateł (**Atmosphere, Floor, Booth/ceiling, Movers/spots, Pixel tubes, Lasers, Effects**).

| Czynność | Jak |
|---|---|
| Skok w czasie | Klik na linijce lub fali; przeciągnięcie przewija dźwięk. |
| Przybliżanie | Kółko myszy albo **−** / **+**. **Whole track** pokazuje całość. |
| Przewijanie w bok | Shift+kółko, przeciągnięcie pustego miejsca albo suwak na dole. |
| Przesunięcie granicy części | Przeciągnij jej lewą krawędź. |
| Zaznaczenie | Klik; Shift+klik dodaje kolejne. |
| Przesunięcie zdarzeń | Przeciągnij zaznaczone. |
| **Snap** | Do czego przyciągać: Off, Beat, Downbeat/bar, Eighth, Sixteenth. |
| **Add event** | Nowe zdarzenie w miejscu kursora (typ zmienisz w Inspector). |
| **Copy, Paste, Duplicate** | Kopiowanie (wkleja przy kursorze; Duplicate o takt dalej). |
| **Disable** | Wyłącza zdarzenie bez kasowania. |
| **Delete** | Kasuje; przebudowa go nie przywróci. |
| **Undo** | Cofa (do 40 kroków). |
| **Keep suggestion, Keep all** | Zatwierdza podpowiedzi w trybie Manual assisted. |
| **Rebuild show** | Układa pokaz od nowa; Twoje zmiany zostają. |

Efekty z tego samego momentu leżą w rzędach jeden pod drugim. Gdy coś się nakłada, kliknij jeszcze raz w to samo miejsce,
żeby wziąć następne, albo wybierz je przyciskiem na górze **Inspectora**. Zdarzenia laserów mają na osi swoje kolory.

Bursztynowe znaczniki pokazują nietypowe odstępy między uderzeniami: posłuchaj tych miejsc i w razie potrzeby popraw rytm w **Music**.

## Skróty klawiszowe
| Klawisz | Działanie |
|---|---|
| Spacja | odtwórz / pauza |
| Ctrl+O | otwórz piosenkę |
| Ctrl+S | zapisz projekt |
| Ctrl+E | eksportuj preset |
| Ctrl+C / Ctrl+V | kopiuj / wklej zdarzenia |
| Delete, Backspace | usuń zdarzenia (Backspace tylko na stronie) |
| Ctrl+Z | cofnij |
| Esc | przerwij analizę / zamknij kartę |
| F11 | duży podgląd |
| F1 | pomoc i informacje |

(Na macOS zamiast Ctrl zwykle Cmd.)
