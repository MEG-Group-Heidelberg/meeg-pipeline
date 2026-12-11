# Tutorial 3: Eine Gruppe analysieren

In [Tutorial 2](tutorial-2-einzelanalyse.md) ging es um eine Person. Jetzt die
Frage, um die es in Studien meist geht: **Gibt es einen Effekt, der sich über mehrere
Personen hinweg zeigt?**

**Daten:** Der öffentliche Datensatz [OpenNeuro ds000117](https://openneuro.org/datasets/ds000117)
(Wakeman & Henson, 2015). Die Personen sahen berühmte Gesichter, unbekannte Gesichter
und verwürfelte Bilder.

**Frage:** Reagiert das Gehirn auf Gesichter anders als auf verwürfelte Bilder?
Aus der Forschung bekannt ist eine stärkere Antwort auf Gesichter nach etwa 170 ms
(die „M170“), unten am Übergang von Hinterhaupts- zu Schläfenlappen.

---

## 1. Variante wählen

| Variante | Download | Freier Speicher | Wofür |
| --- | --- | --- | --- |
| **A: 6 Personen, 2 Durchgänge** (Standard) | ca. 11 GB | ca. 25 GB | zum Testen der Pipeline |
| B: 4 Personen, 6 Durchgänge | ca. 21 GB | ca. 30 GB | viele Reize pro Person, **kann aber nicht signifikant werden** (siehe 5) |
| C: 16 Personen, 2 Durchgänge | ca. 28 GB | ca. 55 GB | aussagekräftigstes Ergebnis |

**Nimm A**, wenn nichts anderes vereinbart ist. Die Speicherangaben sind Schätzungen.
Der Rechner braucht mindestens 8 GB Arbeitsspeicher, für B besser 16 GB.

**Zeitbedarf:** etwa 1 Stunde eigene Arbeit. Download und Berechnung laufen nebenher
und können mehrere Stunden dauern. Stelle in den Energieoptionen ein, dass der Rechner
nicht in den Ruhezustand geht.

## 2. Pipeline aktualisieren

```powershell
cd ~\MEEG\meeg-pipeline
~\MEEG\.venv\Scripts\Activate.ps1
git pull
pip install -e ".[dev,qt]"
```

## 3. Daten laden und Projekt anlegen

Nur **eine** Zeile ausführen:

```powershell
# Variante A
python scripts/make_group_project.py group-project --subjects 6 --runs 2

# Variante B
python scripts/make_group_project.py group-project --subjects 4 --runs 6

# Variante C
python scripts/make_group_project.py group-project --subjects 16 --runs 2
```

Das Skript lädt die Daten Person für Person, verkleinert sie und löscht die großen
Originale wieder. Am Ende steht `Group project created: ...`.

**Abgebrochen?** Einfach denselben Befehl noch einmal starten. Fertige Personen werden
übersprungen, angefangene Downloads fortgesetzt. Den Ordner nicht löschen.

## 4. Alle Personen berechnen

Die Schritte aus Tutorial 2 für jede Person einzeln anzuklicken wäre mühsam. Deshalb
laufen sie hier automatisch:

```powershell
python scripts/smoke_test.py group-project --keep-going --skip 07_extract
```

(`--skip 07_extract` lässt einen langen Schritt weg, den wir nicht brauchen.)

Am Ende sollte stehen: `RESULT: all 15 steps passed.` Steht dort
`... steps FAILED`, schicke mir `group-project\smoke_test_report.md` und warte mit dem Rest.

## 5. Statistik verstehen und ansehen

Öffne den Ordner `group-project` in deinem Notebook-Programm und führe
`notebooks/6_group_statistics/01_source_cluster_tests.ipynb` aus. Die Ergebnisse sind
schon berechnet und werden nur angezeigt.

**Was hier gerechnet wurde**

1. Für jede Person: Aktivität bei Gesichtern **minus** Aktivität bei verwürfelten
   Bildern, an jeder Hirnstelle, 100 bis 250 ms nach dem Bild.
2. Benachbarte Stellen mit ähnlichem Unterschied werden zu **Clustern** zusammengefasst.
3. **Permutationstest:** Gäbe es keinen Effekt, wäre das Vorzeichen des Unterschieds
   bei jeder Person Zufall. Also werden die Vorzeichen oft zufällig vertauscht und
   jedes Mal das größte Cluster notiert. Nur wenn das echte Cluster größer ist als
   fast alle zufälligen, gilt es als signifikant (p < 0,05).

**Wichtig: die Anzahl der Personen.** Bei wenigen Personen gibt es nur wenige
Vorzeichen-Kombinationen. Deshalb kann der p-Wert nicht beliebig klein werden:

| Personen | kleinstmöglicher p-Wert ungefähr |
| --- | --- |
| 4 | 0,125 (nie signifikant) |
| 6 | 0,03 |
| 16 | unter 0,01 |

„Nicht signifikant“ heißt hier also **nicht**, dass die Pipeline falsch rechnet.

In der Tabelle „Clusters“ stehen nur signifikante Cluster: p-Wert (`p_value`),
Zeitraum (`tmin_s`, `tmax_s`) und Hirnregionen (`labels`). Sie kann leer sein. Im
letzten Bild liegt ein Cluster (rote Linie) rechts der gestrichelten Linie, wenn es
signifikant ist.

## 6. Gruppenmittel auf dem Gehirn

In einem neuen Notebook:

```python
%matplotlib qt
from pathlib import Path
import mne
from meeg_pipeline.config import load_config
from meeg_pipeline.stats import load_subject_effects

project = Path.home() / "MEEG" / "meeg-pipeline" / "group-project"
config = load_config(project / "configs" / "local.yaml")
effects = load_subject_effects(config, config.stats.analyses["faces"])
print("Personen:", effects.subjects)

mean = mne.SourceEstimate(
    effects.data.mean(axis=0).T, effects.vertices, effects.tmin, effects.tstep, subject="fsaverage"
)
brain = mean.plot(
    hemi="both", views="ventral", initial_time=0.17, size=(900, 600),
    subjects_dir=config.freesurfer.subjects_dir,
)
```

Du siehst das Gehirn von unten. Warme Farben: stärkere Aktivität bei Gesichtern, kalte
Farben: stärkere bei verwürfelten Bildern. Schiebe den Zeitregler. Findest du um 170 ms
warme Farben unten am Übergang von Hinterhaupts- zu Schläfenlappen? Mache einen
**Screenshot**, auch wenn es anders aussieht.

## 7. Was du zurückschickst

1. `group-project\smoke_test_report.md`
2. Die Datei, die auf `_clusters.tsv` endet, aus
   `group-project\derivatives\meeg-pipeline\group\stats\faces\`
3. Den Screenshot aus Abschnitt 6
4. Welche Variante, wie lange haben Schritt 3 und Schritt 4 gedauert?
5. In eigenen Worten, zwei bis drei Sätze: Was ist herausgekommen?
6. Fehlermeldungen als Text und unklare Stellen

Den Ordner `group-project` kannst du nach der Rückmeldung löschen.

---

**Vereinfachungen in diesem Tutorial:** Keine ICA, keine Maxwell-Filterung, kein
Ausgleich von Kopfbewegungen zwischen den Durchgängen, und statt der echten MRTs ein
angepasstes Standardgehirn. Für eine echte Studie würde man das anders machen; die
Ergebnisse sind deshalb nur zum Üben gedacht.
