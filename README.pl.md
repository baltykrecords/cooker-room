# Cooker Room Song Analyzer 4.0

## 4.0 · próba świateł

Uruchom program w katalogu głównym gałęzi **analyzer-4.0**. W Windows użyj `start_windows.bat`. Do nowych figur w grze potrzebne są zgodne skrypty Music, Shared i CookerRoomMachines. Starszy parser może odrzucić nowe nazwy. Pobierz [pokazy](Pokazy_4.0/). Plik 00-Laser-Lab działa bez MP3. Przez pierwsze 64 sekundy pokazuje kolejno Wall, Vortex, Cage, Punch, Scissors, Ceiling, Helix i Bloom, po 8 sekund na figurę. Potem następuje finał. Uwaga na intensywne światło.

W **Music** przyciski **−1 beat / +1 beat** zmieniają początek taktu bez przesuwania dźwięku. Gdy granice są za wcześnie o jedno uderzenie, przetestuj +1 beat. Ręcznie chronione sekcje zachowują granice. **Bar starts here** zeruje przesunięcie. Automatyczna analiza porównuje wskazania modelu z wejściami basu, perkusji i pozostałych instrumentów. Nie przesuwa wszystkich nagrań o stałą wartość.

W **Design** włącz **Studio 4.0 FX**. W **Inspector** wybierz aktywne lasery i **Studio figure**. Scissors przecina wiązki, Ceiling tworzy sufit, Helix dwie przeciwbieżne spirale, a Bloom otwiera skupiony wachlarz. Lift określa wysokość lub amplitudę, Blend czas przejścia w uderzeniach. Pasek pokazuje pozycję w takcie i aktualną figurę. Rzut 2D jedynie przybliża ruch i nie symuluje pełnej interpolacji w grze.

**Show quality** ocenia też krótkie zmiany laserów i niepełne cykle. Podczas skąpych rytmicznie zwrotek program może dodać ruch na suficie, ścianach lub grzałkach. Podłoga nie dostaje wokalu.


[English](README.md) | **Polski** · [Sześć pokazów](Pokazy_3.9/) · [Instrukcja Studio Test](START-PL.md)

Analizator odczytuje rytm, instrumenty i części utworu z lokalnego pliku audio. Układa pokaz, który możesz obejrzeć w rzucie z góry, poprawić na osi czasu i wyeksportować do Music Sync. JSON zawiera sterowanie światłami. Muzyka pozostaje na komputerze.

## Pierwszy pokaz w 3.9

