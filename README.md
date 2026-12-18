<h1 align="center">Surface Source Space</h1>

<p align="center">
  Computes a cortical surface source space from a FreeSurfer reconstruction with MNE-Python setup_source_space and outputs src.fif with a QC report.
</p>

<p align="center">
  <a href="https://github.com/brainlife/abcd-spec"><img src="https://img.shields.io/badge/ABCD_Spec-v1.1-green.svg" alt="ABCD Spec v1.1"></a>
  <a href="https://doi.org/10.25663/brainlife.app.900"><img src="https://img.shields.io/badge/Brainlife-brainlife.app.900-blue.svg" alt="Run on brainlife.io"></a>
  <a href="license.txt"><img src="https://img.shields.io/badge/License-AGPL--3.0-lightgrey.svg" alt="License"></a>
</p>

## At a glance

<!-- brainlife-app:begin (generated from the App manifest; edit the manifest, not this block) -->

> **Computes a cortical surface source space from a FreeSurfer reconstruction with MNE-Python setup_source_space and outputs src.fif with a QC report.**

Places candidate dipole sources on a FreeSurfer cortical surface (`white` by default) at the chosen spacing (e.g. `oct6`, 4098 sources per hemisphere) with `mne.setup_source_space`, optionally adding distance and patch information. The source space is written to `src.fif` and re-read with `mne.read_source_spaces` before the App reports success. The source points are then rendered on the MRI as a middle-slice thumbnail and, in `report.html`, as full coronal, axial and sagittal slice series with the white surface and the source points (`mne.viz.plot_bem(src=...)`); the run messages and the thumbnail are also written to `product.json`. Use it to prepare the source space for an MEG/EEG forward model. It needs a FreeSurfer recon-all subject directory and a FreeSurfer license.

