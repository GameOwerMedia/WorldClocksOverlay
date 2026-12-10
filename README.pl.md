<p align="center">
  <img src="docs/screenshots/line-window.png" alt="World Clock Overlay: Tokio, Londyn i Nowy Jork na półprzezroczystym pasku" width="720">
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licencja: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="Windows" src="https://img.shields.io/badge/os-Windows-0078d4.svg">
  <img alt="Python 3.11 lub nowszy" src="https://img.shields.io/badge/python-%E2%89%A53.11-3776ab.svg">
  <img alt="PySide6" src="https://img.shields.io/badge/UI-PySide6-41cd52.svg">
  <img alt="Domyślnie bez sieci" src="https://img.shields.io/badge/network-off%20by%20default-brightgreen.svg">
</p>

**World Clock Overlay** to przezroczysty, bezramkowy pasek zegarów zawsze na wierzchu, przeznaczony dla Windows. Każde miasto może być na wspólnym pasku, w osobnym oknie albo wyłączone. Pozycje, rozmiary i lista miast zostają w pliku `config.json` obok programu.

Program ma się wyłożyć łagodnie. Uszkodzona albo ucięta konfiguracja jest naprawiana, okna zostają na podłączonym monitorze, a sieć jest używana tylko wtedy, gdy sam o to poprosisz.

> English: [README.md](README.md)

## Możliwości

- Jeden poziomy pasek, osobne okna albo oba naraz. Wyłączenie wszystkich miast jest zapamiętywane; ikona w zasobniku zostaje.
- Wyszukiwanie po 105 miastach. Pomija znaki diakrytyczne i typowe aliasy: `sao` znajduje São Paulo, a `warszawa` znajduje Warsaw.
- Przeciąganie, skalowanie kółkiem, zmiana rozmiaru z narożnika. Kolejność na pasku zmienisz uchwytem karty.
- Własna nazwa miasta, czas 12- lub 24-godzinny, sekundy, data, przesunięcie UTC, różnica względem czasu lokalnego, znacznik dnia i nocy oraz krótka informacja o zbliżającej się zmianie czasu.
- Motyw ciemny, jasny i własny, z przezroczystością i czcionką.
- Blokada pozycji oraz tryb click-through, dostępny tylko gdy jest ikona w zasobniku.
- Opcjonalne **Start with Windows**, jedna kopia programu oraz opcjonalny globalny skrót pokaż/ukryj w Windows (domyślnie `Ctrl+Alt+W`, wyłączony dopóki go nie włączysz).
- Eksport i import `config.json`. Opcjonalne sprawdzanie wersji, domyślnie wyłączone.
- Strefy czasowe w całości lokalnie: `zoneinfo` i dołączony pakiet `tzdata`.

<img src="docs/screenshots/floating-clock.png" alt="Osobne okno Warszawy z datą, przesunięciem UTC i różnicą względem czasu lokalnego" width="280">

## Instalacja

Windows oraz Python 3.11 lub nowszy. Do środowiska wirtualnego używany jest program `py`.

### Wydanie

