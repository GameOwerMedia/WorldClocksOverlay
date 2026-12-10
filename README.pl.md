<p align="center">
  <img src="assets/hero.svg" alt="Trzy karty zegara: Tokio 14:05, Londyn 05:05, Nowy Jork 00:05" width="720">
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licencja: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <a href="https://github.com/GameOwerMedia/WorldClocksOverlay/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/GameOwerMedia/WorldClocksOverlay/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.11 i 3.12" src="https://img.shields.io/badge/python-3.11%20%7C%203.12-3776ab.svg">
</p>

World Clock Overlay to bezramkowe, półprzezroczyste okno z czasem cywilnym w wybranych miastach.

English: [README.md](README.md).

## Streszczenie

Osoby pracujące w kilku strefach czasowych otwierają przeglądarkę, telefon albo kalendarz Windows. Ten program rysuje wybrane miasta na jednym pasku, w osobnych oknach albo w obu układach naraz i zapisuje ten wybór w pliku JSON obok pliku wykonywalnego. Godziny pochodzą z bazy IANA dołączonej do procesu. Okno zostaje nad innymi oknami zwykłą flagą systemową. Program nie łączy się z siecią, dopóki użytkownik nie włączy sprawdzenia wydania.

## Metoda

`app.py` uruchamia `worldclocks`. Jeden menedżer trzyma konfigurację, jeden timer, pasek, osobne okna miast i ikonę zasobnika. Widoczne miasto to karta. Timer czeka do następnej sekundy, gdy sekundy są włączone, a w przeciwnym razie do następnej minuty. Pozycje są zapisywane z krótkim opóźnieniem: plik tymczasowy w tym samym katalogu zastępuje `config.json`. Pozycja, która nie przecina żadnego podłączonego monitora, jest przenoszona na najbliższy. Osobne zegary układają się kaskadą wewnątrz tego monitora i zawijają, więc indeks miasta na pełnej liście nie wypycha go poza ekran.

<p align="center">
  <img src="assets/architecture.svg" alt="Schemat: app.py woła worldclocks, które czyta config.json i steruje zegarami, oknami, zasobnikiem, opcjonalnym kluczem Run i opcjonalnym sprawdzeniem wydania" width="720">
</p>

Rysunek 1. Składniki tego pakietu. Sprawdzenie wydania nie startuje, dopóki `updates.check` nie jest prawdziwe albo użytkownik nie naciśnie **Check for updates now**.

