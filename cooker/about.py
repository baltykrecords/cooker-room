"""Help, version history and a few words about the app, for the desktop window and for the web page.

Every text is (English, Polish, Brazilian Portuguese). The desktop app is in English; the page shows the language chosen
there. Names of buttons are written as they are in that language. A new version needs an entry here and in CHANGELOG."""
from . import __version__

WEB, DESKTOP = "web", "desktop"

# title, rows of (question or keys, answer[, only in WEB or DESKTOP])
HELP = [
    (("From a song to a show", "Od utworu do show", "Da música ao show"), [
        (("1. Open", "1. Otwórz", "1. Abra"),
         ("Open track, or drop a file on the window. Then wait for the card.",
          "Otwórz utwór albo upuść plik na okno. Potem poczekaj na kartę.",
          "Abrir música, ou solte um arquivo na janela. Depois espere o cartão.")),
        (("2. Check", "2. Sprawdź", "2. Confira"),
         ("Sections: fix a part with a wrong type first, because the whole show depends on them.",
          "Sekcje: najpierw popraw części ze złym rodzajem, bo od nich zależy całe show.",
          "Seções: corrija primeiro as partes com o tipo errado, pois o show inteiro depende delas.")),
        (("3. Watch and choose", "3. Obejrzyj i wybierz", "3. Assista e escolha"),
         ("Space plays. Untick in Special effects what you do not want.",
          "Spacja odtwarza. W Efektach specjalnych odznacz to, czego nie chcesz.",
          "Espaço toca. Em Efeitos especiais, desmarque o que não quiser.")),
        (("4. Send", "4. Wyślij", "4. Envie"),
         ("Export preset → Copy for the game. In the game: Control → Music sync → paste → Import preset.",
          "Eksportuj preset → Kopiuj do gry. W grze: Control → Music sync → wklej → Import preset.",
          "Exportar preset → Copiar para o jogo. No jogo: Control → Music sync → cole → Import preset.")),
        (("Save your work", "Zapisz swoją pracę", "Salve o seu trabalho"),
         ("Save project downloads a file, and Open project brings it back. Without it the show is lost when you close this tab or when the server is updated.",
          "Zapisz projekt pobiera plik, a Otwórz projekt go wczytuje. Bez tego show przepada, gdy zamkniesz tę kartę albo gdy serwer jest aktualizowany.",
          "Salvar projeto baixa um arquivo e Abrir projeto o carrega de volta. Sem isso, o show se perde quando você fecha esta aba ou quando o servidor é atualizado."), WEB),
        (("Save your work", "Zapisz swoją pracę", "Salve o seu trabalho"),
         ("Save project keeps the analysis, the show and your changes in a file. Open project brings it back.",
          "Zapisz projekt zapisuje w pliku analizę, show i twoje zmiany. Otwórz projekt je wczytuje.",
          "Salvar projeto guarda em um arquivo a análise, o show e as suas mudanças. Abrir projeto carrega tudo de volta."), DESKTOP),
    ]),
    (("Keys", "Skróty", "Atalhos"), [
        (("Space", "Spacja", "Espaço"), ("play or pause", "graj lub pauza", "tocar ou pausar")),
        (("Ctrl+O / S / E", "Ctrl+O / S / E", "Ctrl+O / S / E"),
         ("open track / save project / export preset", "otwórz utwór / zapisz projekt / eksportuj preset", "abrir música / salvar projeto / exportar preset")),
        (("Ctrl+C / V", "Ctrl+C / V", "Ctrl+C / V"), ("copy / paste events", "kopiuj / wklej zdarzenia", "copiar / colar eventos")),
        (("Del, Ctrl+Z", "Del, Ctrl+Z", "Del, Ctrl+Z"), ("delete events, undo", "usuń zdarzenia, cofnij", "apagar eventos, desfazer")),
        (("F11, Esc", "F11, Esc", "F11, Esc"),
         ("large preview, close a card or cancel the analysis", "duży podgląd, zamknij kartę lub anuluj analizę", "prévia grande, fechar um cartão ou cancelar a análise")),
    ]),
    (("Timeline", "Oś czasu", "Linha do tempo"), [
        (("Select", "Zaznaczanie", "Selecionar"),
         ("Click an event; Shift+click adds more. Drag to move them.",
          "Kliknij zdarzenie, z Shiftem kilka. Przeciągnij, żeby przesunąć.",
          "Clique em um evento; Shift+clique seleciona vários. Arraste para mover.")),
        (("Overlapping effects", "Nachodzące na siebie efekty", "Efeitos sobrepostos"),
         ("Click the same place again to take the next one, or pick it at the top of the Inspector.",
          "Kliknij jeszcze raz w to samo miejsce, żeby wziąć następny, albo wybierz go na górze Inspektora.",
          "Clique de novo no mesmo lugar para pegar o próximo, ou escolha-o no topo do Inspetor.")),
        (("Zoom and scroll", "Przybliżanie i przewijanie", "Zoom e rolagem"),
         ("Mouse wheel zooms, Shift+wheel scrolls.", "Kółko myszy przybliża, Shift+kółko przewija.", "A roda do mouse dá zoom, Shift+roda rola.")),
        (("Instrument bars", "Paski instrumentów", "Barras dos instrumentos"),
         ("Click one to see why it was detected, or to delete it when it is wrong.",
          "Kliknij pasek, żeby zobaczyć, dlaczego go wykryto, albo żeby usunąć błędny.",
          "Clique em uma para ver por que foi detectada, ou para apagá-la se estiver errada.")),
    ]),
    (("When something is off", "Gdy coś nie pasuje", "Quando algo está errado"), [
        (("Lights miss the rhythm", "Światła nie trafiają w rytm", "As luzes não seguem o ritmo"),
         ("Music: First beat here, Half time or Double time, −1 beat or +1 beat.",
          "Muzyka: Pierwsze uderzenie tutaj, Połowa tempa lub Podwójne tempo, −1 albo +1 uderzenie.",
          "Música: Primeira batida aqui, Metade ou Dobro do andamento, −1 ou +1 batida.")),
        (("No rainbow, please", "Bez tęczy", "Sem arco-íris"),
         ("Untick Rainbow lasers in Special effects, or choose One colour for that part in Sections.",
          "Odznacz Tęczowe lasery w Efektach specjalnych albo w Sekcjach wybierz dla tej części Jeden kolor.",
          "Desmarque Lasers arco-íris em Efeitos especiais, ou escolha Uma cor para essa parte em Seções.")),
        (("Colour of fire, strobes, confetti, mirror ball", "Kolor ognia, stroboskopów, konfetti, kuli", "Cor do fogo, estrobos, confete, globo"),
         ("For the whole show in Effects, for one moment in Special effects, for one event in the Inspector.",
          "Dla całego show w Efektach, dla jednego momentu w Efektach specjalnych, dla jednego zdarzenia w Inspektorze.",
          "Para o show inteiro em Efeitos, para um momento em Efeitos especiais, para um evento no Inspetor.")),
        (("Too much, or no strobes", "Za dużo albo bez stroboskopów", "Demais, ou sem estrobos"),
         ("Density: Minimal and Energy: Relaxed. Strobes are switched off in Effects.",
          "Gęstość: Minimalna i Energia: Spokojna. Stroboskopy wyłączysz w Efektach.",
          "Densidade: Mínima e Energia: Relaxada. Os estrobos são desligados em Efeitos.")),
        (("No fire or confetti", "Brak ognia lub konfetti", "Sem fogo ou confete"),
         ("They need a chorus or drop the app is sure of. Set the type yourself in Sections.",
          "Potrzebują refrenu lub dropu, którego program jest pewny. Ustaw rodzaj samemu w Sekcjach.",
          "Precisam de um refrão ou drop de que o app tenha certeza. Defina o tipo você mesmo em Seções.")),
        (("Studio Test keeps waiting", "Studio Test ciągle czeka", "O Studio Test fica esperando"),
         ("In Roblox Studio turn on Game Settings → Security → Allow HTTP Requests, start Play, switch to Server and paste the code from Copy Lua into the Command Bar.",
          "W Roblox Studio włącz Game Settings → Security → Allow HTTP Requests, uruchom Play, przełącz na Server i wklej kod z Kopiuj Lua w Command Bar.",
          "No Roblox Studio ative Game Settings → Security → Allow HTTP Requests, inicie o Play, mude para Server e cole o código de Copiar Lua na Command Bar."), WEB),
        (("Studio Test keeps waiting", "Studio Test ciągle czeka", "O Studio Test fica esperando"),
         ("In Roblox Studio start Play, switch to Server and paste the code from Copy Lua into the Command Bar. Windows only.",
          "W Roblox Studio uruchom Play, przełącz na Server i wklej kod z Kopiuj Lua w Command Bar. Tylko Windows.",
          "No Roblox Studio inicie o Play, mude para Server e cole o código de Copiar Lua na Command Bar. Só no Windows."), DESKTOP),
    ]),
]

