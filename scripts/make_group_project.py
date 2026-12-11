"""Build the project for tutorial 3: a group analysis of real subjects.

The data are the MEG recordings of the public OpenNeuro dataset ds000117
(Wakeman & Henson 2015, https://doi.org/10.1038/sdata.2015.1): subjects saw
famous, unfamiliar and scrambled faces. For every subject the script downloads
the requested runs (about 870 MB each), keeps the MEG channels, resamples to
275 Hz, joins the runs to one recording and deletes the download again.

Simplifications, acceptable for a tutorial but not for a real analysis: runs
are joined without compensating head movement between runs, no Maxwell filter
and no ICA are applied, and the anatomy is fsaverage scaled to the head points.

The script can be interrupted and started again with the same arguments:
finished subjects are skipped and partial downloads are continued.

Usage::

    python scripts/make_group_project.py [TARGET_DIR] --subjects 6 --runs 2
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import mne
import numpy as np
import pandas as pd

from meeg_pipeline.project import init_project

URL = "https://s3.amazonaws.com/openneuro.org/ds000117"
TASK = "faces"
SFREQ = 275.0
STIM_CHANNELS = [f"STI 00{i}" for i in range(1, 7)]
# Original trigger value -> index of the binary stim channel written to the recording.
# The pipeline reads channel 1, 2, 3 as event values 1 (famous), 2 (unfamiliar), 4 (scrambled).
TRIGGERS = {5: 0, 6: 0, 7: 0, 13: 1, 14: 1, 15: 1, 17: 2, 18: 2, 19: 2}
# The picture appears on the screen 34.5 ms after the trigger in this dataset.
STIMULUS_DELAY = 0.0345
EMPTY_ROOM_SESSIONS = ("19110112", "19110208", "19110217", "19110220", "19110308", "19110831", "19110912")


def _replace(text: str, old: str, new: str) -> str:
    """Replace exactly one occurrence so config edits fail loudly."""
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence of {old!r} in the config template.")
    return text.replace(old, new)


def _write_config(path: Path, subjects: list[str]) -> None:
    """Write the config for exactly these subjects from the pristine template copy."""
    template = path.with_name("local_template.txt")
    if not template.exists():
        shutil.copy2(path, template)
    text = template.read_text(encoding="utf-8")
    # Not every subject has an empty-room recording from the same day.
    text = _replace(text, "max_time_diff_hours: 24", "max_time_diff_hours: 10000")
    text = _replace(text, "    enabled: true\n    n_components: 0.99", "    enabled: false\n    n_components: 0.99")
    text = _replace(text, "tmin: -0.1\n  tmax: 0.6", "tmin: -0.2\n  tmax: 0.5")
    text = _replace(
        text, "definitions: {}", "definitions:\n    famous: [1]\n    unfamiliar: [2]\n    scrambled: [4]"
    )
    overrides = "  subjects:\n" + "".join(f'    "{s}":\n      mode: "scaled_template"\n' for s in subjects)
    text, count = re.subn(
        r'(anatomy:\n  mode: )"individual_mri"([^\n]*\n)',
        lambda m: f'{m.group(1)}"scaled_template"{m.group(2)}{overrides}',
        text,
    )
    if count != 1:
        raise ValueError("Could not set the anatomy mode in the config template.")
    text += f"""
stats:
  subjects: [{", ".join(f'"{s}"' for s in subjects)}]
  tmin: 0.10
  tmax: 0.25
  n_permutations: 500
  cluster_p_threshold: 0.01
  alpha: 0.05
  seed: 0
  n_jobs: 1
  parcellation: "aparc_sub"
  analyses:
    faces:
      kind: ttest
      terms:
        - {{task: {TASK}, condition: famous, weight: 0.5}}
        - {{task: {TASK}, condition: unfamiliar, weight: 0.5}}
        - {{task: {TASK}, condition: scrambled, weight: -1}}
