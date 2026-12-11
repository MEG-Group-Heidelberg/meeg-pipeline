# Tutorial: meeg-pipeline unter Windows testen

Diese Anleitung führt Schritt für Schritt durch Installation und Test der
meeg-pipeline auf einem Windows-Rechner. Du brauchst dafür **keine eigenen Daten**
und **kein FreeSurfer**: Als Testdatensatz dient der öffentliche
[MNE-Sample-Datensatz](https://mne.tools/stable/documentation/datasets.html#sample)
(eine MEG/EEG-Aufnahme mit auditorischen und visuellen Reizen). Daraus baut ein
Skript automatisch ein kleines Projekt mit drei Pseudo-Probanden.

Ziel ist herauszufinden, ob alles unter Windows funktioniert, und wo die Anleitung
unklar ist. **Fehler sind ausdrücklich erwünscht.** Notiere alles, was nicht
klappt oder dich verwirrt (siehe [Was du zurückschickst](#6-was-du-zurückschickst)).

**Zeitbedarf:** etwa 1 bis 2 Stunden, davon viel Wartezeit (Download ca. 1,7 GB).
**Speicherplatz:** etwa 6 GB frei auf `C:`.

Alle Befehle werden in **Windows PowerShell** eingegeben (Startmenü → „PowerShell“).
Kopiere die Befehle blockweise und drücke danach Enter.

---

## 0. Kurze Einführung: Arbeiten im Terminal

Falls du noch nie mit PowerShell oder einem Terminal gearbeitet hast: Mehr als das
Folgende brauchst du für die Tutorials nicht.

**PowerShell öffnen:** Startmenü → „PowerShell“ oder „Terminal“ eingeben → öffnen.
Unter Windows 11 öffnet „Terminal“ automatisch eine PowerShell. Du siehst eine
Eingabezeile wie `PS C:\Users\<dein Name>>`. Der Pfad davor ist der Ordner, in dem
du gerade „stehst“.

**Die wichtigsten Befehle:**

| Befehl | Was er tut |
| --- | --- |
| `pwd` | zeigt den Ordner, in dem du gerade bist |
| `ls` | listet die Dateien und Ordner darin auf |
| `cd MEEG` | wechselt in den Unterordner `MEEG` |
| `cd ..` | geht einen Ordner nach oben |
| `cd ~` | geht in deinen Benutzerordner (`C:\Users\<dein Name>`); `~\MEEG` ist also `C:\Users\<dein Name>\MEEG` |
| `explorer .` | öffnet den aktuellen Ordner im Windows-Explorer |
| `cls` | leert das Fenster |

**Praktische Tasten:**

- **Einfügen:** Rechtsklick ins Fenster oder **Strg+V**. Mehrzeilige Blöcke aus
  dieser Anleitung kannst du am Stück einfügen.
- **Tab** vervollständigt Datei- und Ordnernamen (z. B. `cd pip` + Tab).
- **Pfeil nach oben** holt den letzten Befehl zurück, praktisch zum Wiederholen.
- **Strg+C** bricht einen laufenden Befehl ab (aber Vorsicht: In einigen
  Fenstern kopiert Strg+C markierten Text, statt abzubrechen).
- Ein Befehl ist fertig, wenn wieder die Eingabezeile `PS ...>` erscheint. Rote
  Schrift bedeutet einen Fehler: Den Text dann kopieren und mitschicken.

**Zum Weiterlesen** (optional, englisch): die Einführung
[„Introduction to PowerShell“ von Programming Historian](https://programminghistorian.org/en/lessons/intro-to-powershell)
(für Einsteiger aus der Forschung, erklärt Ordner wechseln, anlegen usw.) und das
Microsoft-Lernmodul [„Introduction to PowerShell“](https://learn.microsoft.com/en-us/training/modules/introduction-to-powershell).

## 1. Python und Git prüfen

```powershell
py --version
git --version
```

- `py --version` muss **Python 3.11 oder neuer** zeigen (3.12 oder 3.13 empfohlen).
- `git --version` muss eine Versionsnummer zeigen.

Falls etwas fehlt oder zu alt ist:

| Was | Installation |
| --- | --- |
| Python | `winget install Python.Python.3.13` oder Installer von [python.org](https://www.python.org/downloads/windows/) (Haken bei „Add python.exe to PATH“ setzen) |
| Git | `winget install Git.Git` oder Installer von [git-scm.com](https://git-scm.com/download/win) |

Danach PowerShell **schließen und neu öffnen** und die beiden Befehle nochmal
ausführen.

> Öffnet sich beim Tippen von `python` der Microsoft Store: In den
> Windows-Einstellungen unter „App-Ausführungsaliase“ die Einträge für
> `python.exe` ausschalten.

## 2. Pipeline installieren

Der folgende Block legt den Ordner `C:\Users\<dein Name>\MEEG` an, lädt die
Pipeline herunter (Branch `windows-test`), erstellt eine eigene Python-Umgebung
und installiert alle Pakete. Den ganzen Block auf einmal einfügen:

```powershell
New-Item -ItemType Directory -Force ~\MEEG | Out-Null; cd ~\MEEG
git clone --branch windows-test https://github.com/MEG-Group-Heidelberg/meeg-pipeline.git
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
cd meeg-pipeline
pip install -e ".[dev,qt]"
```

Die Installation dauert einige Minuten.

**Falls `Activate.ps1` mit „Ausführung von Skripts ist deaktiviert“ abbricht:**
einmalig erlauben und dann die Zeilen ab `.venv\Scripts\Activate.ps1` erneut
ausführen:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**Installation prüfen.** Vor der Eingabezeile steht jetzt `(.venv)`. Dann:

```powershell
python --version
meegpipe --version
```

Erwartet: Python 3.11 oder neuer und `meeg-pipeline 0.1.0`.

> **Wichtig für später:** In jedem **neuen** PowerShell-Fenster muss die Umgebung
> erst wieder aktiviert werden, sonst wird `meegpipe` nicht gefunden:
>
> ```powershell
> cd ~\MEEG\meeg-pipeline
> ~\MEEG\.venv\Scripts\Activate.ps1
> ```

## 3. Testprojekt mit Testdatensatz anlegen

```powershell
cd ~\MEEG\meeg-pipeline
python scripts/make_test_project.py pipeline-test-project
```

Das Skript

1. lädt beim ersten Mal den MNE-Sample-Datensatz und das Template-Gehirn
   `fsaverage` herunter (zusammen ca. 1,7 GB, landet in `C:\Users\<dein Name>\mne_data`;
   der Server ist manchmal langsam, 10 bis 30 Minuten sind normal),
2. legt im Ordner `pipeline-test-project` ein vollständiges Projekt an:
   drei Pseudo-Probanden `sub-0001` bis `sub-0003` (je 90 Sekunden der
   Sample-Aufnahme), eine Leerraum-Messung (Empty-Room) und eine fertige
   Konfiguration in `configs\local.yaml`.

Am Ende steht `Test project created: ...`.

Wenn es abbricht: Meldung notieren. Bevor du es nochmal startest, den halb
angelegten Ordner löschen:

```powershell
Remove-Item -Recurse -Force pipeline-test-project
```

## 4. Automatischen Gesamttest laufen lassen

```powershell
python scripts/smoke_test.py pipeline-test-project --keep-going
```

Der Test führt die Analyse-Schritte des Projekts nacheinander aus, vom Import der
Rohdaten über Filterung, Epochen und evozierte Antworten bis zur Quellenschätzung
und Gruppenstatistik. Interaktive Fenster werden dabei übersprungen. Das dauert
etwa 10 bis 30 Minuten. Am Ende erscheint eine Liste wie:

```text
PASS    1B_preprocessing/01_raw_bids_import.ipynb
PASS    cli:bad-channels-detect
...
PASS    6_group_statistics/01_source_cluster_tests.ipynb
```

In der letzten Zeile steht das Gesamtergebnis: `RESULT: all 16 steps passed.` oder
`RESULT: ... steps FAILED`.

Ziel: **alle 16 Schritte `PASS`**. Das Ergebnis steht außerdem in
`pipeline-test-project\smoke_test_report.md`. Diese Datei schickst du in jedem
Fall zurück, auch wenn alles `PASS` ist.

## 5. Selbst ausprobieren: Notebooks und Abbildungen

Der automatische Test prüft nur, ob Fehler auftreten. Hier schaust du dir an, ob
die Pipeline auch im normalen Arbeitsablauf (Notebooks, Abbildungen, interaktive
Fenster) unter Windows funktioniert.

### 5.1 Notebook-Programm starten

Die Analyse-Schritte sind Jupyter-Notebooks (`.ipynb`). Öffnen kannst du sie mit
einem der folgenden Programme, nimm das, was dir am liebsten ist. Wichtig ist bei
allen nur, dass sie die Python-Umgebung aus Schritt 2 verwenden:
`C:\Users\<dein Name>\MEEG\.venv\Scripts\python.exe`

**JupyterLab** (läuft im Browser, ist schon installiert):

```powershell
cd ~\MEEG\meeg-pipeline\pipeline-test-project
~\MEEG\.venv\Scripts\Activate.ps1
jupyter lab
```

Im Browser öffnet sich JupyterLab, links siehst du die Ordner des Projekts. Als
Kernel steht rechts oben „Python 3 (ipykernel)“; das ist automatisch die richtige
Umgebung. Beenden: im PowerShell-Fenster **Strg+C**.

**VS Code** ([code.visualstudio.com](https://code.visualstudio.com/)):

1. Erweiterungen „Python“ und „Jupyter“ (beide von Microsoft) installieren.
2. **File → Open Folder** → `C:\Users\<dein Name>\MEEG\meeg-pipeline\pipeline-test-project`.
3. Beim ersten Notebook oben rechts auf **Select Kernel** → **Python Environments**
   → die Umgebung unter `MEEG\.venv` wählen. Steht sie nicht in der Liste:
   **Enter interpreter path** und den Pfad oben eingeben.

**PyCharm** ([jetbrains.com/pycharm](https://www.jetbrains.com/pycharm/)):

1. **File → Open** → den Ordner `pipeline-test-project` öffnen.
2. **Settings → Project → Python Interpreter → Add Interpreter → Add Local
   Interpreter → Select existing** → den Pfad oben eingeben.
3. Ein Notebook öffnen und die Zellen ausführen. Je nach PyCharm-Version und
   Lizenz kann PyCharm Notebooks nur anzeigen, aber nicht ausführen; dann bitte
   JupyterLab oder VS Code nehmen.

> Kommt `ModuleNotFoundError: No module named 'meeg_pipeline'`, ist der falsche Kernel
> aktiv: Bitte **keine** Pakete nachinstallieren, sondern die Umgebung `MEEG\.venv`
> auswählen.

Die Menüs heißen in den Programmen unterschiedlich. „Alle Zellen ausführen“ ist in
JupyterLab **Run → Run All Cells**, in VS Code der Knopf **Run All** über dem
Notebook, in PyCharm **Run All** in der Notebook-Werkzeugleiste.

### 5.2 Projektübersicht

Öffne `notebooks/00_project_summary.ipynb` und führe alle Zellen aus. Dieses Notebook verändert nichts, es zeigt nur,
welche Schritte für welchen Probanden fertig sind. Prüfe, ob alle Zellen ohne
Fehlermeldung durchlaufen und die drei Probanden `sub-0001` bis `sub-0003` in den
Tabellen auftauchen.

### 5.3 Evozierte Antworten ansehen

Öffne `notebooks/2_sensor_analysis/01_evokeds.ipynb`. Bevor du die Zellen
ausführst, ändere zwei Stellen, damit am Ende Abbildungen erscheinen:

1. In der Zelle mit `SUBJECTS = "all"`:
   `RUN_SINGLE_FILE_INSPECTIONS = False` → `RUN_SINGLE_FILE_INSPECTIONS = True`
2. In der Zelle mit `INSPECT_SUBJECT = "0001"` (weit unten):
   `INSPECT_TASK = "example"` → `INSPECT_TASK = "audvis"` und
   `INSPECT_CONDITION = "example_condition"` → `INSPECT_CONDITION = "left_auditory"`

Dann alle Zellen ausführen. Die evozierten Antworten
existieren schon vom Gesamttest, deshalb werden sie nicht neu berechnet
(Status `exists`), das ist so gewollt. Ganz am Ende öffnet sich ein eigenes
Fenster mit der gemittelten Hirnantwort auf den Ton links (ein Teilbild je
Sensortyp, mit einem deutlichen Ausschlag etwa 100 ms nach dem Reiz). Prüfe, ob
das Fenster erscheint, und schließe es danach.

Die Änderungen im Notebook musst du nicht speichern.

### 5.4 Interaktives Fenster (Qt)

Lege ein neues, leeres Notebook an (JupyterLab: **File → New → Notebook**;
VS Code: **File → New File → Jupyter Notebook**; PyCharm: Rechtsklick auf den
Projektordner → **New → Jupyter Notebook**), wähle wie in 5.1 die Umgebung aus
und führe diese Zelle aus:

```python
%matplotlib qt
from pathlib import Path
import mne
mne.viz.set_browser_backend("qt")
print(mne.viz.get_browser_backend())

project = Path.home() / "MEEG" / "meeg-pipeline" / "pipeline-test-project"
raw = mne.io.read_raw_fif(project / "rawdata" / "sub-0001" / "meg" / "sub-0001_task-audvis_meg.fif")
raw.plot(block=True)
```

Erwartet: Es erscheint `qt`, und ein eigenes Fenster mit den Rohdaten öffnet sich.
Scrolle ein wenig durch (Pfeiltasten), klicke auf einen Kanal (er wird als
„bad“ markiert und grau) und klicke ihn erneut an, um das rückgängig zu machen.
Schließe dann das Fenster. Erst danach ist das Notebook wieder bedienbar.

Das neue Notebook kannst du anschließend ohne Speichern schließen.

## 6. Was du zurückschickst

Bitte schicke zurück:

1. die Datei `pipeline-test-project\smoke_test_report.md`,
2. eine kurze Notiz mit:
   - Windows-Version (Einstellungen → System → Info) und Ausgabe von `py --version`,
   - mit welchem Programm du die Notebooks geöffnet hast (JupyterLab, VS Code, PyCharm),
   - bei welchem Schritt dieser Anleitung es Probleme gab, mit der **vollständigen
     Fehlermeldung** (als Text kopieren, nicht als Foto; bei längeren Ausgaben
     reicht ein Screenshot zusätzlich),
   - was bei 5.2 bis 5.4 passiert ist (Abbildungen sichtbar? Fenster geöffnet?),
   - Stellen in dieser Anleitung oder im README, die unklar waren,
   - ungefähr, wie lange Schritt 3 und Schritt 4 gedauert haben.

Wenn ein Schritt nicht klappt: nicht lange selbst reparieren, sondern notieren und
mit dem nächsten Schritt weitermachen, soweit das geht.

## 7. Wie es weitergeht

- [Tutorial 2: Eine Person komplett analysieren](tutorial-2-einzelanalyse.md)
- [Tutorial 3: Eine Gruppe analysieren](tutorial-3-gruppenanalyse.md)

## 8. Aufräumen (erst nach dem letzten Tutorial)

Alles, was dieser Test angelegt hat, liegt in zwei Ordnern. Zum Entfernen:

```powershell
cd ~
Remove-Item -Recurse -Force ~\MEEG
Remove-Item -Recurse -Force ~\mne_data
```

Python und Git selbst bleiben installiert.
