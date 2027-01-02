# Efekty i figury

[← README](../../README.pl.md) · **Polski** · [In English](../en/effects.md)

## Co kiedy się dzieje
| Efekt | Kiedy |
|---|---|
| Ogień przez cały refren | Ostatni refren i co drugi przed nim: co dwa takty inny układ dysz albo ogień sceniczny. Pozostałe refreny mają tylko uderzenie na wejściu, zwrotki nie mają ognia. |
| Konfetti | Wejście ostatniego refrenu, drugi strzał w jego trakcie i pierwszy duży refren. |
| Fontanny iskier | Refreny bez długiego ognia. |
| CO2 | Wejście refrenu i potem co osiem taktów, a poza tym pojedyncze strzały. |
| Dym | Prawie wszędzie po trochu, więcej w refrenach; dzięki niemu widać promienie. |
| Strob na cały ekran | Najwyżej 3 razy na piosenkę, co najmniej 30 s odstępu (w grze minimum 8 s), około 2 s, w rytmie, najwyżej 3 błyski na sekundę. |
| Mgła na podłodze | Intro, breakdown, bridge i ostatni refren. |
| Kula lustrzana | Breakdown i bridge (a gdy ich nie ma, najdłuższa zwrotka). |
| Lasery | W spokojnych częściach płynne kształty (liquid, circle, wave), w refrenach wiele kształtów i figury. Jeden lub dwa kolory naraz, tęcza tylko w finałowym refrenie (zmienisz to dla każdej części w [Sections](tabs.md#sections)). |
| Płytki na parkiecie | Poza spokojnymi częściami uderzają pełną mocą. |
| Zwrotki z małą liczbą uderzeń | Gdy podłoga jest spokojna, ruch pojawia się na suficie, ścianach lub grzałkach. Podłoga nigdy nie reaguje na wokal. |

**Uwaga:** migające światła mogą wywołać napad padaczkowy. Limit 3 błysków na sekundę zmniejsza ryzyko, ale go nie
usuwa. Uprzedź gości. W grze każdy może włączyć **Reduce Flash** (wtedy strob na cały ekran się nie pojawia).

## Figury
Program sam dodaje figury, gdy włączone jest **Design → Studio FX**. Żeby wybrać figurę samemu:

1. Kliknij na osi czasu aktywne zdarzenie **lasers** w refrenie. Jeśli ma wartość **off**, najpierw ustaw mu tryb lasera.
2. W **Inspector → Studio figure** wybierz figurę.
3. Żeby porównać, naciśnij **Pin A** przed zmianą i **View A** po niej.

Wyłączenie **Studio FX** zatrzymuje tylko dodawanie nowych. Zaimportowane zdarzenia i Twoje poprawki zostają.
Stare presety nie mają figur, a **Import preset** ich nie zmienia, więc po nowy pokaz zacznij od pliku audio.

| Efekt | Co zobaczysz i kiedy go użyć |
|---|---|
| **Wall** | Ściana promieni zmienia wysokość. Dobry wybór na narastanie przed refrenem. |
| **Vortex** | Wiązki obracają się wokół osi. Na długi refren spróbuj 8 uderzeń na obrót, boków ustawionych na **base** i tyłu na **wall**. |
| **Cage** | Wiązki z narożników zamykają przestrzeń nad parkietem. Sprawdza się przy wejściu mocnego basu. |
| **Punch** | Wachlarz szybko się otwiera co dwa uderzenia. **Cycle** zmienia długość ruchu, a impuls pozostaje co dwa uderzenia. |
| **Scissors** | Dwie płaszczyzny wiązek przecinają się jak nożyce. |
| **Ceiling** | Płaska tafla wiązek przesuwa się nad głowami. |
| **Helix** | Dwie spirale kręcą się w przeciwne strony. |
| **Bloom** | Skupiony snop otwiera się w szeroki wachlarz. |
| **Focus**, **Arch**, **Pendulum** | Głowice zbiegają się i rozchodzą, tworzą łuk lub kołyszą się jak wahadło. Wybierz zdarzenie **movement**. |
| **Ring**, **Runway** | Pierścień na parkiecie lub przesuwający się pas na parkiecie albo listwach podłogowych. Automatyczny akcent startuje od stopy i wymaga miejsca między wzorami. |
| **Heat**, **Reactor**, **Comet** | Fala na grzałkach lub głównym suficie LED, obrót światła na wentylatorze i smuga na tubach. W **pattern** wybierz jedną pasującą grupę. |
| **Inward Sweep**, **Stage Echo** | Boczne płomienie schodzą do środka lub przechodzą od sceny na boki. Wybierz **flame_burst → Setting**. Generator zastępuje wybrane sekwencje bez dokładania wystrzałów. |

## Ruch i kolor
- **Cycle** określa liczbę uderzeń na cykl od 2 do 64. Przy 120 BPM cykl 8 trwa 4 sekundy. **Direction** odwraca kierunek. **Spread** ustawia rozpiętość laserów, a **Lift** ich wysokość, od 0,5 do 1,4.
- **Blend** określa, ile uderzeń trwa przejście z jednej figury laserów w drugą, od 0,15 do 4.
- **Front**, **Side**, **Rear** i **Corners** sterują osobnymi grupami. **auto** dziedziczy figurę, **base** przywraca podstawowy wzór. Narożniki obsługują dodatkowo tylko **cage**.
- **Laser colours → Solo / duo, rainbow finale** ogranicza liczbę kolorów w zwykłych partiach. **One colour** pozwala lepiej ocenić ruch. Zmiana figury nie wymaga zmiany palety.
- W **pattern** czas przejścia określa **hold**, a odstęp kolejnych startów **step** lub zapisane trafienia **times**. Na początek ustaw oba czasy na 2 sekundy.

## Przykładowe pokazy
W [`Pokazy/`](../../Pokazy/) są gotowe pokazy (JSON, bez muzyki). `00-Laser-Lab` nie potrzebuje piosenki: po 8 sekund Wall,
Vortex, Cage, Punch, Scissors, Ceiling, Helix i Bloom, potem finał. Pozostałe wymagają tego samego nagrania z tym samym
początkiem. W **2 Die 4** około 0:22 zobaczysz Wall, a od 0:25,7 Vortex. Pokazy mogą zawierać intensywne błyski.