"""
    path.write_text(text, encoding="utf-8")


def _fetch(relative: str, folder: Path, source: Path | None) -> Path:
    """Return a local copy of one dataset file; downloads are resumed after interruptions."""
    if source is not None:
        path = source / relative
        if not path.exists():
            raise SystemExit(f"File not found: {path}")
        return path

    target = folder / relative
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    errors = 0
    while True:
        have = part.stat().st_size if part.exists() else 0
        request = urllib.request.Request(f"{URL}/{relative}", headers={"Range": f"bytes={have}-"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                total = int(response.headers["Content-Range"].rsplit("/", 1)[1])
                with part.open("ab") as file:
                    while chunk := response.read(1 << 20):
                        file.write(chunk)
                        have += len(chunk)
                        errors = 0
                        print(f"\r  {target.name}: {have / 1e6:.0f} / {total / 1e6:.0f} MB", end="", flush=True)
            if have >= total:
                break
        except urllib.error.HTTPError as error:
            if error.code != 416:  # 416: the partial file is already complete
                raise SystemExit(f"\nDownload failed: {URL}/{relative}: {error}") from error
            break
        except OSError as error:
            errors += 1
            if errors > 5:
                raise SystemExit(
                    f"\nDownload interrupted: {error}\nStart the same command again to continue."
                ) from error
            time.sleep(5)
    print()
    part.replace(target)
    return target


def _load_meg(path: Path) -> mne.io.BaseRaw:
    raw = mne.io.read_raw_fif(path, allow_maxshield="yes", verbose="error")
    raw.pick("meg").load_data(verbose="error")
    # The anonymised dates (year 1911) are moved to 2011: dates before 1970 cause trouble on Windows.
    date = raw.info["meas_date"]
    if date.year < 1970:
        raw.set_meas_date(date.replace(year=date.year + 100))
    return raw


def _load_run(fif: Path, events_tsv: Path) -> mne.io.BaseRaw:
    raw = _load_meg(fif)
    raw.resample(SFREQ, verbose="error")
    events = pd.read_csv(events_tsv, sep="\t")
    stim = np.zeros((len(STIM_CHANNELS), raw.n_times))
    for onset, value in zip(events["onset"], pd.to_numeric(events["value"], errors="coerce")):
        channel = TRIGGERS.get(value)
        if channel is not None:
            start = int(round((onset + STIMULUS_DELAY) * raw.info["sfreq"]))
            stim[channel, start : start + 3] = 1
    info = mne.create_info(STIM_CHANNELS, raw.info["sfreq"], "stim")
    stim_raw = mne.io.RawArray(stim, info, first_samp=raw.first_samp, verbose="error")
    return raw.add_channels([stim_raw], force_update_info=True)


def _make_recording(subject: str, n_runs: int, target: Path, downloads: Path, source: Path | None) -> None:
    meg = f"sub-{subject}/ses-meg/meg/sub-{subject}_ses-meg_task-facerecognition"
    raws, files = [], []
    for run in range(1, n_runs + 1):
        events = _fetch(f"{meg}_run-{run:02d}_events.tsv", downloads, source)
        fif = _fetch(f"{meg}_run-{run:02d}_meg.fif", downloads, source)
        raws.append(_load_run(fif, events))
        files.append(fif)
    raw = mne.concatenate_raws(raws, on_mismatch="ignore", verbose="error")
    # The markers MNE adds where runs are joined would be imported as events.
    raw.set_annotations(None)

    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name("partial_raw.fif")
    raw.save(partial, overwrite=True, verbose="error")
    del raw, raws
    if source is None:
        for fif in files:
            fif.unlink()
    partial.replace(target)


def _make_empty_room(recordings: list[Path], target: Path, downloads: Path, source: Path | None) -> None:
    """Add the empty-room recording closest in time to each subject."""
    sessions = pd.to_datetime(list(EMPTY_ROOM_SESSIONS)) + pd.DateOffset(years=100)
    needed = set()
    for recording in recordings:
        date = pd.Timestamp(mne.io.read_info(recording, verbose="error")["meas_date"]).tz_localize(None)
        needed.add(EMPTY_ROOM_SESSIONS[int(np.argmin(np.abs(sessions - date)))])

    root = target / "sourcedata" / "emptyroom"
    for placeholder in root.glob("ses-YYYYMMDD"):
        if not any(placeholder.iterdir()):
            placeholder.rmdir()
    for session in sorted(needed):
        folder = root / f"ses-{int(session[:4]) + 100}{session[4:]}"
        if (folder / "emptyroom_raw.fif").exists():
            continue
        print(f"empty room {session}")
        name = f"sub-emptyroom/ses-{session}/meg/sub-emptyroom_ses-{session}_task-noise_meg.fif"
        fif = _fetch(name, downloads, source)
        raw = _load_meg(fif).resample(SFREQ, verbose="error")
        folder.mkdir(parents=True, exist_ok=True)
        raw.save(folder / "emptyroom_raw.fif", overwrite=True, verbose="error")
        del raw
        if source is None:
            fif.unlink()


def make_group_project(target: Path, n_subjects: int, n_runs: int, source: Path | None = None) -> Path:
    target = Path(target).resolve()
    downloads = target / "downloads"
    subjects = [f"{i:02d}" for i in range(1, n_subjects + 1)]
    config_path = target / "configs" / "local.yaml"
    if not config_path.exists():
        init_project(target.name, base_dir=target.parent, modality="meg", anatomy="individual_mri")

    # Remember the number of runs, so that a later call cannot mix recordings of different length.
    runs_file = target / "configs" / "n_runs.txt"
    if runs_file.exists() and int(runs_file.read_text()) != n_runs:
        raise SystemExit(
            f"{target} was started with --runs {runs_file.read_text().strip()}. Use the same number or a new folder."
        )
    runs_file.write_text(str(n_runs))
    _write_config(config_path, subjects)

    recordings = []
    for subject in subjects:
        recording = target / "sourcedata" / f"sub-{subject}" / "meg" / f"task-{TASK}" / f"sub-{subject}_raw.fif"
        recordings.append(recording)
        if recording.exists():
            print(f"sub-{subject}: already there")
            continue
        print(f"sub-{subject} ({n_runs} run(s))")
        _make_recording(subject, n_runs, recording, downloads, source)
    _make_empty_room(recordings, target, downloads, source)

    subjects_dir = target / "derivatives" / "freesurfer" / "subjects"
    subjects_dir.mkdir(parents=True, exist_ok=True)
    fsaverage = Path(mne.datasets.fetch_fsaverage(verbose=False))
    shutil.copytree(fsaverage, subjects_dir / "fsaverage", dirs_exist_ok=True)
    shutil.rmtree(downloads, ignore_errors=True)

    print(f"\nGroup project created: {target}")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", nargs="?", default="group-project", type=Path)
    parser.add_argument("--subjects", type=int, default=6, choices=range(3, 17), metavar="3-16")
    parser.add_argument("--runs", type=int, default=2, choices=range(1, 7), metavar="1-6")
    parser.add_argument("--source", type=Path, help="Existing local copy of ds000117 instead of downloading.")
    args = parser.parse_args(argv)
    make_group_project(args.target, args.subjects, args.runs, args.source)
    return 0


if __name__ == "__main__":
    sys.exit(main())
