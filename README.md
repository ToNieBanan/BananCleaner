# 🧹 BananCleaner 🍌

Bezpieczne czyszczenie komputera z Windows jednym kliknięciem.
Ładne ciemne GUI, duże przyciski **SKANUJ** i **WYCZYŚĆ**, ikona miotły i banana.

![Podgląd GUI](podglad-gui.png)

## Pobieranie

Pobierz **BananCleaner.exe** z zakładki Releases (v1.0) i uruchom.
Nic nie trzeba instalować.

## Co czyści

Program skanuje i pokazuje rozmiar każdej kategorii. Usuwa **tylko to, co zaznaczysz**,
i dopiero po Twoim potwierdzeniu:

- 🗑️ **Pliki tymczasowe (%temp%)** — folder `%temp%` Twojego konta
- 🪟 **Pliki tymczasowe Windows** — `C:\Windows\Temp`
- 🌐 **Cache przeglądarek** — Chrome, Edge, Brave, Opera i Firefox
- ♻️ **Kosz** — opróżnia Kosz Windows (domyślnie odznaczony!)
- 🖼️ **Miniaturki i ikony** — cache miniaturek Eksploratora
- 🎮 **Pamięć podręczna DirectX / shaderów** — DirectX, NVIDIA, AMD, Intel
- 📋 **Logi i zrzuty błędów Windows** — `C:\Windows\Logs`, Minidump, MEMORY.DMP
- ⬇️ **Pobrane aktualizacje Windows** — `C:\Windows\SoftwareDistribution\Download`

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