Zawsze na wierzchu to `WindowStaysOnTopHint`. Okna nie wołają `raise()` po utracie aktywności, bo zasłaniało to ich własne menu. **Start with Windows** zapisuje jedną wartość `REG_SZ`, `WorldClockOverlay`, w `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, w 64-bitowym widoku rejestru. Globalny skrót, domyślnie wyłączony, używa `RegisterHotKey` i wymaga Ctrl albo Alt. Hak klawiatury niskiego poziomu nie jest instalowany.

## Użycie

Do startu ze źródeł potrzebny jest Windows albo inny system z Qt oraz Python 3.11 lub 3.12. Ciągła integracja uruchamia zestaw na obu wersjach. Patrz [Ocena](#ocena).

### Instalacja z kopii repozytorium

```bat
git clone https://github.com/GameOwerMedia/WorldClocksOverlay
cd WorldClocksOverlay
install.bat
```

`install.bat` tworzy `.venv`, instaluje wersje z `requirements.txt`, instaluje PyInstaller 6.22.3 i buduje jeden plik wykonywalny bez konsoli. Build dołącza pakiet `tzdata`, bo Windows nie ma systemowej bazy stref. Domyślny `config.json` jest kopiowany obok programu tylko wtedy, gdy tego pliku nie ma:

```text
dist\WorldClockOverlay.exe
dist\config.json
```

Kolejny build nie nadpisuje istniejącego `dist\config.json`. Bez budowania: `run_dev.bat` albo `python app.py`.

Oznaczonego pliku do pobrania jeszcze nie ma. Gdy pojawi się na [stronie wydań](https://github.com/GameOwerMedia/WorldClocksOverlay/releases), trzymaj `WorldClockOverlay.exe` i `config.json` w jednym folderze.

### Szybki start

1. Uruchom `dist\WorldClockOverlay.exe`. Plik z repozytorium pokazuje Tokio, Londyn i Nowy Jork na pasku, w prawym dolnym rogu, dopóki paska nie przesuniesz. Plik bez żadnego `placement` włącza miasto zgodne ze strefą systemu.
2. Prawy przycisk na zegarze albo na ikonie zasobnika, **Add or remove clocks...**. Ustaw **Off**, **Line window** albo **Separate window**, potem **Apply**. Apply zamyka listę.
3. Przeciągnij okna. Plik zapisuje się sam.
4. **Settings...** obejmuje motyw, przezroczystość, czcionkę, dodatkowy tekst, blokadę, click-through, skrót oraz import i eksport.

| Wejście | Działanie |
|---|---|
| Przeciąganie | Przesuwa, o ile pozycja nie jest zablokowana |
| Kółko myszy | Skaluje, o ile pozycja nie jest zablokowana |
| Krawędzie i uchwyt w narożniku | Zmienia rozmiar, o ile pozycja nie jest zablokowana. Maksymalizacja jest ignorowana |
| Uchwyt karty na pasku | Zmienia kolejność |
| Prawy przycisk | Menu |
| Klik ikony zasobnika | Pokazuje albo ukrywa wszystkie zegary |

Zamknięcie osobnego zegara wyłącza to miasto. Zamknięcie paska ukrywa go, gdy zasobnik jest dostępny. Gdy zasobnika nie ma, zamknięcie paska kończy program. Pasek z większą liczbą zegarów, niż się mieści, przewija się w bok, a wąska karta ucina etykiety wielokropkiem. Maksymalizacja jest ignorowana, żeby okno bez ramki nie zakryło pulpitu.

### Konfiguracja

Pełna lista pól: [docs/configuration.md](docs/configuration.md).

| Klucz | Domyślnie |
|---|---|
| `window.opacity` | `0.82` |
| `window.always_on_top` | `true` |
| `display.use_24h` | `true` |
| `display.theme` | `"black"` |
| `hotkey.enabled` | `false` |
| `updates.check` | `false` |
| `cities` | 105 wpisów w pliku z repozytorium. Tokio, Londyn i Nowy Jork są na pasku |

### Pytania

**Czy potrzebuje internetu?** Nie. Jedyne opcjonalne połączenie to sprawdzenie wydania.

**Czy startuje z Windows?** Tylko po włączeniu **Start with Windows**. To jeden wpis Run w `HKCU`. Nie jest zapisywany w `config.json`.

**Czy to część paska zadań?** Nie. Zegary są zwykłymi oknami.

## Ocena

Zestaw testów sprawdza zachowania opisane wyżej: tekst 12-godzinny niezależny od regionu, 105 nazw stref z pliku, składanie znaków w wyszukiwaniu, poprawianie złych liczb, odzyskanie uciętego pliku, przypięcie do rogu i pozycję poza ekranem, okno miast, rodzica menu zasobnika, zmianę rozmiaru z każdej krawędzi oraz build jednego pliku zawierający `tzdata`. `tests/test_gui_exhaustive.py` i `tests/test_gui_windows.py` kończą test błędem, gdy Qt zapisze ostrzeżenie albo aplikacja zapisze błąd, i robią `grab()` każdego stanu okna. Ta sama reguła ostrzeżeń Qt dotyczy reszty zestawu.

Po `python -m pip install -r requirements-dev.txt`:

```bash
python -m ruff check .
QT_QPA_PLATFORM=offscreen python -m pytest
```

Na Windows te same polecenia to `python -m ruff check .` i `python -m pytest`. Zadania macierzy ustawiają platformę offscreen. Dwa dodatkowe zadania uruchamiają testy GUI na prawdziwej platformie i wysyłają zrzuty: Ubuntu pod `xvfb-run` z `QT_QPA_PLATFORM=xcb` oraz `windows-latest` z `QT_QPA_PLATFORM=windows`. `python app.py --self-test` wczytuje konfigurację i jedną strefę, po czym kończy pracę przed oknem.

Liczba 105 to długość tablicy `cities` w `config.json`. `tests/test_logic.py` sprawdza tę długość i to, że każde `timezone` tworzy `ZoneInfo`.

Nie zmierzono tu: czasu klatki, pamięci, drugiego fizycznego monitora, klucza Run przy logowaniu ani zgodności zrzutów dokumentacji piksel w piksel. CI buduje `WorldClockOverlay.exe` na `windows-latest` z Pythonem 3.12 i uruchamia `--self-test`. Zadania GUI klikają okna zdarzeniami testowymi Qt i zapisują obrazy `grab()` jako artefakty. Nadal jest jeden ekran.

## Odtwarzalność

Zależności uruchomieniowe są przypięte w `requirements.txt` (`PySide6==6.12.1`, `tzdata==2026.6`). Narzędzia deweloperskie są przypięte w `requirements-dev.txt`. Build na Windows instaluje `pyinstaller==6.22.3`. Ścieżka zegara nie losuje. Timer idzie za zegarem systemu.

Oba zrzuty powstają ze skryptu:

```bash
QT_QPA_PLATFORM=offscreen python scripts/render_screenshots.py
```

Skrypt buduje pasek (Tokio, Londyn, Nowy Jork, znacznik dnia i nocy włączony) i jedną kartę (Warszawa, własna etykieta Warszawa, data, przesunięcie UTC i różnica lokalna). Renderuje te widżety platformą offscreen Qt i składa je na wygenerowanym gradiencie. Po zapisie pliku nikt go nie edytuje. Pliki w `docs/screenshots/` powstały tak 2026-12-10 przy strefie maszyny UTC, dlatego pasek pokazuje 14:05, 05:05 i 00:05. Uruchomienie skryptu w innym momencie zmienia godziny. Bez czcionki Segoe UI Qt podstawia inną rodzinę, więc kształt liter może się różnić. Skrypt zapisuje roboczy `config.json` w `docs/screenshots/` i go usuwa.

<p align="center">
  <img src="docs/screenshots/line-window.png" alt="Pasek z renderu: Tokio 14:05 ze znacznikiem dnia, Londyn 05:05 i Nowy Jork 00:05 ze znacznikiem nocy" width="640">
</p>

Rysunek 2. Pasek z `scripts/render_screenshots.py`, 2026-12-10, UTC. To nie jest zdjęcie pulpitu Windows.

<p align="center">
  <img src="docs/screenshots/floating-clock.png" alt="Osobna karta WARSZAWA, 06:05, 10 Dec, UTC+1, +1h" width="280">
</p>

Rysunek 3. Osobny zegar z tego samego skryptu i tej samej sesji UTC. Linia `+1h` to różnica względem strefy maszyny.

## Ograniczenia i model zagrożeń

- Tylko Windows ma pliki wsadowe, autostart przez klucz Run, globalny skrót i plik wykonywalny bez konsoli. `python app.py` to zwykły PySide6. Macierz testuje Ubuntu i macOS z platformą offscreen. Zadania GUI używają xvfb i pulpitu Windows, nadal z jednym ekranem. Odłączony monitor jest symulowany przesunięciem okna poza ten ekran i tym samym dociągnięciem, którego używa obsługa `screenRemoved`.
- Maksymalizacja jest ignorowana. Nakładka zostaje w ustawionym rozmiarze. Wartości `QT_SCALE_FACTOR` 1, 1.5 i 2 są sprawdzane przez uruchomienie okna zegara w krótkim procesie offscreen. Zadanie pulpitu Windows nie zmienia DPI runnera.
- Na macOS z wtyczką offscreen Qt może zapisać, że brakuje ogólnej rodziny `Sans Serif`. Testy nie kończą się błędem na tej jednej linii. Ostrzeżenie o każdej innej brakującej rodzinie nadal jest błędem.
- Click-through jest odmawiany, gdy Qt zgłasza brak zasobnika, żeby okna nie stały się nieklikalne bez sterowania.
- Uszkodzony `config.json` jest zastępowany po zapisaniu kopii obok. Program nie próbuje sklejać niepełnego JSON-a.
- Plik `worldclocks.log` rośnie do 512 KiB, potem odpada starsza połowa. Może zawierać tekst wyjątku i ścieżki plików.
- Opcjonalne sprawdzenie wydania to jeden GET pod `https://api.github.com/repos/GameOwerMedia/WorldClocksOverlay/releases/latest`, bez przekierowań, z limitem czterech sekund. Błąd jest tylko w logu. Nic innego nie otwiera gniazda sieciowego.
- Skrót to `RegisterHotKey` w procesie. Jest usuwany przy wyjściu i po wyłączeniu opcji. Gdy Windows go odrzuci, zegary dalej działają.
- Autostart to jedna wartość Run użytkownika. Program nie pisze do `HKLM` i nie instaluje usługi.
- CI nie podpisuje pliku wykonywalnego i nie mierzy współżycia z innymi oknami always-on-top.

