# Tutorial 2: Eine Person komplett analysieren

In [Tutorial 1](tutorial-windows-test.md) lief alles automatisch. Jetzt gehst du
die Analyse **selbst Notebook für Notebook** durch: von den Rohdaten einer Person
bis zur Aktivität auf ihrer Hirnoberfläche. Neu sind die Schritte, bei denen du
selbst entscheidest: schlechte Kanäle, Artefakte, ICA und Koregistrierung.

**Daten:** die öffentliche MNE-Sample-Aufnahme aus Tutorial 1, diesmal vollständig
(ca. 4,5 Minuten) und mit dem echten MRT-Modell der Person. Die Person hörte Töne
links oder rechts und sah Muster links oder rechts.

**Zeitbedarf:** etwa 2 Stunden. **Speicherplatz:** etwa 4 GB. Kein neuer großer Download.

Es gibt hier kein „falsch“: Zwei Personen markieren nie genau dasselbe.

---

## 1. Pipeline aktualisieren

```powershell
cd ~\MEEG\meeg-pipeline
~\MEEG\.venv\Scripts\Activate.ps1
git pull
pip install -e ".[dev,qt]"
```

## 2. Projekt anlegen

```powershell
python scripts/make_tutorial_project.py tutorial-project
```

Am Ende steht `Tutorial project created: ...`. Bricht es ab: Meldung notieren, den
Ordner mit `Remove-Item -Recurse -Force tutorial-project` löschen und neu starten.

