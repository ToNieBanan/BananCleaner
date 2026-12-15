# 🧹 BananCleaner 🍌

Bezpieczne czyszczenie komputera z Windows jednym kliknięciem.
Ładne ciemne GUI, duże przyciski **SKANUJ** i **WYCZYŚĆ**, ikona miotły i banana.

![Podgląd GUI](podglad-gui.png)

## Pobieranie

Pobierz **BananCleaner.exe** z zakładki Releases (v1.0) i uruchom.
Nic nie trzeba instalować.

## Co czyści

Program skanuje i pokazuje rozmiar każdej kategorii. Pod każdą kategorią jest
krótki opis, co to znaczy i czy bezpiecznie usuwać. Usuwa **tylko to, co zaznaczysz**,
i dopiero po Twoim potwierdzeniu:

- 🗑️ **Pliki tymczasowe (%temp%)** — resztki po programach i instalatorach z folderu
  `%temp%` Twojego konta. ✔ Bezpiecznie usuwać — programy zrobią nowe, gdy będą potrzebne.
- 🪟 **Pliki tymczasowe Windows** — tymczasowe pliki samego Windowsa (`C:\Windows\Temp`).
  ✔ Bezpiecznie usuwać; część może wymagać administratora, używane pliki są pomijane.
- 🌐 **Cache przeglądarek** — zdjęcia i pliki stron zapisane przez Chrome, Edge, Brave,
  Operę i Firefoksa, żeby strony ładowały się szybciej. ✔ Bezpiecznie usuwać —
  przeglądarka pobierze je znowu. Zamknij przeglądarkę przed czyszczeniem.
- ♻️ **Kosz** — pliki, które już wyrzuciłeś do Kosza. ⚠️ Po opróżnieniu nie da się ich
  odzyskać — zaznaczaj tylko, gdy jesteś pewien (domyślnie odznaczony!).
- 🖼️ **Miniaturki i ikony** — małe podglądy zdjęć i ikon w Eksploratorze plików.
  ✔ Bezpiecznie usuwać — Windows sam zrobi je od nowa.
- 🎮 **Pamięć podręczna DirectX / shaderów** — gotowe efekty graficzne (shadery) zapisane
  przez gry i kartę graficzną. ✔ Bezpiecznie usuwać — gry zrobią je znowu, pierwsze
  uruchomienie może chwilę potrwać.
- 📋 **Logi i zrzuty błędów Windows** — stare raporty o błędach Windowsa.
  ✔ Zwykle bezpiecznie usuwać; zostaw, jeśli ktoś naprawia Ci komputer i chce je zobaczyć.
- ⬇️ **Pobrane aktualizacje Windows** — instalatory aktualizacji, które Windows już pobrał
  i zainstalował. ✔ Bezpiecznie usuwać po zainstalowaniu aktualizacji; wymaga administratora.

## Bezpieczeństwo

- Nic nie usuwa się samo — najpierw skan, potem zaznaczasz kategorie i potwierdzasz.
- Usuwane są tylko pliki wewnątrz znanych folderów śmieciowych z listy powyżej.
- Pliki używane przez programy są **pomijane**, a nie wymuszane.
- Kosz i kategorie systemowe są domyślnie odznaczone.
- Po czyszczeniu pokazuje podsumowanie: ile miejsca zwolniono i ile plików pominięto.
- Kategorie oznaczone „(admin)” mogą wymagać uruchomienia jako administrator —
  w aplikacji jest do tego link.

## Dla programisty

```bash
python banancleaner.py            # uruchom GUI
python banancleaner.py --self-test  # test bez usuwania prawdziwych plików
python make_icon.py               # generuje ikonę miotły i banana (.png + .ico)
python make_preview.py            # generuje podglad-gui.png
```

Exe buduje się automatycznie w GitHub Actions
(`.github/workflows/build-exe.yml`): self-test, PyInstaller z ikoną,
test uruchomienia exe i publikacja do Releases v1.0.
