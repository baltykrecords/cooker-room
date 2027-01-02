# Gdy coś nie pasuje

[← README](../../README.pl.md) · **Polski** · [In English](../en/help.md)

## Problemy
| Problem | Co zrobić |
|---|---|
| Bridge lub zwrotka rozpoznane jako refren | **Sections** → zmień **Type**. Pokaz przebuduje się sam. |
| Światła nie trafiają w rytm | **Music**: **First beat here**, **Half/Double time**, **Beats ±10 ms**. |
| Takty zaczynają się o uderzenie za wcześnie lub za późno | **Music**: **+1 beat** albo **−1 beat**. |
| Gra odrzuca preset | Miejsce ma stare skrypty: zobacz [W grze](game.md#czego-potrzebuje-klub). |
| Brak ognia i konfetti | Sprawdź, czy w **Sections** jest chorus/drop z wysoką pewnością (albo ustaw go sam) i czy efekt jest włączony w **Effects**. |
| Za dużo wszystkiego | **Density: Minimal**, **Energy: Relaxed**, odznacz momenty w **Special effects**. |
| Bez strobów | **Remove strobes** na karcie po analizie albo odznacz **Strobe lamps** i **Full-screen strobe**. |
| Bez tęczowych laserów | Odznacz **Rainbow lasers** w **Special effects** albo ustaw **Lasers** tej części w **Sections** na **One colour**. |
| Nie da się kliknąć efektu, bo zasłania go inny | Kliknij jeszcze raz w to samo miejsce albo wybierz go z przycisków na górze **Inspectora**. |
| Studio Test stoi na **Waiting for Studio** | Na stronie: włącz **Allow HTTP Requests**, wklej kod w widoku **Server** i zajrzyj do **Output** w Studio. [Szczegóły](game.md#studio-test). |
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

Więcej o pomiarach: [VALIDATION.md](../VALIDATION.md). Format presetu: [PRESET_FORMAT.md](../PRESET_FORMAT.md).
