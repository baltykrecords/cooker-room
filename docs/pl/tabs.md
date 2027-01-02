# Zakładki (prawa strona)

[← README](../../README.pl.md) · **Polski** · [In English](../en/tabs.md)

[Inspector](#inspector) · [Sections](#sections) · [Special effects](#special-effects) · [Layers](#layers) · [Show quality](#show-quality) · [Design](#design) · [Effects](#effects) · [Colours](#colours) · [Music](#music) · [Analysis](#analysis) · [Performance](#performance)

## Inspector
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
| Studio figure | lasers, movement, pattern | Jedna z [figur](effects.md#figury); **base** zostawia zwykły wzór. Dla laserów ustawionych na **off** jej nie ma. |
| Direction, Cycle (beats) | zdarzenia z figurą | Kierunek ruchu; 2–64 uderzenia na cykl. |
| Spread, Lift, Blend (beats) | lasery z figurą | Szerokość, wysokość i ile uderzeń trwa zmiana figury. |
| Front, Side, Rear, Corners | lasery z figurą | Inna figura dla części laserów. |
| Paper colour | confetti | Jeden kolor dla tego wystrzału. |
| Fire, Strobe, Mirror ball colour | flame_burst, fire, strobe, screen_strobe, mirrorball | Własny kolor tego zdarzenia; **Usual colour** go cofa. |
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

## Sections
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
| Lasers | Kolory laserów w tej części: **Auto** idzie za **Design → Laser colours**. Próbka obok pokazuje, co lasery naprawdę robią, więc tęczę od razu widać; **One colour** ją wyłącza. |

Przyciski nad tabelą: **Split at cursor** / **New at cursor** (dzieli w miejscu kursora), **Merge with next** (łączy z następną),
**Duplicate** (kopiuje światła tej części na następną), **Delete**, **Regenerate selected** (układa od nowa tylko
zaznaczone części, także kasując w nich Twoje zmiany).

**Kiedy „chorus” ma znaczenie:** ogień, konfetti, iskry i strob na cały ekran trafiają tylko do części typu chorus/drop,
których program jest pewny (domyślnie od 60%) albo które ustawiłeś sam.

## Special effects
Lista „dużych momentów”, które program proponuje dla tej piosenki: czas, efekt i dlaczego tu.

- Ptaszek przy czasie włącza lub wyłącza dany moment (pokaz od razu się przebudowuje).
- Dwuklik na wierszu albo **▶ Watch selected**: odtwarza od 3 sekund przed momentem.
- **Colour** pokazuje, jak efekt wygląda. Przy ogniu, konfetti, strobie na cały ekran i kuli kliknij próbkę, żeby wybrać inny kolor dla tego momentu; **×** przywraca zwykły.
- **Rainbow lasers** to moment, w którym ostatni refren zaczyna się i kończy we wszystkich kolorach. Odznacz, a zostaną zwykłe kolory.
- **Use all** / **Use none**: zaznacza lub odznacza wszystkie propozycje.
- Pozycja wyszarzona: ten rodzaj efektu jest wyłączony w zakładce **Effects**.

Ta lista dotyczy dużych momentów. Zwykłe akcenty (np. pojedynczy płomień na wejściu refrenu albo dodatkowy strzał CO2) są częścią pokazu;
żeby pozbyć się ich całkiem, wyłącz dany efekt w **Effects**.

## Layers
Po wierszu na instrument. **Show**: pokazuje pasek na osi czasu. **Use**: czy instrument wpływa na światła.
**Add segment at cursor**: dopisz instrument, którego program nie usłyszał.

## Show quality
- **Evaluate show**: liczy m.in. średnią liczbę zapalonych grup, kontrast, najdłuższy odcinek bez zmian, puste sekundy
  i o ile jaśniejszy jest refren od tego przed nim. Wykres pokazuje, które grupy świecą w czasie (klik = skok).
- Liczy też lasery, które zmieniają się za szybko albo urywają w połowie cyklu.
- **Repair weak spots**: naprawia puste i zbyt długie jednakowe fragmenty.
- **New variation**: układa pokaz od nowa w innym wariancie (inne choreografie i kolory).

„Weak spot” na liście można kliknąć dwa razy, żeby do niego skoczyć. Dobry wynik nie znaczy, że pokaz jest ładny. Obejrzyj go.

## Design
| Ustawienie | Co robi |
|---|---|
| **Chorus look** | Choreografia refrenów (8 do wyboru) albo **Auto** (z piosenki). |
| **Laser colours** | **Solo / duo, rainbow finale** (domyślnie: jeden lub dwa kolory, tęcza w finałowym refrenie), **Always rainbow**, **Several palette colours**, **One colour**. |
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
| **Studio FX** | Dodaje [figury](effects.md#figury) w wybranych momentach. Przy **Density: Minimal** nie dodaje żadnych. |
| **Colourful quiet parts** | Błękity i fiolety w spokojnych częściach. |
| **Check the show and repair weak spots after generating** | Automatyczna kontrola po ułożeniu. |
| **Which fixtures answer to the music** | Które lampy reagują na stopę, bas, werbel, hi-hat, wokal, melodię, energię, pianino, syntezator, długie dźwięki, melodię prowadzącą, gitarę, smyczki. |

## Effects
Czego program może używać. Wyłączony efekt znika z pokazu, razem z Twoimi zdarzeniami tego typu.

| Pole | Co to jest |
|---|---|
| Smoke | Dym sceniczny. |
| Floor fog | Gęsta mgła przy podłodze w wybranych momentach. |
| CO2 jets | Strzały CO2. |
| Flames and stage fire | Dysze na parkiecie i ogień sceniczny (jets, columns, rings, finale). **Fire colour**: kolor ognia. |
| Spark fountains | Fontanny iskier. |
| Confetti | Armaty konfetti. **Confetti colour**: wiele kolorów, główny kolor piosenki albo jeden wybrany. |
| Strobe lamps | Lampy stroboskopowe pod sufitem. **Strobe colour** dotyczy też strobu na cały ekran. |
| Full-screen strobe | Cała sala i ekran gracza migają razem (kilka razy na piosenkę). |
| Blinders | Mocne lampy na widownię. |
| Lasers | Lasery. |
| Mirror ball | Kula lustrzana. **Mirror ball colour**: kolor refleksów. **Let the show deploy the mirror ball by itself** pozwala programowi samemu ją wysuwać. |

Ogień, stroby i kula mają **Usual colour** (zwykły kolor), dopóki nie wybierzesz głównego koloru piosenki albo własnego. Na stronie
wybór jest obok zaznaczenia, w programie na komputer pod listą. Błyski nigdy nie są czerwone: czerwień zmienia się w ciepłą biel.
Włączenie strobów wymaga potwierdzenia.

Ramka **Strobe** (dla lamp stroboskopowych): **Flashes per second** (1–3), **Seconds**, **Intensity**, **Lights**.

## Colours
- **New palette**, **Edit**, **Delete** (tylko własne palety).
- Sześć kwadratów: kliknij, żeby zmienić kolor. Wbudowana paleta jest najpierw kopiowana jako „(mine)”.
- **Change colours from part to part**: zwrotki, buildy i spokojne części biorą inne palety niż refren.
- Listy **Verses, Build-ups and pre-choruses, Choruses and drops, Breakdowns and bridges, Intro and outro**: paleta dla rodzaju części.
- Na dole stały kolor dla wybranej grupy lamp (**×** przywraca paletę).

## Music
Poprawki, gdy program źle policzył rytm. Modele nie liczą się od nowa, więc trwa to sekundy.

| Element | Kiedy użyć |
|---|---|
| **BPM** | Wpisz właściwe tempo. |
| **Half time** / **Double time** | Tempo wyszło dwa razy za szybkie albo za wolne. |
| **First beat here** | Ustaw kursor na pierwszym uderzeniu i kliknij. |
| **Bar starts here** | Ustaw kursor na „raz” taktu i kliknij. |
| **−1 beat / +1 beat** | Takty zaczynają się o uderzenie za późno lub za wcześnie. Dźwięk i uderzenia zostają na miejscu; **Bar starts here** zeruje przesunięcie. |
| **Beats −10 ms / +10 ms** | Światła odrobinę za późno lub za wcześnie. |
| **Time signature** | 4/4 albo 3/4. |
| **Undo corrections** | Cofa poprawki. |
| Suwaki **detection** | Jak łatwo program uznaje to, co usłyszał: perkusję, bas, wokal, melodię, części utworu, buildy i dropy. Podnieś, gdy czegoś nie łapie; obniż, gdy słyszy za dużo. |

## Analysis
Co program usłyszał: tempo, tonacja, instrumenty, akordy i aranżacja. Lista **Uncertain predictions**: dwuklik, żeby
posłuchać niepewnego miejsca. **Export Musical Map** zapisuje analizę, **Compare with another map** porównuje dwie.

## Performance
| Ustawienie | Znaczenie |
|---|---|
| **Run models on** | Automatycznie, CPU albo GPU. |
| **Instrument analysis** | **Fast** (szybko), **Balanced** (domyślnie), **Detailed** (dokładniej, wolniej). |
| **Source separation** | Rozdzielanie wokalu, pianina, perkusji i basu. Wyłączenie mocno pogarsza wyniki. |
| **Low memory mode** | Dla komputerów z małą ilością RAM, wolniej. |

Ustawienia z tej zakładki działają od następnej otwartej piosenki.
