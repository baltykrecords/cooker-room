# W grze

[← README](../../README.pl.md) · **Polski** · [In English](../en/game.md)

## Odtwarzanie pokazu
1. W programie: **Export preset** → **Copy for the game**.
2. W grze: panel **Control** → **Music sync** (dla ról z dostępem do świateł).
3. Wklej w pole, **Validate**, potem **Import preset**.
4. Opcjonalnie **▶ Preview**: widzisz tylko Ty. **Hold** wstrzymuje podgląd, **End preview** wraca do sali.
5. Przygotuj tę samą piosenkę w swoim odtwarzaczu i naciśnij **▶ Play** w grze w tym samym momencie. Gra steruje tylko
   światłami, muzyki nie odtwarza. Pod spodem są **Pause, Resume, Stop, Restart**; klik w pasek przeskakuje w czasie.
6. **Save to 1–3** zapisuje preset na później, **Load** go wczytuje.

**Fine-tune events** na dole Music sync przesuwa zdarzenie o pół sekundy, zmienia jego kolor lub jasność, usuwa je albo dodaje
nowe. Zmienia tylko tekst w polu, więc potem naciśnij jeszcze raz **Import preset**.

Ręcznie, bez presetu, w grze są też przyciski **Rainbow lasers** i **Screen strobe (2 s)**.

Kolory konfetti, ognia i kuli można też ustawić ręcznie w **Control → Fire**.

## Czego potrzebuje klub
Klub musi mieć skrypty, które znają figury i kolory efektów (Music, Shared, CookerRoomMachines, CookerRoomLights, CookerRoomFX, CookerRoomServer). Cooker Room je ma; stara kopia miejsca może odrzucić preset albo je pominąć. Preset to dane: gra nigdy nie uruchamia go jako kodu.

Preset zawiera uderzenia piosenki, więc ruch idzie za zmianami tempa. Gdy nie mieszczą się w limicie 200 000 znaków, gra korzysta z BPM.

## Studio Test
Klikasz **Play** w Music sync w Roblox Studio, a utwór rusza na Twoim komputerze w tym samym momencie. Pauza, przewijanie
i Stop też działają.

### W przeglądarce
Raz dla klubu: w Roblox Studio **Game Settings → Security → Allow HTTP Requests**, potem zapisz. Bez tego Studio nie może nic wysłać.

1. W analizatorze otwórz utwór, z którego jest preset, i zaznacz **Studio Test** pod podglądem.
2. Kliknij **Kopiuj Lua** (Copy Lua).
3. W Studio włącz **Play**, przełącz widok na **Server**, wklej kod w **Command Bar** i naciśnij Enter.
4. Wróć do **Client** i wczytaj preset w Music sync. Gdy analizator pokaże **Gotowe**, kliknij **Play** w grze.

Kod wklejasz raz na sesję Play. W Twojej przeglądarce jest zawsze ten sam, więc następnym razem wystarczy strzałka w górę
w Command Bar. Analizator musi być otwarty, ale może być pod oknem Studio. Traktuj kod jak hasło: kto go ma, może sterować
Twoim dźwiękiem. Gdy dźwięk jest spóźniony, spróbuj +30 ms, a gdy za wcześnie, −30 ms. Jeśli nic nie dochodzi, **Output**
w Studio napisze dlaczego.

| Status | Znaczenie |
|---|---|
| **Waiting for Studio** (Czekam na Studio) | Nic nie dochodzi: sprawdź **Allow HTTP Requests**, widok **Server** i uruchom kod jeszcze raz. |
| **Load preset in Studio** (Wczytaj preset w Studio) | Połączenie działa; zaimportuj preset w Music sync. |
| **Wrong preset** | Nazwa lub długość piosenki jest inna niż w utworze otwartym w analizatorze. |
| **Ready**, **Paused** (Gotowe, Pauza) | Naciśnij **Play** w grze. |
| **No sound** | Analizator nie ma czego odtworzyć: otwórz utwór jeszcze raz. |

Na nasz serwer idą tylko nazwa utworu, jego długość i pozycja, bez presetu. Ostatni stan jest trzymany w pamięci.

### W programie na Windows
1. Otwórz MP3 w programie, poczekaj na analizę i zamknij podsumowanie przyciskiem Close.
2. Zaznacz Studio Test. W Roblox Studio uruchom lokalny Play w Cooker Room.
3. Kliknij Copy Lua. Przełącz widok Studio na Server, wklej skopiowany kod do Command Bar i naciśnij Enter. Wykonaj to raz na sesję Play. Nie dodawaj skryptu do projektu.
4. Wróć do Client. W Music Sync zaimportuj odpowiadający utworowi preset v4. Możesz użyć plików z `Pokazy/` lub eksportu bieżącego projektu. Nie zapisuj do slotu.
5. Przy statusie Ready steruj pokazem w Music Sync. Play, pauza, przewijanie i Stop sterują lokalnym audio. Po wyłączeniu Studio Test wraca zwykły odtwarzacz.

Jeśli dźwięk jest spóźniony, spróbuj +30 ms. Jeśli wyprzedza światła, zacznij od −30 ms. Zmiany działają w czasie odtwarzania. Przy starcie i przewijaniu może umknąć początek uderzenia. Żeby ocenić drop, zacznij sekundę wcześniej.

| Status | Znaczenie |
|---|---|
| **Waiting for Studio** | Brak świeżego sygnału: sprawdź, czy jesteś w widoku Server, i uruchom kod jeszcze raz. |
| **Wrong preset** | Inna nazwa lub długość piosenki. |
| **No audio device** | Działa tylko zegar. |

Przy kilku otwartych sesjach Studio uruchom kod w jednej. Program czyta dziennik Studio w jego zwykłym folderze Windows, po pięciu
sekundach bez sygnału wycisza dźwięk, a MP3 zostaje na komputerze. Koniec Play usuwa kod.

## Ostrzeżenie dla gości (kopia miejsca)
Cooker Room sam pokazuje ostrzeżenie (`CookerRoomUI`). W kopii miejsca bez niego dodaj LocalScript `CookerRoomWarning`
w StarterPlayer > StarterPlayerScripts i wklej [`roblox/CookerRoomWarning.client.lua`](../../roblox/CookerRoomWarning.client.lua). Nie używaj obu naraz.
