"""Build the project for tutorial 2: one subject with individual MRI anatomy.

The subject is the public MNE sample subject: the full auditory/visual
recording (``sample_audvis_raw.fif``), an empty-room recording, and the
subject's own FreeSurfer reconstruction, which ships with the dataset. The
FreeSurfer steps that need a FreeSurfer installation (``recon-all``, watershed
BEM, dense scalp surfaces) are already prepared here, exactly as if they had
been run on a Mac or Linux machine and copied over. So everything after that,
including coregistration and source modeling with the individual anatomy,
also runs on Windows.

ICA is switched on, so the interactive steps (bad channels, artifact
annotation, ICA, coregistration) are part of the workflow. The coregistration
transform that comes with the dataset is copied to ``reference/`` so the
result of the manual coregistration can be compared with it.

No participant data is involved; everything is downloaded from the MNE
dataset servers on first use (about 1.7 GB, shared with
``make_test_project.py`` and cached in ``~/mne_data``).

Usage::

    python scripts/make_tutorial_project.py [TARGET_DIR]
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import sys
import warnings
from pathlib import Path

import mne

from meeg_pipeline.project import init_project

SUBJECT = "01"
TASK = "audvis"
SAMPLE_SUBJECT = "sample"


def _replace(text: str, old: str, new: str) -> str:
    """Replace exactly one occurrence so config edits fail loudly."""
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence of {old!r} in the config template.")
    return text.replace(old, new)


def _write_config(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    # Sample data: US power line; the empty-room file was recorded three days later.
    text = _replace(text, "notch_freqs: [50]", "notch_freqs: [60]")
    text = _replace(text, "max_time_diff_hours: 24", "max_time_diff_hours: 100")
    text = _replace(text, "tmin: -0.1\n  tmax: 0.6", "tmin: -0.2\n  tmax: 0.5")
    text = _replace(
        text,
        "definitions: {}",
        "definitions:\n"
        "    left_auditory: [1]\n"
        "    right_auditory: [2]\n"
        "    left_visual: [3]\n"
        "    right_visual: [4]",
    )
    # A small, fast ICA: few enough components to look at every one of them.
    text = _replace(text, "n_components: 0.99", "n_components: 30")
    text = _replace(text, "decim: null", "decim: 3")
    path.write_text(text, encoding="utf-8")


def _prepare_freesurfer_subject(sample_subjects_dir: Path, subjects_dir: Path) -> Path:
    """Copy the sample reconstruction as ``sub-01`` and add the FreeSurfer-made BEM inputs."""
    fs_subject = f"sub-{SUBJECT}"
    target = subjects_dir / fs_subject
    shutil.copytree(
        sample_subjects_dir / SAMPLE_SUBJECT,
        target,
        ignore=shutil.ignore_patterns("*-src.fif", "*-bem.fif", "*-bem-sol.fif", "*-head.fif", "flash", "tmp"),
    )
    bem_dir = target / "bem"

    # Watershed BEM surfaces (normally from mne watershed_bem, which needs FreeSurfer).
    watershed_dir = bem_dir / "watershed"
    watershed_dir.mkdir(exist_ok=True)
    for surface in ("inner_skull", "outer_skull", "outer_skin"):
        shutil.copy2(bem_dir / f"{surface}.surf", watershed_dir / f"{fs_subject}_{surface}_surface")

    # Dense scalp surfaces (normally from mne make_scalp_surfaces, which needs FreeSurfer's
    # mkheadsurf). The sample subject already contains the mkheadsurf output (surf/lh.seghead),
    # so only the MNE part runs here; MNE only checks that FREESURFER_HOME is set.
    old_home = os.environ.get("FREESURFER_HOME")
    os.environ["FREESURFER_HOME"] = old_home or str(subjects_dir)
    try:
        with warnings.catch_warnings():
            # The scalp surface of the sample subject is not perfectly closed, which does not matter here.
            warnings.filterwarnings("ignore", message="Surface outer skin")
            mne.bem.make_scalp_surfaces(
                fs_subject,
                subjects_dir=subjects_dir,
                force=True,
                overwrite=True,
                reuse_seghead=True,
                verbose=False,
            )
    finally:
        if old_home is None:
            os.environ.pop("FREESURFER_HOME", None)
    return target


def make_tutorial_project(target: Path) -> Path:
    for module in ("nibabel", "pyvista", "vtk"):
        if importlib.util.find_spec(module) is None:
            raise SystemExit(f'{module} is missing. Run: pip install -e ".[dev,qt]"')
    target = Path(target).resolve()
    if (target / "configs" / "local.yaml").exists():
        raise SystemExit(f"{target} already is a project. Choose a new folder or delete it first.")

    data_path = Path(mne.datasets.sample.data_path(verbose=False))
    sample = data_path / "MEG" / "sample"

    init_project(target.name, base_dir=target.parent, modality="meg", anatomy="individual_mri")
    _write_config(target / "configs" / "local.yaml")

    raw_dir = target / "sourcedata" / f"sub-{SUBJECT}" / "meg" / f"task-{TASK}"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw = mne.io.read_raw_fif(sample / "sample_audvis_raw.fif", preload=False, verbose=False)
    raw.save(raw_dir / f"sub-{SUBJECT}_task-{TASK}_raw.fif", overwrite=True, verbose=False)
    print(f"sub-{SUBJECT}: full sample recording ({raw.times[-1]:.0f} s)")

    erm = mne.io.read_raw_fif(sample / "ernoise_raw.fif", preload=False, verbose=False)
    erm_dir = target / "sourcedata" / "emptyroom" / f"ses-{erm.info['meas_date'].strftime('%Y%m%d')}"
    erm_dir.mkdir(parents=True, exist_ok=True)
    for placeholder in (target / "sourcedata" / "emptyroom").glob("ses-YYYYMMDD"):
        if not any(placeholder.iterdir()):
            placeholder.rmdir()
    erm.save(erm_dir / "emptyroom_raw.fif", overwrite=True, verbose=False)

    subjects_dir = target / "derivatives" / "freesurfer" / "subjects"
    subjects_dir.mkdir(parents=True, exist_ok=True)
    print("Copying the FreeSurfer reconstruction of the sample subject ...")
    _prepare_freesurfer_subject(data_path / "subjects", subjects_dir)
    # Download once into the MNE data folder (~/mne_data), then copy into the project.
    fsaverage = Path(mne.datasets.fetch_fsaverage(verbose=False))
    shutil.copytree(fsaverage, subjects_dir / "fsaverage", dirs_exist_ok=True)

    reference_dir = target / "reference"
    reference_dir.mkdir(exist_ok=True)
    shutil.copy2(sample / "sample_audvis_raw-trans.fif", reference_dir / "sample_audvis_raw-trans.fif")

    print(f"\nTutorial project created: {target}")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", nargs="?", default="tutorial-project", type=Path)
    args = parser.parse_args(argv)
    make_tutorial_project(args.target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
