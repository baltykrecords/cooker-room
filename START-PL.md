# Cooker Room Song Analyzer 4.0

## 4.0 · próba świateł

Uruchom program w katalogu głównym gałęzi **analyzer-4.0**. W Windows użyj `start_windows.bat`. Do nowych figur w grze potrzebne są zgodne skrypty Music, Shared i CookerRoomMachines. Starszy parser może odrzucić nowe nazwy. Pobierz [pokazy](Pokazy_4.0/). Plik 00-Laser-Lab działa bez MP3. Przez pierwsze 64 sekundy pokazuje kolejno Wall, Vortex, Cage, Punch, Scissors, Ceiling, Helix i Bloom, po 8 sekund na figurę. Potem następuje finał. Uwaga na intensywne światło.

W **Music** przyciski **−1 beat / +1 beat** zmieniają początek taktu bez przesuwania dźwięku. Gdy granice są za wcześnie o jedno uderzenie, przetestuj +1 beat. Ręcznie chronione sekcje zachowują granice. **Bar starts here** zeruje przesunięcie. Automatyczna analiza porównuje wskazania modelu z wejściami basu, perkusji i pozostałych instrumentów. Nie przesuwa wszystkich nagrań o stałą wartość.

W **Design** włącz **Studio 4.0 FX**. W **Inspector** wybierz aktywne lasery i **Studio figure**. Scissors przecina wiązki, Ceiling tworzy sufit, Helix dwie przeciwbieżne spirale, a Bloom otwiera skupiony wachlarz. Lift określa wysokość lub amplitudę, Blend czas przejścia w uderzeniach. Pasek pokazuje pozycję w takcie i aktualną figurę. Rzut 2D jedynie przybliża ruch i nie symuluje pełnej interpolacji w grze.

**Show quality** ocenia też krótkie zmiany laserów i niepełne cykle. Podczas skąpych rytmicznie zwrotek program może dodać ruch na suficie, ścianach lub grzałkach. Podłoga nie dostaje wokalu.


## Studio 4.0 FX

Otwórz MP3 w nowym projekcie. Zostaw Balanced i włączone Studio 4.0 FX. Program korzysta z istniejącej analizy i dodaje figury w wybranych frazach. Lasery zachowują bazowe przebiegi. Wall tworzy ścianę, vortex wiruje, cage włącza narożniki, punch otwiera wachlarze co dwa uderzenia. Nowe ruchy głowic to arch, focus i pendulum. Akcenty przestrzenne korzystają z miejsc bez kolizji z innymi wzorami. Ring wymaga wolnego parkietu. Płomienie zastępują wybrane dotychczasowe sekwencje.

Kliknij zdarzenie na osi czasu. Studio figure wybiera figurę, base przywraca wzór podstawowy. Cycle określa liczbę uderzeń na cykl, Direction kierunek, Spread szerokość. Front, Side, Rear, Corners pozwalają wybrać figurę dla części laserów. Auto dziedziczy figurę, narożniki obsługują tylko cage. Widok 2D przybliża ruch i pomija wysokość promieni. Wyłączenie Studio 4.0 FX dotyczy automatycznego generowania, a nie zaimportowanych i ręcznych zdarzeń.

Export preset tworzy JSON v4 z mapą beatSeconds, jeśli mieści się w limicie. W przeciwnym razie używa BPM. Użyj aktualnych skryptów Music, Shared, Machines i Lights w Studio. Starsza wersja Shared może odrzucić nowe płomienie. Program nie instaluje skryptów. Do Studio Test wybierz pasujące MP3. Uwaga na intensywne błyski.


Uruchom start_windows.bat. Na świeżej instalacji wymagany jest 64-bitowy Python, najlepiej 3.14, oraz internet do pobrania bibliotek i modeli.

Aby zobaczyć nową choreografię, zacznij od MP3. Import gotowego presetu zachowuje jego oryginalne zdarzenia. W starych projektach pozostają zapisane opcje kolorystyczne.

1. Wybierz Open track i wskaż plik audio. Zacznij od ustawień Balanced i Auto per song.
2. Przejdź do refrenu. F11 powiększa podgląd. Lokalne BPM pokazuje tempo w tym miejscu. Bursztynowe znaczniki sygnalizują nietypowe odstępy.
3. Pin A zapamiętuje podgląd. Po zmianie ustawień użyj View A, żeby porównać ten sam moment. Eksport zawsze dotyczy bieżącej wersji projektu.
4. Export preset tworzy tekst zgodny z Music Sync v4. Sześć gotowych plików znajdziesz w Pokazy_3.9. Każdy wymaga odpowiadającego mu nagrania z tym samym początkiem. Pliki zawierają wyłącznie sterowanie pokazem.
5. Przy wczytywaniu starego presetu jego zdarzenia zostają zachowane. Aby uzyskać nową choreografię od zera, otwórz plik audio jako nowy projekt.

Pokazy zawierają intensywne błyski. Ostrzeż widzów przed odtworzeniem. Calm preview dotyczy podglądu. Przed występem sprawdź ustawienia efektów i stroboskopu.

## Studio Test • Windows

1. Otwórz MP3 w programie, poczekaj na analizę i zamknij podsumowanie przyciskiem Close.
2. Zaznacz Studio Test. W Roblox Studio uruchom lokalny Play w Cooker Room.
3. Kliknij Copy Lua. Przełącz widok Studio na Server, wklej skopiowany kod do Command Bar i naciśnij Enter. Wykonaj to raz na sesję Play. Nie dodawaj skryptu do projektu.
4. Wróć do Client. W Music Sync zaimportuj odpowiadający utworowi preset v4. Możesz użyć plików z Pokazy_3.9 lub eksportu bieżącego projektu. Nie zapisuj do slotu.
5. Przy statusie Ready steruj pokazem w Music Sync. Play, pauza, przewijanie i Stop sterują lokalnym audio. Po wyłączeniu Studio Test wraca zwykły odtwarzacz.

Jeśli dźwięk jest spóźniony, spróbuj +30 ms. Jeśli wyprzedza światła, zacznij od −30 ms. Zmiany działają w czasie odtwarzania. Przy starcie i przewijaniu może umknąć początek uderzenia. Żeby ocenić drop, zacznij sekundę wcześniej.

Waiting for Studio oznacza brak świeżego sygnału. Sprawdź widok Server i ponownie uruchom kod. Wrong preset oznacza rozbieżność nazwy lub długości. No audio device oznacza, że działa tylko zegar. Przy kilku sesjach Studio uruchom kod w jednej. Skrypt wypisuje do Output czas i dane presetu po zmianie oraz co dwie sekundy. Program w trybie Studio Test filtruje lokalne dzienniki Studio w standardowym folderze Windows. Po pięciu sekundach bez sygnału wycisza odtwarzacz. Koniec Play usuwa skrypt. MP3 pozostaje na komputerze.