# version, day, what changed. The newest first.
HISTORY = [
    ("0.5.2", "2027-01-02", [
        ("In the browser: a countdown before every update, so you can save your project in time",
         "Na stronie: odliczanie przed każdą aktualizacją, żeby zdążyć zapisać projekt",
         "No navegador: contagem regressiva antes de cada atualização, para dar tempo de salvar o projeto"),
        ("Work you did not save is saved as a file just before the update, and the page comes back by itself",
         "Niezapisana praca sama zapisuje się do pliku tuż przed aktualizacją, a strona sama wraca",
         "O trabalho não salvo é salvo em um arquivo pouco antes da atualização, e a página volta sozinha"),
    ]),
    ("0.5.1", "2027-01-02", [
        ("One window with help, the version history and information about the app",
         "Jedno okno z pomocą, historią wersji i informacjami o aplikacji",
         "Uma só janela com ajuda, histórico de versões e informações sobre o app"),
        ("Help and the tutorial describe what the last versions added",
         "Pomoc i samouczek opisują to, co doszło w ostatnich wersjach",
         "A ajuda e o tutorial explicam o que as últimas versões trouxeram"),
    ]),
    ("0.5.0", "2027-01-02", [
        ("Fire, strobes and the mirror ball can have a colour of their own: in the whole show, one moment or one event",
         "Ogień, stroboskopy i kula mogą mieć własny kolor: w całym show, w jednym momencie albo w jednym zdarzeniu",
         "Fogo, estrobos e globo espelhado podem ter cor própria: no show inteiro, em um momento ou em um evento"),
        ("Rainbow lasers can be switched off, and every part of the song can have its own laser colours",
         "Tęczowe lasery można wyłączyć, a każda część utworu może mieć własne kolory laserów",
         "Os lasers arco-íris podem ser desligados, e cada parte da música pode ter suas próprias cores de laser"),
        ("Overlapping effects lie in rows on the timeline and are easy to click",
         "Nachodzące na siebie efekty leżą na osi czasu w rzędach i łatwo je kliknąć",
         "Efeitos sobrepostos ficam em linhas na linha do tempo e são fáceis de clicar"),
    ]),
    ("0.4.1", "2027-01-01", [
        ("Studio Test in the browser: the song starts together with Music sync in Roblox Studio",
         "Studio Test w przeglądarce: utwór rusza razem z Music sync w Roblox Studio",
         "Studio Test no navegador: a música começa junto com o Music sync no Roblox Studio"),
        ("The buttons that split and merge parts of the song are over the table",
         "Przyciski do dzielenia i łączenia części utworu są nad tabelą",
         "Os botões para dividir e juntar partes da música ficam acima da tabela"),
    ]),
    ("0.4.0", "2027-01-01", [
        ("Four new laser figures: Scissors, Ceiling, Helix and Bloom",
         "Cztery nowe figury laserów: Scissors, Ceiling, Helix i Bloom",
         "Quatro novas figuras de laser: Scissors, Ceiling, Helix e Bloom"),
        ("The start of a bar is found better and can be moved by one beat",
         "Początek taktu jest lepiej wykrywany i można go przesunąć o jedno uderzenie",
         "O início do compasso é encontrado melhor e pode ser movido em uma batida"),
        ("Calm verses have more movement",
         "Spokojne zwrotki mają więcej ruchu",
         "Versos calmos têm mais movimento"),
        ("New numbering: until the club opens, versions start with 0 (3.9 became 0.3.9)",
         "Nowa numeracja: do otwarcia klubu wersje zaczynają się od 0 (3.9 to teraz 0.3.9)",
         "Nova numeração: até o clube abrir, as versões começam com 0 (a 3.9 virou 0.3.9)"),
    ]),
    ("0.3.9.1", "2026-12-31", [
        ("Volume slider and confetti in one colour", "Suwak głośności i konfetti w jednym kolorze", "Controle de volume e confete de uma só cor"),
        ("The look of the club's intro", "Wygląd jak w intro klubu", "Visual igual ao da intro do clube"),
    ]),
    ("0.3.9", "2026-12-31", [
        ("Figures for lasers, moving heads and accents", "Figury laserów, ruchomych głów i akcentów", "Figuras para lasers, moving heads e acentos"),
        ("Comparing the show with a remembered version, and a large preview",
         "Porównanie show z zapamiętaną wersją i duży podgląd",
         "Comparação do show com uma versão guardada e prévia grande"),
        ("The lights follow songs that change tempo", "Światła nadążają za utworami, które zmieniają tempo", "As luzes acompanham músicas que mudam de andamento"),
    ]),
    ("0.3.7", "2026-12-31", [
        ("The first version in the browser: Polish, English and Portuguese, with a queue",
         "Pierwsza wersja w przeglądarce: po polsku, angielsku i portugalsku, z kolejką",
         "A primeira versão no navegador: em polonês, inglês e português, com fila"),
        ("The pre-chorus is recognised", "Rozpoznawanie pre-chorusu", "O pré-refrão é reconhecido"),
    ]),
    ("0.3.6", "2026-12-31", [
        ("Big moments: fire through a chorus, confetti, sparks, full-screen strobe and fog, each with a tick",
         "Duże momenty: ogień przez cały refren, konfetti, iskry, stroboskop całego ekranu i mgła, każdy do odznaczenia",
         "Grandes momentos: fogo no refrão inteiro, confete, faíscas, estrobo de tela cheia e névoa, cada um com sua caixa"),
        ("Tutorial, and recognition of the bridge", "Samouczek i rozpoznawanie bridge'a", "Tutorial e reconhecimento da ponte"),
    ]),
    ("0.3.5", "2026-12-30", [
        ("Eight chorus choreographies and colours chosen for the song",
         "Osiem choreografii refrenu i kolory dobierane do utworu",
         "Oito coreografias de refrão e cores escolhidas para a música"),
    ]),
    ("0.3.4", "2026-12-30", [
        ("Blinking that speeds up with the music, your own palettes, macOS and Linux",
         "Miganie przyspieszające razem z muzyką, własne palety, macOS i Linux",
         "Piscar que acelera com a música, paletas próprias, macOS e Linux"),
    ]),
    ("0.3.3", "2026-12-30", [
        ("The lights follow notes, sung syllables, the bass and pauses",
         "Światła idą za nutami, śpiewanymi sylabami, basem i pauzami",
         "As luzes seguem notas, sílabas cantadas, o baixo e as pausas"),
    ]),
    ("0.3.2", "2026-12-29", [
        ("The oldest version we keep a description of: finding beats, instruments, chords and parts of the song, editing on a timeline, checking and repairing the show, export to the game",
         "Najstarsza wersja, której opis mamy: wykrywanie rytmu, instrumentów, akordów i części utworu, edycja na osi czasu, sprawdzanie i naprawianie show, eksport do gry",
         "A versão mais antiga de que temos a descrição: detecção de batidas, instrumentos, acordes e partes da música, edição na linha do tempo, verificação e reparo do show, exportação para o jogo"),
    ]),
]
FIRST_WEB = "0.3.7"  # older ones were only a program for a computer
BEFORE_WEB = (
    "Earlier: only a program for a computer. It already listened to songs, built the show and exported it to the game, but everyone had to install it.",
    "Wcześniej: tylko program na komputer. Już wtedy słuchał utworów, układał show i eksportował je do gry, ale każdy musiał go sobie zainstalować.",
    "Antes: só um programa para computador. Já ouvia as músicas, montava o show e o exportava para o jogo, mas cada pessoa precisava instalá-lo.")