| | |
|---|---|
| **Inputs** | `neuro/freesurfer` · `neuro/meg/fif` (BEM, optional) |
| **Outputs** | `raw` (tag `source_space`) · `generic/image/png` · `report/html` |
| **Container** | `brainlifemeeg/mne-freesurfer:1.12.1-7.4.1` |
| **Resources** | 1 CPU · 40 GB memory · 4 h walltime |
| **Requires** | `FS_LICENSE` (or `FREESURFER_LICENSE`) |
| **Run it** | [doi.org/10.25663/brainlife.app.900](https://doi.org/10.25663/brainlife.app.900) |

#### Inputs

| Input | Datatype | Required | Description |
|---|---|---|---|
| `output` | `neuro/freesurfer` | yes | FreeSurfer subject directory produced by recon-all (filled in automatically on brainlife.io). Its parent directory is used as `subjects_dir` and its name as `subject`, unless those are set. |
| `fif` | `neuro/meg/fif` | no | BEM model or solution of the same subject (e.g. from make-bem). Used only for the figures: its surfaces are drawn with the source points, and the number of source points outside its inner skull is reported. |
| `freesurfer` | `neuro/freesurfer` | no | The same directory, for local runs; takes precedence over `output` when both are set. |

#### Outputs

| Output | Datatype | Description |
|---|---|---|
| `out_dir` | `raw` (tag `source_space`) | Surface source space (`src.fif`) for use by forward-model Apps. |
| `out_figs` | `generic/image/png` | Coronal/axial/sagittal middle-slice thumbnail with the source points overlaid on the MRI (`source_space_thumb.png`). |
| `out_report` | `report/html` | HTML QC report (`report.html`): source points on coronal, axial and sagittal MRI slices, with the BEM surfaces of the `fif` input when given. |

<details>
<summary><b>Parameters</b> (5)</summary>

| Parameter | Type | Default | Description |
|---|---|---|---|
| `spacing` | string | `oct6` | Source density: `oct6` (4098 sources/hemisphere), `oct5` (1026), `oct4` (258, testing only), `ico5` (10242), `all` (all vertices, very slow), or a number such as `10` for an approximate grid spacing in mm. Blank uses `oct6`. |
| `surface` | string | `white` | FreeSurfer surface to place the sources on. Blank uses `white`. |
| `add_dist` | enum | `False` | Distance and patch information: `False` (none, fastest), `True` (full distance and patch information, needs scikit-learn) or `patch` (patch information only, needs SciPy). Blank uses `False`. |
| `subjects_dir` | string | derived from the input directory (required if there is none) | FreeSurfer `SUBJECTS_DIR`. Only needed to override the value derived from the input directory. |
| `subject` | string | derived from the input directory (required if there is none) | FreeSurfer subject name. Only needed to override the value derived from the input directory. |

</details>

<!-- brainlife-app:end -->

## Running the App

### On brainlife.io

Open the App at [doi.org/10.25663/brainlife.app.900](https://doi.org/10.25663/brainlife.app.900), choose the FreeSurfer reconstruction (`neuro/freesurfer`, config key `output`) from your project, optionally the BEM of the same subject (`fif`, to see it in the figures), set `spacing` and `add_dist` if needed, and press **Execute**. The source space is saved to your project as `raw` (tag `source_space`).

### Locally

You need [Singularity/Apptainer](https://apptainer.org/) (the App runs in `brainlifemeeg/mne-freesurfer:1.12.1-7.4.1`) and a FreeSurfer license: `main` reads it from `FREESURFER_LICENSE` (the license text) or `FS_LICENSE` (the path to the license file) and stops if neither is set.

1. Clone this repository:

   ```bash
   git clone --recurse-submodules --branch v1.0 https://github.com/BrainlifeMEEG/source-space.git
   cd source-space
   ```

2. Create `config.json` with the path to the FreeSurfer subject directory and the parameters:

   ```json
   {
       "output": "/path/to/subjects/sub-01",
       "spacing": "oct6",
       "add_dist": "False"
   }
   ```

3. Point `FS_LICENSE` at your license file and run `./main`:

   ```bash
   export FS_LICENSE=/path/to/license.txt
   ./main
   ```

## Configuration Parameters

| key | type | default | description |
|---|---|---|---|
| `output` | string | required (or `freesurfer`, or both `subjects_dir` and `subject`) | Path to the FreeSurfer subject directory; set by brainlife.io from the `neuro/freesurfer` input. |
| `freesurfer` | string | none | Same as `output` for local runs; takes precedence over it when both are set. |
| `fif` | string | none | BEM model or solution file (or a directory holding exactly one `.fif`), from the `neuro/meg/fif` input. Drawn in the figures only (its surfaces are written, in MRI coordinates, to a plotting copy of the subject); an unreadable file, or one not in MRI coordinates, stops the App. Without it, the figures show whatever BEM surfaces the FreeSurfer subject's `bem/` folder already holds. |
| `subjects_dir` | string | derived from the input directory | Path to the FreeSurfer `SUBJECTS_DIR`: the parent of the input directory. Only needed to override that value. |
| `subject` | string | derived from the input directory | FreeSurfer subject name: the name of the input directory. Only needed to override that value. |
| `spacing` | string | `oct6` | Source density. `oct6` = 4098 sources/hemisphere (recommended), `oct5` = 1026, `oct4` = 258 (testing only), `ico5` = 10242 (high density), `all` = all vertices (~150k/hemisphere, very slow), or a number (e.g. `"10"`) for an approximate grid spacing in mm. Passed to `mne.setup_source_space(spacing=...)`. Blank uses `oct6`. |
| `surface` | string | `white` | FreeSurfer surface (`surf/lh.<surface>`, `surf/rh.<surface>`) to place the sources on. Passed to `mne.setup_source_space(surface=...)`. Not exposed as a brainlife.io parameter, so runs on the platform always use `white`; can be set in `config.json` for local runs. Blank uses `white`. |
| `add_dist` | enum | `False` | Whether to add distance/patch information. `False` = fastest, none (also `false`, `0`, `none` and blank); `True` = full distance and patch information, slowest, needs scikit-learn (also `true`, `1`); `patch` = patch information only, needs SciPy. Any other string is passed to `mne.setup_source_space(add_dist=...)` as is. |

## Local Testing

With MNE-Python and FreeSurfer available in your environment (for instance inside the container image named above), run `main.py` directly. `FREESURFER_HOME` defaults to `/usr/local/freesurfer` when unset.

```bash
# Update config.json with the FreeSurfer subject directory and parameters
python3 main.py
```

## Technical Details

The image contains FreeSurfer 7.4.1 and MNE-Python 1.12.1. A missing or unreadable FreeSurfer directory, a failed source-space computation or a failed write ends the run with a clean error: the message goes to stderr and to `product.json`, and the exit status is 1. Failures while drawing the QC views or saving the report are recorded in `product.json` as warnings and do not discard `src.fif`.

## Pipeline Position

```
freesurfer-MEEG
      │
      └──→ source-space  (src.fif)
                  │
                  └──→ forward
```

`make-bem` and `coreg` run in parallel with this app; all three feed into `forward`.

## Citing

If you use this App, please cite it, the software it builds on and brainlife.io:

- Surface Source Space. brainlife.io App. [doi:10.25663/brainlife.app.900](https://doi.org/10.25663/brainlife.app.900)
- Gramfort A, et al. MEG and EEG data analysis with MNE-Python. Front Neurosci 7(267):1-13 (2013). [doi:10.3389/fnins.2013.00267](https://doi.org/10.3389/fnins.2013.00267)
- Fischl. FreeSurfer. *NeuroImage* 62:774-781 (2012). [doi:10.1016/j.neuroimage.2012.01.021](https://doi.org/10.1016/j.neuroimage.2012.01.021)
- Hayashi S, Caron BA, Heinsfeld AS, et al. brainlife.io: a decentralized and open-source cloud platform to support neuroscience research. *Nature Methods* 21:809–813 (2024). [doi:10.1038/s41592-024-02237-2](https://doi.org/10.1038/s41592-024-02237-2)
- Avesani P, McPherson B, Hayashi S, et al. The open diffusion data derivatives, brain data upcycling via integrated publishing of derivatives and reproducible open cloud services. *Scientific Data* 6:69 (2019). [doi:10.1038/s41597-019-0073-y](https://doi.org/10.1038/s41597-019-0073-y)

## Authors

- Maximilien Chaumon (https://github.com/dnacombo)
- Anandapadmanabhan Unnikrishnan (https://github.com/obVdo)

## Funding

[![Wellcome-226486/Z/22/Z](https://img.shields.io/badge/Wellcome-226486%2FZ%2F22%2FZ-purple.svg)](https://wellcome.org/)
[![NIH-NINDS-U24NS140384](https://img.shields.io/badge/NIH_NINDS-U24NS140384-green.svg)](https://reporter.nih.gov/project-details/11261037)
[![NIH-NINDS-UM1NS132207](https://img.shields.io/badge/NIH_NINDS-UM1NS132207-green.svg)](https://reporter.nih.gov/project-details/11411328)
[![NIH-NIBIB-R01EB029272](https://img.shields.io/badge/NIH_NIBIB-R01EB029272-green.svg)](https://reporter.nih.gov/project-details/10262925)
[![NIH-NIBIB-R01EB030896](https://img.shields.io/badge/NIH_NIBIB-R01EB030896-green.svg)](https://reporter.nih.gov/project-details/10428625)
[![NIH-NIMH-R01MH126699](https://img.shields.io/badge/NIH_NIMH-R01MH126699-green.svg)](https://reporter.nih.gov/project-details/10460628)
[![NIH-NIDCD-R01DC020088](https://img.shields.io/badge/NIH_NIDCD-R01DC020088-green.svg)](https://reporter.nih.gov/project-details/11140284)
[![NSF-BCS-1734853](https://img.shields.io/badge/NSF_BCS-1734853-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1734853)
[![NSF-BCS-2203524](https://img.shields.io/badge/NSF_BCS-2203524-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2203524)
[![NSF-IIS-1636893](https://img.shields.io/badge/NSF_IIS-1636893-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1636893)
[![NSF-OAC-2148729](https://img.shields.io/badge/NSF_OAC-2148729-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2148729)
[![NSF-IIS-1912270](https://img.shields.io/badge/NSF_IIS-1912270-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1912270)
[![NSF-IIS-2148700](https://img.shields.io/badge/NSF_IIS-2148700-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2148700)
[![NSF-OAC-1916518](https://img.shields.io/badge/NSF_OAC-1916518-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1916518)
[![ANR-20-NEUC-0004](https://img.shields.io/badge/ANR-20--NEUC--0004-orange.svg)](https://anr.fr/Project-ANR-20-NEUC-0004/)

<sub>brainlife.io, which runs this App, is publicly funded by Wellcome, the U.S. National Institutes of Health and the U.S. National Science Foundation; acknowledging that support helps keep it running. These Apps were also supported by the French Agence Nationale de la Recherche (ANR-20-NEUC-0004).</sub>

## License

Copyright (c) 2026 MEEG Brainlife team. Licensed under AGPL-3.0, see [license.txt](license.txt).