## Pokrewne prace

- Reguły czasu cywilnego pochodzą z [bazy stref IANA](https://www.iana.org/time-zones/), czytanej przez [`zoneinfo`](https://docs.python.org/3/library/zoneinfo.html) i pakiet [`tzdata`](https://pypi.org/project/tzdata/) tam, gdzie system bazy nie ma.
- Windows może pokazać dodatkowe zegary z zegara paska zadań ([pomoc Windows](https://support.microsoft.com/windows)). Ten program trzyma te same informacje w oknie, które zostaje widoczne.
- [Rainmeter](https://www.rainmeter.net/) to ogólne narzędzie skórek pulpitu. Ludzie budują w nim zegary. To repozytorium jest jednym oknem Qt, nie hostem skórek.

## Plan

Do tych punktów nie ma dat. To nie są zobowiązania.

- Podpisany instalator, jeśli później powstanie proces wydań.
- Opisany przebieg na maszynie z dwoma monitorami. Kod używa `availableGeometry`, a CI ma tylko ekran offscreen.
- Nie ma planu haka klawiatury, usługi w tle ani domyślnego połączenia sieciowego.

## Cytowanie

Patrz [CITATION.cff](CITATION.cff). Wersja w tym pliku jest zgodna z `worldclocks.__version__`.

## Współpraca

[CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) i [SECURITY.md](SECURITY.md).

## Licencja

[MIT](LICENSE). Copyright (c) 2026 OverJK.