Öffne dann den Ordner `C:\Users\<dein Name>\MEEG\meeg-pipeline\tutorial-project` in
deinem Notebook-Programm (siehe [Tutorial 1, Abschnitt 5.1](tutorial-windows-test.md#51-notebook-programm-starten)).

> **Kernel:** Wähle in jedem Notebook wieder die Umgebung `MEEG\.venv`. Kommt
> `ModuleNotFoundError: No module named 'meeg_pipeline'`, ist der falsche Kernel aktiv.

**So geht es bei jedem Notebook:** öffnen, alle Zellen ausführen, Tabellen ansehen.
In der Spalte `status` sollte nichts mit `failed`, `error` oder `missing` stehen.
In Übersichtstabellen **vor** dem eigentlichen Schritt ist das normal.

Öffnet sich ein Fenster, wartet das Notebook, bis du es schließt. Das Fenster liegt
manchmal hinter anderen Fenstern: Schau in die Taskleiste.

## 3. Vorverarbeitung (`notebooks/1B_preprocessing`)

| # | Notebook | Was passiert | Was du tust |
| --- | --- | --- | --- |
| 1 | `01_raw_bids_import` | Rohdaten werden ins BIDS-Format gebracht | nur ausführen |
| 2 | `02_bad_channels_and_events` | schlechte Kanäle, Reizzeitpunkte | siehe 3.1 |
| 3 | `04_preprocessing` | Filter (1 bis 40 Hz) | nur ausführen |
| 4 | `05_artifact_annotation` | gestörte Zeitabschnitte markieren | siehe 3.2 |
| 5 | `06_ica_cleaning` | Blinzeln und Herzschlag entfernen | siehe 3.3 |
| 6 | `07_epoching` | in Abschnitte um jeden Reiz schneiden | nur ausführen |

Die Notebooks `03` und `03b` überspringst du.

### 3.1 Schlechte Kanäle

Nach einigen Sekunden öffnet sich ein Fenster mit den Rohdaten. Die Automatik hat
schon verdächtige Kanäle grau markiert, zum Beispiel `MEG 2443`.

- Blättern: Pfeiltasten links/rechts (Zeit) und hoch/runter (Kanäle).
- Skalierung: Tasten **+** und **-**.
- Ein Kanal ist schlecht, wenn er dauerhaft flach ist, viel stärker rauscht als
  seine Nachbarn oder springt. Klick auf den Kanal markiert ihn, erneuter Klick
  macht es rückgängig.
- Im Zweifel nichts ändern. Fenster schließen: Die Auswahl wird gespeichert.

### 3.2 Gestörte Abschnitte

Jetzt siehst du die gefilterten Daten.

1. Taste **a** öffnet den Annotationsmodus.
2. Wähle eine Beschreibung, die mit `BAD` beginnt (oder lege sie an).
3. Ziehe mit gedrückter Maustaste über einen Abschnitt, in dem **viele Kanäle
   gleichzeitig** stark ausschlagen.
4. Fenster schließen.

Markiere höchstens ein paar Abschnitte. Normales Blinzeln nicht: Darum kümmert sich
die ICA.

### 3.3 ICA

Die ICA zerlegt die Daten in 30 Komponenten. Du suchst die, die nicht aus dem Gehirn
kommen. Es öffnen sich ein Fenster mit Kopfkarten und eines mit Zeitverläufen.

| Komponente | Zeitverlauf | Kopfkarte |
| --- | --- | --- |
| **Blinzeln** | einzelne große Ausschläge, unregelmäßig | stark ganz vorne |
| **Herzschlag** | spitze Zacken, etwa jede Sekunde | großflächig, oft seitlich |

Klicke im Zeitverlauf-Fenster die passenden Komponenten an (sie werden grau), meist
1 bis 3, und schließe es. **Notiere dir die Nummern.** Findest du nichts Eindeutiges,
markiere nichts.

## 4. Antworten auf die Reize ansehen (`notebooks/2_sensor_analysis`)

Führe `01_evokeds` aus. Lege danach ein neues, leeres Notebook an und führe aus:

```python
%matplotlib qt
from pathlib import Path
import mne

project = Path.home() / "MEEG" / "meeg-pipeline" / "tutorial-project"
meg = project / "derivatives" / "meeg-pipeline" / "sub-01" / "meg"

for name in ["leftAuditory", "leftVisual"]:
    evoked = mne.read_evokeds(meg / "evokeds" / f"sub-01_task-audvis_desc-{name}_ave.fif")[0]
    print(name, "- Anzahl Reize:", evoked.nave)
    evoked.plot_joint(picks="mag", times=[0.08, 0.1, 0.18], title=name)
```

**Das solltest du sehen:**

- je rund 70 Reize (etwas weniger, wenn du Abschnitte markiert hast),
- beim **Ton** ein Maximum bei etwa 80 bis 100 ms, auf der Kopfkarte seitlich über
  den Schläfen: Dort liegt die Hörrinde,
- beim **Muster** Aktivität weiter hinten am Kopf, über der Sehrinde.

## 5. Anatomie (`notebooks/1A_anatomy`)

Die Notebooks `01` und `02` (MRT-Umwandlung, FreeSurfer) überspringst du, sie sind
schon vorbereitet.

### 5.1 `03_anatomy_setup`

Nur ausführen. `skipped_existing` in der Tabelle ist richtig.

### 5.2 `04_coregistration`

Hier bringst du den Kopf aus der MEG-Messung und den Kopf aus dem MRT zur Deckung.
In der Zelle unter „Open coregistration GUI(s)“ öffnet sich ein Fenster mit einem
3D-Kopf und farbigen Punkten, die bei der Messung am Kopf abgetastet wurden.

1. Drehe den Kopf mit der Maus und sieh dir an, wie gut die Punkte passen.
2. Klicke rechts auf **Fit fiducials** (grobe Ausrichtung).
3. Klicke auf **Fit ICP** (Feinausrichtung), bei Bedarf zwei- bis dreimal.
4. Die Punkte sollten jetzt fast alle auf der Kopfhaut liegen. Der mittlere Abstand
   wird im Fenster angezeigt; **unter 3 mm ist gut**.
5. Schließe das Fenster **ohne** den Speichern-Knopf; eine Warnung dazu kannst du
   bestätigen.
6. **Wichtig:** Das Notebook fragt jetzt `Save transform?`. Gib **`y`** ein und drücke
   Enter. In VS Code erscheint das Eingabefeld **oben in der Mitte**, in JupyterLab
   unter der Zelle.

Vergleiche dein Ergebnis mit der Lösung, die dem Datensatz beiliegt:

```python
from pathlib import Path
import mne
import numpy as np

project = Path.home() / "MEEG" / "meeg-pipeline" / "tutorial-project"
folder = project / "derivatives" / "meeg-pipeline" / "sub-01" / "meg" / "coregistration"
mine = mne.read_trans(next(folder.glob("*trans.fif")))["trans"]
reference = mne.read_trans(project / "reference" / "sample_audvis_raw-trans.fif")["trans"]

difference = np.linalg.inv(reference) @ mine
angle = np.degrees(np.arccos(np.clip((np.trace(difference[:3, :3]) - 1) / 2, -1, 1)))
print(f"Verschiebung: {1000 * np.linalg.norm(difference[:3, 3]):.1f} mm, Drehung: {angle:.1f} Grad")
```

Ein paar Millimeter und Grad Unterschied sind normal. Bei mehr als etwa 10 mm: im
Notebook `OVERWRITE_STEPS = ["coregistration"]` setzen und noch einmal versuchen.

## 6. Quellen im Gehirn berechnen (`notebooks/3_source_modeling`)

Führe diese Notebooks der Reihe nach aus, ohne etwas zu ändern:

1. `01_forward_solution`: Welches Signal würde jede Hirnstelle erzeugen?
2. `02_noise_covariance`: Wie stark rauscht das Gerät?
3. `03_inverse_operator`: die umgekehrte Rechnung, vom Signal zur Hirnstelle
4. `04_apply_inverse_evokeds`: Anwendung auf deine Daten
5. `05_morph_evoked_source_estimates_to_fsaverage`: Übertragung auf ein Standardgehirn

Danach im eigenen Notebook:

```python
%matplotlib qt
from pathlib import Path
import mne

project = Path.home() / "MEEG" / "meeg-pipeline" / "tutorial-project"
meg = project / "derivatives" / "meeg-pipeline" / "sub-01" / "meg"
stc = mne.read_source_estimate(
    meg / "source_estimates" / "sub-01_task-audvis_space-source_desc-leftauditorydspm-stc.h5",
    subject="sub-01",
)
brain = stc.plot(
    hemi="both", views="lateral", initial_time=0.09, size=(900, 600),
    subjects_dir=project / "derivatives" / "freesurfer" / "subjects",
)
```

Es öffnet sich ein drehbares Gehirn mit Zeitregler. **Das solltest du sehen:** Um 80
bis 100 ms leuchtet auf beiden Seiten die Gegend am oberen Rand des Schläfenlappens,
die Hörrinde. Mache davon einen **Screenshot**. Ersetze `leftauditory` durch
`leftvisual`, um die Sehrinde zu sehen.

## 7. Was du zurückschickst

1. Den Screenshot vom Gehirn und, wenn es klappt, von der Abbildung aus Abschnitt 4
2. Wie viele Kanäle hast du geändert, welche ICA-Komponenten markiert?
3. Die Ausgabe „Verschiebung … mm, Drehung … Grad“
4. Haben sich alle Fenster geöffnet (Rohdaten, Annotation, ICA, Koregistrierung, 3D-Gehirn)?
5. Fehlermeldungen als Text, mit Name des Notebooks
6. Was war unverständlich? Wo hättest du mehr Erklärung gebraucht?

Den Ordner `tutorial-project` kannst du nach der Rückmeldung löschen.

Weiter geht es mit [Tutorial 3: Gruppenanalyse](tutorial-3-gruppenanalyse.md).