1. Uruchom `start_windows.bat` lub `bash start_mac_linux.sh` albo skorzystaj z [wersji webowej](#wersja-przez-przeglądarkę).
2. Wybierz **Open track** i wczytaj MP3. **Import preset** zachowuje gotową choreografię. Aby dostać nowe figury do starego utworu, zacznij od audio.
3. W **Design** zostaw **Studio 4.0 FX** i gęstość **Balanced**. Tryb **Minimal** pomija automatyczne figury 3.9. Generator wybiera akcenty na podstawie sekcji, energii, basu i uderzeń stopy. Pomiędzy nimi nadal działają klasyczne wzory.
4. Przewiń do refrenu. Kliknij zdarzenie **lasers** na osi czasu i w **Inspector → Studio figure** wybierz figurę. Jeśli zdarzenie ma wartość **off**, najpierw wybierz aktywny tryb lasera.
5. Użyj **Pin A**, zmień parametr i włącz **View A**, żeby porównać ten sam fragment. **View edit** wraca do edycji. Eksport dotyczy bieżącej wersji. Podgląd 2D nie pokazuje wysokości wiązek.

### Jak dobrać efekt

| Efekt | Co zobaczysz i kiedy go użyć |
|---|---|
| **Wall** | Ściana promieni zmienia wysokość. Dobry wybór na narastanie przed refrenem. |
| **Vortex** | Wiązki obracają się wokół osi. Na długi refren spróbuj 8 uderzeń na obrót, boków ustawionych na **base** i tyłu na **wall**. |
| **Cage** | Wiązki z narożników zamykają przestrzeń nad parkietem. Sprawdza się przy wejściu mocnego basu. |
| **Punch** | Wachlarz szybko się otwiera co dwa uderzenia. **Cycle** zmienia długość ruchu, a impuls pozostaje co dwa uderzenia. |
| **Focus**, **Arch**, **Pendulum** | Głowice zbiegają się i rozchodzą, tworzą łuk lub kołyszą się jak wahadło. Wybierz zdarzenie **movement**. |
| **Ring**, **Runway** | Pierścień na parkiecie lub przesuwający się pas na parkiecie albo listwach podłogowych. Automatyczny akcent startuje od stopy i wymaga miejsca między wzorami. |
| **Heat**, **Reactor**, **Comet** | Fala na grzałkach lub głównym suficie LED, obrót światła na wentylatorze i smuga na tubach. W **pattern** wybierz jedną pasującą grupę. |
| **Inward Sweep**, **Stage Echo** | Boczne płomienie schodzą do środka lub przechodzą od sceny na boki. Wybierz **flame_burst → Setting**. Generator zastępuje wybrane sekwencje bez dokładania wystrzałów. |

### Regulacja ruchu i koloru

- **Cycle** określa liczbę uderzeń na cykl od 2 do 64. Przy 120 BPM cykl 8 trwa 4 sekundy. **Direction** odwraca kierunek. **Spread** ustawia rozpiętość laserów od 0,5 do 1,4.
- **Front**, **Side**, **Rear** i **Corners** sterują osobnymi grupami. **auto** dziedziczy figurę, **base** przywraca podstawowy wzór. Narożniki obsługują dodatkowo tylko **cage**.
- **Laser colours → Solo / duo, rainbow finale** ogranicza liczbę kolorów w zwykłych partiach. **One colour** pozwala lepiej ocenić ruch. Zmiana figury nie wymaga zmiany palety.
- W **pattern** czas przejścia określa **hold**, a odstęp kolejnych startów **step** lub zapisane trafienia **times**. Na początek ustaw oba czasy na 2 sekundy.
- Wyłączenie **Studio 4.0 FX** dotyczy generowania. Importowane zdarzenia i ręczne poprawki zachowują swoje ustawienia.

### Głośność i konfetti

- **Volume** pod podglądem zmienia tylko to, co słyszysz. Program zapamiętuje ustawienie.
- **Effects → Confetti colour** ustawia konfetti wielokolorowe, w głównym kolorze utworu albo w jednym wybranym. Pojedynczy wystrzał może mieć własny kolor: kliknij go i użyj **Paper colour** w Inspectorze. W klubie ten sam wybór jest w **Control → Fire**.

### Synchronizacja i test lokalny

**Export preset** zapisuje format v4. Pole `track.beatSeconds` pozwala ruchom śledzić lokalne zmiany tempa. Gdy brakuje mapy lub nie mieści się w limicie 200 000 znaków, odtwarzacz korzysta z BPM. Wymagane są skrypty **Music**, **Shared**, **Machines** i **Lights** z obsługą nowych figur. Starszy **Shared** może odrzucić nowe płomienie.

Na Windows włącz **Studio Test**, uruchom lokalny **Play** w Studio i kliknij **Copy Lua** w analizatorze. Wklej kod raz do **Command Bar** po stronie **Server**. Wróć do **Client**, zaimportuj pasujący JSON w Music Sync i po pojawieniu się **Ready** uruchom pokaz. Komputer odtwarza MP3 według zegara Studio. Jeśli słyszysz dźwięk za późno, wypróbuj +30 ms, a jeśli za wcześnie, −30 ms. **Wrong preset** oznacza, że trzeba sprawdzić nazwę i długość nagrania.

Na szybką próbę wybierz **2 Die 4** z folderu pokazów. Około 0:22 zobaczysz **Wall**, a od 0:25,7 **Vortex**. Pokazy mogą zawierać intensywne błyski. **Calm preview** ogranicza je tylko w podglądzie.

## Spis treści
1. [Instalacja](#instalacja)
2. [Szybki start](#szybki-start)
3. [Górny pasek](#górny-pasek)
4. [Podgląd klubu](#podgląd-klubu-lewa-strona)
5. [Zakładki](#zakładki-prawa-strona)
6. [Oś czasu](#oś-czasu-dół-okna)
7. [Skróty klawiszowe](#skróty-klawiszowe)
8. [Efekty: co kiedy się dzieje](#efekty-co-kiedy-się-dzieje)
9. [W grze](#w-grze)
10. [Gdy coś nie pasuje](#gdy-coś-nie-pasuje)
11. [Ograniczenia](#co-program-rozpoznaje-a-czego-nie)

## Instalacja

| System | Python (64-bit) | Uruchamianie | Samodzielna aplikacja |
|---|---|---|---|
| Windows 10 lub 11 | 3.11 lub nowszy | `start_windows.bat` | tak, patrz niżej, albo `build_windows.bat` |
| macOS, Apple Silicon (M1 i nowsze) | 3.11 lub nowszy | `bash start_mac_linux.sh` | nie ma, uruchom ze źródeł |
| macOS, Intel | 3.11, 3.12 lub 3.13 | `bash start_mac_linux.sh` | tak, patrz niżej |
| Linux (x86_64) | 3.11 lub nowszy | `bash start_mac_linux.sh` | tak, patrz niżej |

Najlepiej Python 3.12–3.14. Na 3.15 program działa, ale bez modeli AI (ONNX Runtime nie ma jeszcze wersji dla 3.15).

### Gotowe programy (bez instalowania Pythona)
Wersja 3.7: [Windows i Linux](https://github.com/baltykrecords/cooker-room/actions/runs/52943773428), [macOS Intel](https://github.com/baltykrecords/cooker-room/actions/runs/52978367398). Plik jest na dole strony, w sekcji **Artifacts**
(trzeba być zalogowanym na GitHubie; pliki są trzymane 90 dni). Nowsze: **Actions → Build apps**, najnowszy przebieg.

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

### Starsze wersje
| Wersja | Kod | Pobierz |
|---|---|---|
| 3.7 | [zobacz](https://github.com/baltykrecords/cooker-room/tree/e13d87f5aa6c72ea646483d350755da130fcb651) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/e13d87f5aa6c72ea646483d350755da130fcb651.zip) |
| 3.6 | [zobacz](https://github.com/baltykrecords/cooker-room/tree/cd255987a8557fa188a105e3c9e49467d3995b08) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/cd255987a8557fa188a105e3c9e49467d3995b08.zip) |
| 3.5 | [zobacz](https://github.com/baltykrecords/cooker-room/tree/80b75b2a2f9e01a314595f67343abb98d5ea3004) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/80b75b2a2f9e01a314595f67343abb98d5ea3004.zip) |
| 3.4 | [zobacz](https://github.com/baltykrecords/cooker-room/tree/7db788c0a69d9fa609526fd3f606633dab7d585e) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/7db788c0a69d9fa609526fd3f606633dab7d585e.zip) |
| 3.3 | [zobacz](https://github.com/baltykrecords/cooker-room/tree/e862035ec5d06773ccbace55b5bc4eed1782deca) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/e862035ec5d06773ccbace55b5bc4eed1782deca.zip) |
| 3.2 | [zobacz](https://github.com/baltykrecords/cooker-room/tree/12dbe8cf429c766acfcd5b3187d0e05ab5bcf151) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/12dbe8cf429c766acfcd5b3187d0e05ab5bcf151.zip) |

### Ze źródeł (każdy system)
**Pobranie:** na GitHubie **Code → Download ZIP** i rozpakuj, albo
`git clone https://github.com/baltykrecords/cooker-room.git`.

Pierwsze uruchomienie wymaga internetu: program instaluje biblioteki do folderu `.venv` obok siebie i pyta o każdy
model AI (razem około 290 MB). Potem działa bez internetu.

### Windows
1. Zainstaluj Pythona: w Wierszu polecenia `winget install Python.Python.3.14` albo instalator z python.org.
2. Kliknij dwukrotnie `start_windows.bat`.

Samodzielny `.exe`: dwuklik na `build_windows.bat`. Wynik jest w `dist\CookerAnalyzer\` (trzymaj cały folder razem).

### macOS
1. Zainstaluj Pythona: `brew install python@3.13` albo instalator z python.org.
2. Otwórz **Terminal**, wpisz `cd ` (ze spacją), przeciągnij folder programu do okna i naciśnij Enter.
3. `bash start_mac_linux.sh`

### Linux
1. Zainstaluj Pythona i dwie biblioteki systemowe:

   | Dystrybucja | Polecenie |
   |---|---|
   | Ubuntu, Debian, Mint | `sudo apt install python3 python3-venv libportaudio2 libxcb-cursor0` |
   | Fedora | `sudo dnf install python3 portaudio xcb-util-cursor` |
   | Arch | `sudo pacman -S python portaudio xcb-util-cursor` |

2. W folderze programu: `bash start_mac_linux.sh`

Bez PortAudio program działa, tylko nie gra dźwięku. Ubuntu 22.04 ma Pythona 3.10, a to za stara wersja.

### Aktualizacja i naprawa
- **Aktualizacja:** `git pull` albo rozpakuj nowy ZIP na stary folder (zostaną `models` i `.venv`). Jeśli nowa wersja
  potrzebuje innych bibliotek, usuń `.venv` i uruchom jeszcze raz.
- **Instalacja się nie udała albo program nie startuje:** usuń folder `.venv` i uruchom skrypt ponownie.
- **Sprawdzenie instalacji:** `CookerAnalyzer.exe --selftest piosenka.mp3 raport.txt`

Sprawdzone: starsze wersje były używane na Windows. Na Linuksie przeszła czysta instalacja i testy (Ubuntu; polecenia
dla Fedory i Archa nie były sprawdzane). Na macOS sprawdzono tylko wersje bibliotek, nikt tam programu nie uruchamiał.

## Szybki start
1. **Open track** (albo przeciągnij plik na okno). MP3, WAV, FLAC lub OGG, do 15 minut.
2. Poczekaj na kartę **Your show is ready**. Pierwsza analiza piosenki trwa zwykle od kilkudziesięciu sekund do kilku minut.
3. Sprawdź części utworu w zakładce **Sections**. Źle rozpoznaną część popraw w kolumnie **Type**.
4. **Spacja**: odtwórz i oglądaj.
5. Zakładka **Special effects**: odznacz to, czego nie chcesz.
6. **Export preset** → **Copy for the game** → w grze **Control → Music sync**.

Przy pierwszym uruchomieniu program proponuje krótki **samouczek**. Można go pominąć (**Skip**) i otworzyć później
przyciskiem **Tutorial**. Program otwiera się od razu na całym ekranie.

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
| **Help** | Skróty i kolejność pracy. |
| **Tutorial** | Samouczek. |
| **Mode** | **Professional** (domyślny) i **Automatic** (prawie to samo, trochę spokojniejszy sufit i tuby): program układa cały pokaz. **Manual assisted**: program tylko podpowiada, podpowiedzi nie trafiają do gry, dopóki ich nie zatwierdzisz (**Keep suggestion** / **Keep all**). |
| **Palette** | Główne kolory piosenki (noszą je refreny). **Auto (per song)** dobiera je do utworu. |
| **+** | Tworzy własną paletę: nazwa i 6 kolorów (Main, Second, Accent, Highlight, Deep, Flash). Zapisuje się na tym komputerze. |
| **Density** | Ile dzieje się naraz: **Minimal**, **Balanced**, **Dynamic**, **Intense**. |
| **Energy** | Jak mocno bije pokaz: **Match the track** (z głośności, perkusji i tempa), **Relaxed**, **Club**, **Peak** (cała sala na stopę). |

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
| **Calm preview** | Spokojniejszy podgląd bez migania (tylko dla Ciebie, nie zmienia pokazu). |
| **Floor, Ceiling, Movers, Tubes, Lasers, Effects** | Ukrywa lub pokazuje grupy w podglądzie (nie zmienia pokazu). |

## Zakładki (prawa strona)

### Inspector
Edycja tego, co klikniesz na osi czasu. Gdy nic nie jest zaznaczone: lista typów i **Add at cursor**.

| Pole | Dla czego | Znaczenie |
|---|---|---|
| Type | wszystko | Rodzaj polecenia (lista niżej). |
| Start, End, Duration | większość | Kiedy i jak długo. |
| Transition | kolor, jasność, przejście | Czas przechodzenia; 0 = natychmiast. |
| Intensity | światła | Jasność w %. |
| Colour | światła | Kolor; „section colour” = kolor części utworu. |
| Pattern and direction | pattern | Kształt biegu świateł. |
| Delay between steps, Repetitions | pattern | Tempo kroków. **Use a fixed delay** zamienia kroki z muzyki na równe. |
| Each light stays on | pattern | Jak długo świeci każda lampa. |
| Single lights | pattern | Konkretne lampy, np. `1-4,7` (liczone od lewej). |
| Path, Speed, Size | movement | Ruch ruchomych głów. |
| Effect, Speed | effect | Stały efekt grupy (pulse, wave, chase…). |
| Flashes per second | strobe, screen_strobe | 1–3. |
| Beam colours | lasers | **One colour**, **Rainbow** (tęcza), **Palette colours**. |
| Setting | flame_burst, lasers, fan_speed, fire | Wybór układu płomieni, trybu lasera, biegu wiatraka, rodzaju ognia. |
| Smoke (0-4) | smoke | Ilość dymu. |
| Mirror ball (0-1) | mirrorball | 0 chowa kulę. |
| Floor fog (0-1) | fog | Mgła na podłodze. |
| Fixture groups | światła | Które grupy lamp dostają polecenie. |

Po zaznaczeniu kilku zdarzeń (Shift): **Move by**, **Intensity**, **Colour**, **Send to group** dla wszystkich naraz.
Na dole widać, skąd jest zdarzenie: *Made by the generator*, *Your edit* (przebudowa go nie rusza), *Disabled*, *Suggestion*.

Po kliknięciu paska instrumentu pojawia się: początek, koniec, wejście (Fade-in), aktywność, pewność, „dowody” z modeli
i **Delete segment**, gdy program się pomylił.

**Typy zdarzeń:** `pattern` (bieg świateł), `pulse` (błysk i wygaszenie), `hits` (uderzenia w rytm), `fade` (płynna
zmiana), `set_color`, `set_intensity`, `effect`, `flash` (krótki błysk), `strobe` (lampy stroboskopowe), `screen_strobe`
(miga cała sala i ekran), `movement` (ruch głów), `lasers`, `mirrorball`, `smoke`, `fog` (mgła na podłodze),
`fan_speed` (wiatrak), `flame_burst` (dysze na parkiecie), `fire` (ogień sceniczny: jets, columns, rings, finale),
`co2`, `sparks` (fontanny iskier), `confetti`.

### Sections
Części utworu: intro, verse, pre-chorus, build, pre-drop, chorus, drop, breakdown, bridge, main, interlude, transition, outro.
Od nich zależy cały pokaz, więc warto je sprawdzić.

**Pre-chorus** to śpiewane wejście w refren: krótka część między zwrotką a refrenem albo końcówka długiej zwrotki,
która wraca też przed innym refrenem. Światła narastają jak w buildzie, ale bez strobów. **Build** to narastanie bez
wyraźnego śpiewu (typowe dla muzyki klubowej).

| Kolumna | Znaczenie |
|---|---|
| Name | Nazwa (możesz zmienić). |
| Type | Rodzaj części. Zmiana przebudowuje pokaz. |
| Start, End | Granice; można wpisać czas albo przeciągnąć na osi. |
| Sure | Jak pewny jest program; „yours” = ustawione przez Ciebie. |
| Palette | Osobna paleta dla tej części. |
| Colours | Trzy kolory tej części; kliknij, żeby zmienić. |
| Character | Opis brzmienia. |

Przyciski: **Split at cursor** / **New at cursor** (dzieli w miejscu kursora), **Merge with next** (łączy z następną),
**Duplicate** (kopiuje światła tej części na następną), **Delete**, **Regenerate selected** (układa od nowa tylko
zaznaczone części, także kasując w nich Twoje zmiany).

**Kiedy „chorus” ma znaczenie:** ogień, konfetti, iskry i strob na cały ekran trafiają tylko do części typu chorus/drop,
których program jest pewny (domyślnie od 60%) albo które ustawiłeś sam.

### Special effects
Lista „dużych momentów”, które program proponuje dla tej piosenki: czas, efekt i dlaczego tu.

- Ptaszek przy czasie włącza lub wyłącza dany moment (pokaz od razu się przebudowuje).
- Dwuklik na wierszu albo **▶ Watch selected**: odtwarza od 3 sekund przed momentem.
- **Use all** / **Use none**: zaznacza lub odznacza wszystkie propozycje.
- Pozycja wyszarzona: ten rodzaj efektu jest wyłączony w zakładce **Effects**.

Ta lista dotyczy dużych momentów. Zwykłe akcenty (np. pojedynczy płomień na wejściu refrenu albo CO2) są częścią pokazu;
żeby pozbyć się ich całkiem, wyłącz dany efekt w **Effects**.

### Layers
Po wierszu na instrument. **Show**: pokazuje pasek na osi czasu. **Use**: czy instrument wpływa na światła.
**Add segment at cursor**: dopisz instrument, którego program nie usłyszał.

### Show quality
- **Evaluate show**: liczy m.in. średnią liczbę zapalonych grup, kontrast, najdłuższy odcinek bez zmian, puste sekundy
  i o ile jaśniejszy jest refren od tego przed nim. Wykres pokazuje, które grupy świecą w czasie (klik = skok).
- **Repair weak spots**: naprawia puste i zbyt długie jednakowe fragmenty.
- **New variation**: układa pokaz od nowa w innym wariancie (inne choreografie i kolory).

„Weak spot” na liście można kliknąć dwa razy, żeby do niego skoczyć. Dobry wynik nie znaczy, że pokaz jest ładny. Obejrzyj go.

### Design
| Ustawienie | Co robi |
|---|---|
| **Chorus look** | Choreografia refrenów (8 do wyboru) albo **Auto** (z piosenki). |
| **Laser colours** | **Rainbow in the final chorus only** (domyślnie), **Always rainbow**, **Several palette colours**, **One colour**. |
| **Overall intensity** | Jasność całości. |
| **Movement intensity** | Szybkość ruchu. |
| **Transition smoothness** | Jak płynne są przejścia między częściami. |
| **Fixture variation** | Jak bardzo zmieniają się kształty z frazy na frazę. |
| **Major effects at once** | Ile dużych efektów z choreografii może iść naraz. |
| **Confidence needed for major effects** | Jak pewna musi być część utworu, żeby dostała ogień, konfetti, stroby. |
| **Ignore predictions below** | Próg, poniżej którego wykrycia są pomijane. |
| **Blackout before a drop** | Ściemnienie tuż przed dropem. |
| **Flash accents** | Krótkie błyski na akcentach. |
| **Follow the notes, voice and stops** | W spokojnych częściach światła grają nuta po nucie, a przy pauzie gasną. |
| **Blink faster when the music speeds up** | Szybsze miganie w buildach i przejściach perkusji. |
| **Colourful quiet parts** | Błękity i fiolety w spokojnych częściach. |
| **Check the show and repair weak spots after generating** | Automatyczna kontrola po ułożeniu. |
| **Which fixtures answer to the music** | Które lampy reagują na stopę, bas, werbel, hi-hat, wokal, melodię, energię, pianino, syntezator, długie dźwięki, melodię prowadzącą, gitarę, smyczki. |

### Effects
Czego program może używać. Wyłączony efekt znika z pokazu, razem z Twoimi zdarzeniami tego typu.

| Pole | Co to jest |
|---|---|
| Smoke | Dym sceniczny. |
| Floor fog | Gęsta mgła przy podłodze w wybranych momentach. |
| CO2 jets | Strzały CO2. |
| Flames and stage fire | Dysze na parkiecie i ogień sceniczny (jets, columns, rings, finale). |
| Spark fountains | Fontanny iskier. |
| Confetti | Armaty konfetti (kolorowe płatki). |
| Strobe lamps | Lampy stroboskopowe pod sufitem. |
| Full-screen strobe | Cała sala i ekran gracza migają razem (kilka razy na piosenkę). |
| Blinders | Mocne lampy na widownię. |
| Lasers | Lasery. |
| Mirror ball | Kula lustrzana. **Let the show deploy the mirror ball by itself** pozwala programowi samemu ją wysuwać. |

Ramka **Strobe** (dla lamp stroboskopowych): **Flashes per second** (1–3), **Seconds**, **Intensity**, **Lights**.

### Colours
- **New palette**, **Edit**, **Delete** (tylko własne palety).
- Sześć kwadratów: kliknij, żeby zmienić kolor. Wbudowana paleta jest najpierw kopiowana jako „(mine)”.
- **Change colours from part to part**: zwrotki, buildy i spokojne części biorą inne palety niż refren.
- Listy **Verses, Build-ups, Choruses and drops, Breakdowns and bridges, Intro and outro**: paleta dla rodzaju części.
- Na dole stały kolor dla wybranej grupy lamp (**×** przywraca paletę).

### Music
Poprawki, gdy program źle policzył rytm. Modele nie liczą się od nowa, więc trwa to sekundy.

| Element | Kiedy użyć |
|---|---|
| **BPM** | Wpisz właściwe tempo. |
| **Half time** / **Double time** | Tempo wyszło dwa razy za szybkie albo za wolne. |
| **First beat here** | Ustaw kursor na pierwszym uderzeniu i kliknij. |
| **Bar starts here** | Ustaw kursor na „raz” taktu i kliknij. |
| **Beats −10 ms / +10 ms** | Światła odrobinę za późno lub za wcześnie. |
| **Time signature** | 4/4 albo 3/4. |
| **Undo corrections** | Cofa poprawki. |
| Suwaki **detection** | Czułość wykrywania perkusji, basu, wokalu, melodii, części utworu, buildów i dropów. |

### Analysis
Co program usłyszał: tempo, tonacja, instrumenty, akordy i aranżacja. Lista **Uncertain predictions**: dwuklik, żeby
posłuchać niepewnego miejsca. **Export Musical Map** zapisuje analizę, **Compare with another map** porównuje dwie.

### Performance
| Ustawienie | Znaczenie |
|---|---|
| **Run models on** | Automatycznie, CPU albo GPU. |
| **Instrument analysis** | **Fast** (szybko), **Balanced** (domyślnie), **Detailed** (dokładniej, wolniej). |
| **Source separation** | Rozdzielanie wokalu, pianina, perkusji i basu. Wyłączenie mocno pogarsza wyniki. |
| **Low memory mode** | Dla komputerów z małą ilością RAM, wolniej. |

Ustawienia z tej zakładki działają od następnej otwartej piosenki.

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

## Skróty klawiszowe
| Klawisz | Działanie |
|---|---|
| Spacja | odtwórz / pauza |
| Ctrl+O | otwórz piosenkę |
| Ctrl+S | zapisz projekt |
| Ctrl+E | eksportuj preset |
| Ctrl+C / Ctrl+V | kopiuj / wklej zdarzenia |
| Delete | usuń zdarzenia |
| Ctrl+Z | cofnij |
| Esc | przerwij analizę / zamknij kartę |
| F1 | pomoc |

(Na macOS zamiast Ctrl zwykle Cmd.)

## Efekty: co kiedy się dzieje
| Efekt | Kiedy |
|---|---|
| Ogień przez cały refren | Ostatni refren i co drugi przed nim: co dwa takty inny układ dysz albo ogień sceniczny. Pozostałe refreny mają tylko uderzenie na wejściu, zwrotki nie mają ognia. |
| Konfetti | Wejście ostatniego refrenu, drugi strzał w jego trakcie i pierwszy duży refren. |
| Fontanny iskier | Refreny bez długiego ognia. |
| Strob na cały ekran | Najwyżej 3 razy na piosenkę, co najmniej 30 s odstępu (w grze minimum 8 s), około 2 s, w rytmie, najwyżej 3 błyski na sekundę. |
| Mgła na podłodze | Intro, breakdown, bridge i ostatni refren. |
| Kula lustrzana | Breakdown i bridge (a gdy ich nie ma, najdłuższa zwrotka). |
| Lasery | W spokojnych częściach płynne kształty (liquid, circle, wave), w refrenach wiele kształtów i kilka kolorów palety. Tęcza tylko w finałowym refrenie. |
| Płytki na parkiecie | Poza spokojnymi częściami uderzają pełną mocą. |

**Uwaga:** migające światła mogą wywołać napad padaczkowy. Limit 3 błysków na sekundę zmniejsza ryzyko, ale go nie
usuwa. Uprzedź gości. W grze każdy może włączyć **Reduce Flash** (wtedy strob na cały ekran się nie pojawia).

## W grze
1. W programie: **Export preset** → **Copy for the game**.
2. W grze: panel **Control** → **Music sync** (dla ról z dostępem do świateł).
3. Wklej w pole, **Validate**, potem **Import preset**.
4. Opcjonalnie **▶ Preview**: widzisz tylko Ty.
5. Przygotuj tę samą piosenkę w swoim odtwarzaczu i naciśnij **▶ Play** w grze w tym samym momencie. Gra steruje tylko
   światłami, muzyki nie odtwarza. Pod spodem są **Pause, Resume, Stop, Restart**; klik w pasek przeskakuje w czasie.
6. **Save to 1–3** zapisuje preset na później, **Load** go wczytuje.

Ręcznie, bez presetu, w grze są też przyciski **Rainbow lasers** i **Screen strobe (2 s)**.



## Gdy coś nie pasuje
| Problem | Co zrobić |
|---|---|
| Bridge lub zwrotka rozpoznane jako refren | **Sections** → zmień **Type**. Pokaz przebuduje się sam. |
| Światła nie trafiają w rytm | **Music**: **First beat here**, **Half/Double time**, **Beats ±10 ms**. |
| Brak ognia i konfetti | Sprawdź, czy w **Sections** jest chorus/drop z wysoką pewnością (albo ustaw go sam) i czy efekt jest włączony w **Effects**. |
| Za dużo wszystkiego | **Density: Minimal**, **Energy: Relaxed**, odznacz momenty w **Special effects**. |
| Bez strobów | **Remove strobes** na karcie po analizie albo odznacz **Strobe lamps** i **Full-screen strobe**. |
| Nie widać dołu okna | Zmaksymalizuj okno i przeciągnij poziomy podział między podglądem a osią czasu. |
| Projekt ze starszej wersji | Ma stare ustawienia efektów. Żeby dostać nowości, otwórz piosenkę przez **Open track** (to szybkie, wyniki są w pamięci podręcznej). |

## Co program rozpoznaje, a czego nie
| Element | Sposób | Zaufanie |
|---|---|---|
| Uderzenia, takty | Beat This! | dobre; sprawdź na słuch |
| Wokal, pianino, bas, perkusja | rozdzielanie Spleeter, pomocniczo musicnn | dość dobre |
| Stopa, werbel, hi-hat | analiza sygnału na ścieżce perkusji | przybliżone |
| Syntezator, gitara, smyczki, tło | musicnn | słabe do średniego |
| Akordy, tonacja | wzorce chroma | zgrubne |
| Części utworu (w tym pre-chorus i bridge) | reguły, **nie** model AI: energia, rytm, wokal, powtarzalność melodii | średnie; bywa błędne, zwłaszcza w hip-hopie |
| Pianino elektryczne, chórki | **nierozpoznawane** | |

Więcej o pomiarach: `docs/VALIDATION.md`. Format presetu: `docs/PRESET_FORMAT.md`.

## Ostrzeżenie dla gości (kopia miejsca)
Cooker Room sam pokazuje ostrzeżenie (`CookerRoomUI`). W kopii miejsca bez niego dodaj LocalScript `CookerRoomWarning`
w StarterPlayer > StarterPlayerScripts i wklej `roblox/CookerRoomWarning.client.lua`. Nie używaj obu naraz.

## Wersja przez przeglądarkę
Ten sam program w przeglądarce, na serwerze zespołu: instrukcja w [deploy/README.md](deploy/README.md).
Różnice względem programu na komputer: utwór jest wysyłany na serwer i znika z niego najpóźniej po godzinie, zapis
projektu to pobranie pliku, **Studio Test** działa tylko w programie na komputer (przeglądarka nie odczyta dziennika Studio), analizowany jest jeden utwór naraz, a domyślny limit to 10 minut. Wymaga hasła zespołu.
Okno jest po polsku, angielsku i portugalsku (PL | EN | PT). Czekający widzą swoje miejsce w kolejce.
Strona klubu leży w [site/](site/README.md).

Na własnym komputerze (macOS i Linux):

    pip install -r cooker/web/requirements.txt && python setup_models.py
    COOKER_PASSWORD=dlugie-haslo python -m cooker.web          # potem http://127.0.0.1:8000

## Testy
    python -m unittest discover -s tests -t .
    python -m tests.evaluate
    python -m tests.real_arrangement FOLDER      # opis nagrań w pliku
    python -m tools.compare_shows map.json old.json new.json out