Gdy na [stronie wydań](https://github.com/GameOwerMedia/WorldClocksOverlay/releases) pojawi się paczka, pobierz `WorldClockOverlay.exe` oraz `config.json` i trzymaj je w jednym folderze. Program czyta i zapisuje `config.json` obok pliku wykonywalnego. Python nie jest wtedy potrzebny.

### Ze źródeł

```bat
git clone https://github.com/GameOwerMedia/WorldClocksOverlay
cd WorldClocksOverlay
install.bat
```

`install.bat` tworzy `.venv`, instaluje PySide6, tzdata i PyInstaller oraz buduje jeden plik wykonywalny bez konsoli. Do pliku trafia `tzdata`, bo Windows nie ma systemowej bazy stref. Domyślny `config.json` jest kopiowany obok programu tylko wtedy, gdy tego pliku jeszcze nie ma:

```text
dist\WorldClockOverlay.exe
dist\config.json
```

Kolejna kompilacja nie nadpisuje istniejącego `dist\config.json`. Ze źródeł, bez budowania: `run_dev.bat` albo `python app.py`.

## Szybki start

1. Uruchom `dist\WorldClockOverlay.exe`. Dostarczona konfiguracja pokazuje Tokio, Londyn i Nowy Jork na pasku, w prawym dolnym rogu, dopóki go nie przesuniesz. Konfiguracja, która nie ma jeszcze żadnego `placement`, włącza miasto zgodne ze strefą systemu.
2. Kliknij zegar albo ikonę zasobnika prawym przyciskiem i wybierz **Add or remove clocks...**. Ustaw **Off**, **Line window** albo **Separate window**, potem **Apply**. Apply zamyka listę.
3. Przeciągnij zegary tam, gdzie mają zostać. Zapis dzieje się sam.
4. **Settings...** obejmuje motyw, przezroczystość, czcionkę, dodatkowy tekst, blokadę, click-through, skrót oraz import i eksport.
5. Opcjonalnie włącz **Start with Windows** w menu zasobnika.

## Sterowanie

| Wejście | Działanie |
|---|---|
| Lewy przycisk i przeciąganie | Przesuwa okno, o ile pozycja nie jest zablokowana |
| Kółko myszy | Skaluje, o ile pozycja nie jest zablokowana |
| Uchwyt w narożniku | Zmienia rozmiar, o ile pozycja nie jest zablokowana |
| Uchwyt karty (⋮⋮) na pasku | Przeciągnięcie w bok zmienia kolejność |
| Prawy przycisk | Menu |
| Klik ikony zasobnika | Pokazuje albo ukrywa wszystkie zegary |
| Prawy przycisk na ikonie | Pokaż, ukryj, miasta, ustawienia, click-through, blokada, autostart, wyjście |

Zamknięcie osobnego zegara wyłącza to miasto. Zamknięcie paska ukrywa go, gdy zasobnik jest dostępny. Gdy zasobnika nie ma, zamknięcie paska kończy program, żeby nie został proces bez wyjścia.

## Ustawienia

| Ustawienie | Domyślnie | Znaczenie |
|---|---|---|
| Motyw | ciemny (`black`) | `black` lub `dark`, `white` lub `light`, albo `custom` |
| Własne kolory | `#141414` / `#FFFFFF` | Tło i tekst motywu custom |
| Przezroczystość | `0.82` | Od 0.20 do 1 |
| Czcionka i rozmiary | Segoe UI, 11 i 20 | Rodzina oraz rozmiar nazwy i godziny |
| Zegar 24-godzinny | włączony | Wyłączenie daje zegar 12-godzinny z AM/PM, niezależnie od formatu regionu Windows |
| Sekundy | wyłączone | Bez sekund odświeżenie jest na kolejnej minucie, nie co sekundę |
| Data, UTC, różnica | wyłączone | Dodatkowa linia na karcie |
| Dzień i noc | wyłączone | Słońce albo księżyc przy nazwie, od 07:00 do 19:00 czasu tego miasta |
| Informacja o zmianie czasu | włączona | `DST 8 Mar`, gdy przesunięcie strefy zmieni się w ciągu 14 dni. Podpowiedź ma najbliższą zmianę w ciągu roku |
| Zawsze na wierzchu | włączone | Zwykła flaga okna. Zegary nie podnoszą się same po utracie aktywności |
| Blokada pozycji | wyłączona | Ignoruje przeciąganie, kółko i uchwyt rozmiaru |
| Click-through | wyłączone | Kliknięcia przechodzą przez zegary. Odmowa, gdy nie ma zasobnika |
| Globalny skrót | wyłączony, `Ctrl+Alt+W` | Tylko Windows. Wymaga Ctrl albo Alt. Rejestracja przez `RegisterHotKey`, bez haka klawiatury |
| Sprawdzanie nowej wersji | wyłączone | Jedno zapytanie do API wydań GitHub po starcie albo po **Check for updates now** |

## Jak to działa

1. **Konfiguracja.** `config.json` leży obok pliku wykonywalnego albo obok `app.py` przy starcie ze źródeł. Odczyt jest w UTF-8 i akceptuje BOM, który dopisuje Notatnik. Każde pole jest sprowadzane do bezpiecznego zakresu. Plik, który nie jest poprawnym JSON-em, trafia do `config.json.bad-<czas>` i jest zastępowany domyślnym. Zapis podmienia plik atomowo.
2. **Zegary.** Miasta na pasku dzielą jedno okno. Każde osobne miasto ma własne okno bez ramki. Jeden timer budzi się na kolejnej sekundzie albo, gdy sekundy są ukryte, na kolejnej minucie.
3. **Położenie.** Dopóki nie przeciągniesz okna, zostaje w prawym dolnym rogu ekranu, na którym leży. Osobne zegary układają się kaskadą wewnątrz tego ekranu i zawijają się, więc miasto z końca listy nie wyląduje poza monitorem. Zapisana pozycja, która nie trafia w żaden podłączony ekran, jest ściągana z powrotem. Odłączenie monitora uruchamia to samo dopasowanie raz, po krótkiej pauzie, a nie w pętli.
4. **Na wierzchu.** Okna ustawiają flagę always-on-top i nie wołają `raise()` po dezaktywacji, więc własne menu zostaje widoczne.
5. **Jedna kopia.** Drugie uruchomienie pokazuje komunikat i kończy się. Blokada to lokalne gniazdo, zwalniane przy wyjściu z procesu.
6. **Start z Windows.** Jedna wartość użytkownika, `WorldClockOverlay`, w `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, w 64-bitowym widoku rejestru. Nie jest zapisywana w `config.json`. `uninstall.bat` ją usuwa.
7. **Błędy.** Nieoczekiwany wyjątek trafia do `worldclocks.log` obok konfiguracji i do okna dialogowego. Wersja okienkowa nie ma konsoli, więc log jest miejscem, w które warto zajrzeć.

## Konfiguracja

Przed ręczną edycją zamknij program albo użyj **Reload config**. Wpis miasta, który nie jest obiektem, jest pomijany. Lista miast jest ograniczona do 1000 pozycji.

| Klucz | Domyślnie | Znaczenie |
|---|---|---|
| `window.opacity` | `0.82` | 0.2–1 |
| `window.always_on_top` | `true` | Zegary nad innymi oknami |
| `window.snap_bottom_right` | `true` | Róg ekranu, dopóki okna nie przesuniesz |
| `window.scale` | `1.0` | 0.6–2, także kółkiem myszy |
| `window.width`, `window.height` | `240`, `64` | Zapisany rozmiar paska. Plik w repozytorium ma szerszy pasek |
| `window.x`, `window.y` | `null` | Zapisana pozycja paska. `null` znaczy „jeszcze nie ustawiono” |
| `window.click_through` | `false` | Kliknięcia przechodzą przez zegary |
| `window.lock_position` | `false` | Bez przesuwania, skalowania i zmiany rozmiaru |
| `display.show_seconds` | `false` | Sekundy i odświeżanie co sekundę |
| `display.show_date` | `false` | Dzień i angielski skrót miesiąca, żeby szerokość była stała |
| `display.show_utc_offset` | `false` | Na przykład `UTC+5:45` |
| `display.show_difference` | `false` | Różnica względem lokalnego przesunięcia, na przykład `+9h` |
| `display.show_day_night` | `false` | Znacznik dnia albo nocy |
| `display.show_dst_notice` | `true` | Krótka informacja w ciągu 14 dni przed zmianą przesunięcia |
| `display.use_24h` | `true` | Zegar 24-godzinny |
| `display.font_family` | `"Segoe UI"` | Rodzina czcionek Qt |
| `display.font_size_city`, `display.font_size_time` | `11`, `20` | Rozmiary bazowe przed skalowaniem |
| `display.theme` | `"black"` | `black`, `dark`, `white`, `light` albo `custom` |
| `display.custom_background`, `display.custom_text` | `#141414`, `#FFFFFF` | `#RRGGBB` |
| `hotkey.enabled` | `false` | Rejestracja globalnego skrótu |
| `hotkey.sequence` | `"Ctrl+Alt+W"` | Ctrl i/lub Alt, opcjonalnie Shift, potem jedna litera albo cyfra |
| `updates.check` | `false` | Sprawdzenie wydań GitHub po starcie |
| `cities[]` | 105 miast | Jak niżej |

Każde miasto:

| Pole | Znaczenie |
|---|---|
| `label` | Nazwa, gdy `custom_label` jest puste |
| `custom_label` | Opcjonalna nazwa, do 40 znaków |
| `timezone` | Nazwa IANA, na przykład `Europe/Warsaw`. Nieznana nazwa pokazuje na karcie `TZ ERR` |
| `placement` | `off`, `line` albo `window` |
| `enabled` | Wynika z `placement`. Dla `off` jest `false` |
| `order` | Kolejność na liście i na pasku |
| `window.width`, `window.height`, `window.scale` | Zapisany rozmiar osobnego zegara |
| `window.x`, `window.y` | Zapisana pozycja. `null`, dopóki zegar nie został ustawiony |
| `window.snap_bottom_right` | Ten osobny zegar nadal jest przypięty do rogu |

Żeby dodać miasto spoza listy, dopisz obiekt z `label` i strefą IANA. Aliasy wyszukiwania są w programie, nie w tym pliku.

## Gdy coś nie działa

**Program nie startuje i nie ma konsoli.** Otwórz `worldclocks.log` obok pliku wykonywalnego. Uszkodzony `config.json` dostaje nazwę `config.json.bad-<czas>`, a w jego miejsce powstaje nowy plik. Miasta można skopiować z kopii.

**W pliku była niedorzeczna wartość** (`"scale": "abc"`, `"width": null`). To pole wraca do wartości domyślnej i program się uruchamia. Poprawione wartości zostaną zapisane przy następnym zapisie ustawień.

**Zegar otwierał się poza ekranem.** Osobne zegary były kiedyś przesuwane o indeks w pełnej liście miast. Teraz układają się kaskadą wewnątrz monitora. Jeśli zapisana współrzędna nadal jest zła, ustaw `x` i `y` tego miasta na `null` albo wybierz **Snap to bottom-right**.

**Uruchamiały się dwie kopie.** Drugi start pokazuje komunikat i kończy działanie. Po awarii ewentualna zaległa blokada jest czyszczona przy następnym starcie.

**Start z Windows nic nie robi.** Wartość to `WorldClockOverlay` w `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`. Start ze źródeł woli `pythonw.exe` obok `python.exe`, żeby przy logowaniu nie otwierała się konsola. `uninstall.bat` usuwa tę wartość.

**W zegary nie da się kliknąć.** Włączony jest click-through. Wyłącz go z menu zasobnika albo ustaw `window.click_through` na `false` przy zamkniętym programie. Opcji nie da się włączyć, gdy Windows nie zgłasza zasobnika.

**Skrót nic nie robi.** Jest wyłączony, dopóki go nie włączysz, działa tylko w Windows, a kombinacja może być już zajęta. Informacja trafia do logu, zegary dalej działają. Hak klawiatury niskiego poziomu nie jest instalowany.

**Godziny rozjeżdżają się po aktualizacji stref w Windows.** Plik wykonywalny ma własny `tzdata`. Zbuduj go ponownie albo, przy starcie ze źródeł, zrób `pip install -U tzdata`.

## Odinstalowanie

`uninstall.bat` usuwa wpis Start with Windows, `dist\WorldClockOverlay.exe`, katalog `build` PyInstallera i pliki spec. Zostawia `config.json` oraz `dist\config.json`. Te pliki usuń sam, gdy lista miast ma zniknąć.

## Budowanie

`build.bat` używa tej samej komendy PyInstaller co `install.bat`:

```bat
python -m PyInstaller --noconfirm --onefile --windowed --name WorldClockOverlay --add-data "config.json;." --collect-all tzdata app.py
```

`python app.py --self-test` wczytuje konfigurację i jedną strefę, po czym kończy pracę przed otwarciem okna. Tak CI sprawdza build na Windows.

## Pytania

**Czy potrzebuje internetu?** Nie. Jedyne opcjonalne połączenie to sprawdzenie wersji i pozostaje wyłączone, dopóki go nie włączysz albo nie naciśniesz **Check for updates now**. Przekierowania tego żądania są odrzucane, a limit czasu to kilka sekund.

**Czy startuje z Windows?** Tylko po włączeniu **Start with Windows**. To jeden wpis Run w `HKCU`. Program nie pisze do `HKLM` i nie zapisuje tej decyzji w `config.json`.

**Czy to rozszerzenie paska zadań?** Nie. Zegary są oknami. Nie wpinają się w Eksploratora.

**Co gdy nie ma zasobnika?** Zegary i tak działają. Wyjście jest w menu zegara. Click-through zostaje wyłączony, żeby okna nie stały się nieklikalne bez sposobu powrotu.

**Czy działa poza Windows?** `python app.py` to zwykły PySide6. Autostart, globalny skrót i pliki wsadowe są tylko dla Windows. Testy na Linuksie idą na pozaekranowej platformie Qt.

## Układ repozytorium

| Ścieżka | Rola |
|---|---|
| `app.py` | Wejście dla PyInstallera i plików wsadowych |
| `worldclocks/` | Konfiguracja, czas i wyszukiwanie, geometria, autostart, zasobnik i okna |
| `config.json` | Domyślna konfiguracja i lista miast |
| `requirements.txt` | Zależności uruchomieniowe |
| `requirements-dev.txt` | Zależności plus pytest, pytest-qt i ruff |
| `pyproject.toml` | Metadane pakietu, ruff i pytest |
| `install.bat`, `build.bat`, `run_dev.bat` | Instalacja, build i start ze źródeł |
| `uninstall.bat` | Usuwa build i wpis Run; zostawia konfigurację |
| `tests/` | Testy jednostkowe i testy Qt poza ekranem |
| `scripts/render_screenshots.py` | Ponowne narysowanie zrzutów w tej instrukcji |
| `.github/workflows/ci.yml` | Testy na Linuksie oraz lint, testy i próbny build PyInstaller na Windows |
| `CHANGELOG.md` | Historia wersji |
| `CONTRIBUTING.md` | Jak sprawdzić zmianę |
| `SECURITY.md` | Czego programowi wolno dotykać |

## Współpraca

Patrz [CONTRIBUTING.md](CONTRIBUTING.md). Luki zgłaszaj tak, jak opisuje [SECURITY.md](SECURITY.md), nie w publicznym zgłoszeniu.

## Licencja

[MIT](LICENSE)