ABOUT = [
    (("Give it a song and get a light show for Cooker Room, our club in Roblox. The app picks out the rhythm, the instruments and the parts of the song, and builds lights, lasers, fire and special effects around them. You can change everything and then move the show to the game.",
      "Wrzucasz utwór i dostajesz gotowe show świetlne do Cooker Roomu, naszego klubu w Robloxie. Aplikacja wychwytuje rytm, instrumenty i części utworu, a potem układa do nich światła, lasery, ogień i efekty specjalne. Wszystko możesz zmienić po swojemu, a na koniec przenieść do gry.",
      "Você envia uma música e recebe um show de luzes pronto para o Cooker Room, o nosso clube no Roblox. O app identifica o ritmo, os instrumentos e as partes da música e monta luzes, lasers, fogo e efeitos especiais em torno deles. Você pode mudar tudo e depois levar o show para o jogo."),),
    (("At first it was only a program for a computer. Now it works in the browser, too, and a project saved in one opens in the other.",
      "Na początku był to tylko program na komputer. Dziś działa też w przeglądarce, a projekt zapisany w jednej wersji otworzysz w drugiej.",
      "No começo era só um programa para computador. Hoje também funciona no navegador, e um projeto salvo em uma versão abre na outra."),),
    (("We need your music only for the analysis. It disappears from our server within an hour, or as soon as you open another track.",
      "Twojej muzyki potrzebujemy tylko do analizy. Znika z naszego serwera najpóźniej po godzinie albo od razu, gdy otworzysz inny utwór.",
      "Precisamos da sua música só para a análise. Ela some do nosso servidor em até uma hora, ou assim que você abre outra música."), WEB),
    (("Your music stays on this computer. Nothing is uploaded.",
      "Twoja muzyka zostaje na tym komputerze. Nic nie jest wysyłane.",
      "A sua música fica neste computador. Nada é enviado."), DESKTOP),
    (("Shows contain flashing light, which can trigger epileptic seizures. There are never more than 3 flashes a second, but that does not make them safe for everyone, so warn your guests.",
      "W show jest migające światło, które może wywołać napad padaczkowy. Błysków nigdy nie ma więcej niż 3 na sekundę, ale to nie znaczy, że są bezpieczne dla każdego, więc uprzedź gości.",
      "Os shows têm luz piscante, que pode provocar crises epilépticas. Nunca há mais de 3 flashes por segundo, mas isso não os torna seguros para todos, então avise os convidados."),),
    (("Machine learning models are used to create the shows. Artificial intelligence was also used in making the app itself.",
      "Do tworzenia show wykorzystywane są modele uczenia maszynowego. Przy tworzeniu samej aplikacji również korzystaliśmy ze sztucznej inteligencji.",
      "Modelos de aprendizado de máquina são usados para criar os shows. A inteligência artificial também foi usada na criação do próprio app."),),
    (("The app is made by Bałtyk Records, which holds the copyright to it.",
      "Twórcą aplikacji i właścicielem praw autorskich jest Bałtyk Records.",
      "O app é feito pela Bałtyk Records, que detém os direitos autorais sobre ele."),),
]


def content(where):
    """Everything for one of the two apps, ready to be sent as JSON or shown."""
    here = lambda row, n: len(row) == n or row[n] == where
    return {
        "version": __version__, "first_web": FIRST_WEB, "before_web": BEFORE_WEB,
        "help": [{"title": title, "rows": [row[:2] for row in rows if here(row, 2)]} for title, rows in HELP],
        "history": [{"version": v, "date": day, "items": items} for v, day, items in HISTORY],
        "about": [row[0] for row in ABOUT if here(row, 1)],
    }
