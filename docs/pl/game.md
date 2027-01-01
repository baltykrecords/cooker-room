# W grze

[← README](../../README.pl.md) · **Polski** · [In English](../en/game.md)

## Odtwarzanie pokazu
1. W programie: **Export preset** → **Copy for the game**.
2. W grze: panel **Control** → **Music sync** (dla ról z dostępem do świateł).
3. Wklej w pole, **Validate**, potem **Import preset**.
4. Opcjonalnie **▶ Preview**: widzisz tylko Ty.
5. Przygotuj tę samą piosenkę w swoim odtwarzaczu i naciśnij **▶ Play** w grze w tym samym momencie. Gra steruje tylko
   światłami, muzyki nie odtwarza. Pod spodem są **Pause, Resume, Stop, Restart**; klik w pasek przeskakuje w czasie.
6. **Save to 1–3** zapisuje preset na później, **Load** go wczytuje.

Ręcznie, bez presetu, w grze są też przyciski **Rainbow lasers** i **Screen strobe (2 s)**.

Kolor konfetti można też ustawić ręcznie w **Control → Fire**.

## Czego potrzebuje klub
Klub musi mieć skrypty, które znają figury i kolor konfetti (Music, Shared, CookerRoomMachines, CookerRoomLights). Cooker Room je ma; stara kopia miejsca może odrzucić preset albo je pominąć. Preset to dane: gra nigdy nie uruchamia go jako kodu.

Preset zawiera uderzenia piosenki, więc ruch idzie za zmianami tempa. Gdy nie mieszczą się w limicie 200 000 znaków, gra korzysta z BPM.

## Studio Test (Windows)
1. Otwórz MP3 w programie, poczekaj na analizę i zamknij podsumowanie przyciskiem Close.
2. Zaznacz Studio Test. W Roblox Studio uruchom lokalny Play w Cooker Room.
3. Kliknij Copy Lua. Przełącz widok Studio na Server, wklej skopiowany kod do Command Bar i naciśnij Enter. Wykonaj to raz na sesję Play. Nie dodawaj skryptu do projektu.
4. Wróć do Client. W Music Sync zaimportuj odpowiadający utworowi preset v4. Możesz użyć plików z `Pokazy/` lub eksportu bieżącego projektu. Nie zapisuj do slotu.
5. Przy statusie Ready steruj pokazem w Music Sync. Play, pauza, przewijanie i Stop sterują lokalnym audio. Po wyłączeniu Studio Test wraca zwykły odtwarzacz.

Jeśli dźwięk jest spóźniony, spróbuj +30 ms. Jeśli wyprzedza światła, zacznij od −30 ms. Zmiany działają w czasie odtwarzania. Przy starcie i przewijaniu może umknąć początek uderzenia. Żeby ocenić drop, zacznij sekundę wcześniej.

Waiting for Studio oznacza brak świeżego sygnału. Sprawdź widok Server i ponownie uruchom kod. Wrong preset oznacza rozbieżność nazwy lub długości. No audio device oznacza, że działa tylko zegar. Przy kilku sesjach Studio uruchom kod w jednej. Skrypt wypisuje do Output czas i dane presetu po zmianie oraz co dwie sekundy. Program w trybie Studio Test filtruje lokalne dzienniki Studio w standardowym folderze Windows. Po pięciu sekundach bez sygnału wycisza odtwarzacz. Koniec Play usuwa skrypt. MP3 pozostaje na komputerze.

## Ostrzeżenie dla gości (kopia miejsca)
Cooker Room sam pokazuje ostrzeżenie (`CookerRoomUI`). W kopii miejsca bez niego dodaj LocalScript `CookerRoomWarning`
w StarterPlayer > StarterPlayerScripts i wklej [`roblox/CookerRoomWarning.client.lua`](../../roblox/CookerRoomWarning.client.lua). Nie używaj obu naraz.
