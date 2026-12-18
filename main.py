"""
app-source-space-v2: Compute surface-based source space from FreeSurfer output.

Inputs : FreeSurfer subject directory (from recon-all).
Outputs: src.fif (candidate source locations on cortical surface).
"""

import os
import sys
import numpy as np

# Set up FreeSurfer environment
if not os.environ.get('FREESURFER_HOME'):
    os.environ['FREESURFER_HOME'] = '/usr/local/freesurfer'
fs_home = os.environ['FREESURFER_HOME']
os.environ['PATH'] = os.path.join(fs_home, 'bin') + ':' + os.environ.get('PATH', '')

# Resolve brainlife_utils — try local copy first, then parent monorepo
app_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(app_dir)
for search_path in [app_dir, parent_dir]:
    if os.path.isdir(os.path.join(search_path, 'brainlife_utils')):
        sys.path.insert(0, search_path)
        break

from brainlife_utils import (
    setup_matplotlib_backend,
    load_config,
    ensure_output_dirs,
    add_info_to_product,
    add_image_to_product,
    create_product_json,
    exit_with_error,
)

setup_matplotlib_backend()
import matplotlib.pyplot as plt

import mne
from mne.io.constants import FIFF

mne.set_log_level('WARNING')

# == SETUP ==
ensure_output_dirs('out_dir', 'out_figs', 'out_report')
product_items = []

# == LOAD CONFIG ==
config = load_config()

# == RESOLVE FREESURFER DIRECTORY ==
fs_path      = config.get('freesurfer') or config.get('output')
subjects_dir = config.get('subjects_dir')
subject      = config.get('subject')

if fs_path and os.path.isdir(fs_path):
    fs_path = os.path.abspath(fs_path)
    if not subjects_dir:
        subjects_dir = os.path.dirname(fs_path)
    if not subject:
        subject = os.path.basename(fs_path)

if not subjects_dir or not subject:
    add_info_to_product(
        product_items,
        "FATAL: No FreeSurfer directory found. "
        "Set 'freesurfer' in config.json to the subject's FreeSurfer directory.",
        "error"
    )
    create_product_json(product_items)
    sys.exit(1)

if not os.path.isdir(os.path.join(subjects_dir, subject)):
    add_info_to_product(
        product_items,
        f"FATAL: FreeSurfer subject directory not found: "
        f"{os.path.join(subjects_dir, subject)}",
        "error"
    )
    create_product_json(product_items)
    sys.exit(1)

add_info_to_product(product_items, f"Subject: {subject}", "info")

# == OPTIONAL BEM (only drawn in the figures) ==
# A BEM model or solution (e.g. from make-bem) is not part of the source space; it
# is read only to draw its surfaces with the source points, so the figures show the
# head model the forward model will use. mne.viz.plot_bem reads surfaces from
# <subject>/bem, so they are written (MRI coordinates, mm) to a plotting copy of the
# subject with its own bem/ and links to mri/ and surf/.
bem_file = config.get('fif') or None
bem_surfs = None
if bem_file:
    if os.path.isdir(bem_file):
        _c = [os.path.join(bem_file, f) for f in sorted(os.listdir(bem_file)) if f.endswith('.fif')]
        if len(_c) != 1:
            exit_with_error(product_items, f"FATAL: expected one .fif file in the BEM input "
                            f"{bem_file}, found {len(_c)}.")
        bem_file = _c[0]
    try:
        bem_surfs = mne.read_bem_surfaces(bem_file)
    except Exception as e:
        exit_with_error(product_items, f"FATAL: could not read the BEM input {bem_file}: {e}")

# == PARAMETERS ==
# spacing options:
#   'oct6' → 4098 sources/hemi  (recommended)
#   'oct5' → 1026 sources/hemi  (faster)
#   'oct4' →  258 sources/hemi  (testing only)
#   'ico5' → 10242 sources/hemi (high density)
#   'all'  → all vertices (~150k/hemi, very slow)
#   '10'   → ~10mm grid spacing (distance-based, integer as string)
spacing_raw = config.get('spacing') or 'oct6'
# If user entered a number (mm distance), convert to int so MNE accepts it
try:
    spacing = int(spacing_raw)
except (ValueError, TypeError):
    spacing = spacing_raw  # keep as string ('oct6', 'ico5', etc.)
surface = config.get('surface') or 'white'

# add_dist: False = no distance/patch info (fastest, avoids scikit-learn)
#           'patch' = patch info only (needs SciPy >=1.3, recommended)
#           True = full distance + patch (slowest, needs scikit-learn)
add_dist_raw = config.get('add_dist') or 'false'
if add_dist_raw in (True, 'true', 'True', '1'):
    add_dist = True
elif add_dist_raw in (False, 'false', 'False', '0', 'none', 'None', ''):
    add_dist = False
else:
    add_dist = add_dist_raw  # 'patch' or other string passed directly

add_info_to_product(
    product_items,
    f"Source space parameters: spacing={spacing} | surface={surface} | add_dist={add_dist}",
    "info"
)

# == COMPUTE SOURCE SPACE ==
try:
    src = mne.setup_source_space(
        subject,
        spacing=spacing,
        surface=surface,
        subjects_dir=subjects_dir,
        add_dist=add_dist
    )
    n_sources = sum(s['nuse'] for s in src)
    add_info_to_product(
        product_items,
        f"Source space: {n_sources} sources total "
        f"({src[0]['nuse']} left + {src[1]['nuse']} right hemisphere)",
        "info"
    )
except Exception as e:
    add_info_to_product(product_items, f"FATAL: Source space setup failed: {e}", "error")
    create_product_json(product_items)
    sys.exit(1)

# == SAVE SOURCE SPACE ==
src_path = os.path.join('out_dir', 'src.fif')
try:
    mne.write_source_spaces(src_path, src, overwrite=True)
    # Spec requires the written file to load with its MNE reader before
    # success is reported, so a truncated or corrupt write fails here
    # rather than three apps downstream.
    mne.read_source_spaces(src_path)
    add_info_to_product(product_items, f"Saved: {src_path}", "info")
except Exception as e:
    add_info_to_product(product_items, f"FATAL: Could not save source space: {e}", "error")
    create_product_json(product_items)
    sys.exit(1)

# == BEM SURFACES FOR THE FIGURES ==
plot_subjects_dir = subjects_dir
if bem_surfs is not None:
    from mne.surface import _get_solids
    _names = {FIFF.FIFFV_BEM_SURF_ID_BRAIN: 'inner_skull', FIFF.FIFFV_BEM_SURF_ID_SKULL: 'outer_skull',
              FIFF.FIFFV_BEM_SURF_ID_HEAD: 'outer_skin'}
    plot_subjects_dir = os.path.abspath('bem_plot_subjects')
    _pdir = os.path.join(plot_subjects_dir, subject)
    os.makedirs(os.path.join(_pdir, 'bem'), exist_ok=True)
    for _d in ('mri', 'surf'):
        _link = os.path.join(_pdir, _d)
        if not os.path.lexists(_link):
            os.symlink(os.path.join(subjects_dir, subject, _d), _link)
    for _s in bem_surfs:
        if _s['coord_frame'] != FIFF.FIFFV_COORD_MRI:
            exit_with_error(product_items, "FATAL: the BEM input is not in MRI coordinates.")
        mne.write_surface(os.path.join(_pdir, 'bem', f"{_names[_s['id']]}.surf"),
                          _s['rr'] * 1000.0, _s['tris'], overwrite=True)
    add_info_to_product(product_items, "BEM surfaces drawn from the BEM input: "
                        + ", ".join(_names[_s['id']].replace('_', ' ') for _s in bem_surfs), "info")
    # Check that the BEM belongs to this subject: every source point should lie
    # inside its inner skull (the forward model drops those that do not).
    _inner = [_s for _s in bem_surfs if _s['id'] == FIFF.FIFFV_BEM_SURF_ID_BRAIN][0]
    _pts = np.concatenate([s['rr'][s['vertno']] for s in src])
    _outside = int((np.abs(_get_solids(_inner['rr'][_inner['tris']], _pts) / (2 * np.pi) - 1)
                    > 1e-5).sum())
    add_info_to_product(
        product_items,
        f"{_outside} of {len(_pts)} source points lie outside the BEM inner skull"
        + (" (is the BEM from the same FreeSurfer subject?)" if _outside else "."),
        "warning" if _outside else "info")
else:
    add_info_to_product(product_items, "No BEM input: the figures show only BEM surfaces already "
                        "in the FreeSurfer subject's bem/ folder, if any.", "info")

# == QC FIGURE — middle slice from all 3 orientations with source points overlaid ==
_brain_surfaces = "white"
if not os.path.isfile(os.path.join(subjects_dir, subject, 'surf', 'lh.white')):
    _brain_surfaces = None

slices = {}
for orientation in ('coronal', 'axial', 'sagittal'):
    try:
        fig = mne.viz.plot_bem(
            subject=subject, subjects_dir=plot_subjects_dir,
            brain_surfaces=_brain_surfaces,
            src=src,
            orientation=orientation, show=False
        )
        # Crop out the middle subplot, render as RGB array
        axes = fig.axes
        mid_ax = axes[len(axes) // 2]
        fig.canvas.draw()
        buf = fig.canvas.buffer_rgba()
        full_img = np.asarray(buf)[..., :3]
        bbox = mid_ax.get_position()
        h, w = full_img.shape[:2]
        x0, x1 = int(bbox.x0 * w), int(bbox.x1 * w)
        y0, y1 = int((1 - bbox.y1) * h), int((1 - bbox.y0) * h)
        slices[orientation] = full_img[y0:y1, x0:x1]
        plt.close(fig)
    except Exception as e:
        add_info_to_product(
            product_items, f"Could not plot source space ({orientation}): {e}", "warning"
        )

if slices:
    n = len(slices)
    combined, axes = plt.subplots(1, n, figsize=(4 * n, 4))
    if n == 1:
        axes = [axes]
    for ax, (orientation, img) in zip(axes, slices.items()):
        ax.imshow(img)
        ax.set_title(orientation, fontsize=10)
        ax.axis('off')
    thumb_path = os.path.join('out_figs', 'source_space_thumb.png')
    combined.savefig(thumb_path, dpi=100, bbox_inches='tight')
    plt.close(combined)
    add_image_to_product(product_items, 'Source space — middle slice', filepath=thumb_path)

# == SAVE REPORT — source points on MRI slices ==
# report.add_bem() cannot draw source points, so the report holds full
# mne.viz.plot_bem(src=src) figures (BEM, white surface + sources) per orientation.
report = mne.Report(title='Source Space Report')
for orientation in ('coronal', 'axial', 'sagittal'):
    try:
        fig = mne.viz.plot_bem(
            subject=subject, subjects_dir=plot_subjects_dir,
            brain_surfaces=_brain_surfaces, src=src,
            orientation=orientation, show=False
        )
        report.add_figure(fig, title=f'Source space on MRI ({orientation})',
                          image_format='png')
        plt.close(fig)
    except Exception as e:
        add_info_to_product(
            product_items, f"Could not add source space figure ({orientation}) to report: {e}",
            "warning")
# A failed report must not cost us product.json: the real output is
# already on disk by this point, and an unguarded failure here would
# exit with a bare traceback and no diagnostics at all.
try:
    report.save(os.path.join('out_report', 'report.html'), overwrite=True, open_browser=False)
except Exception as e:
    add_info_to_product(product_items, f"Could not save HTML report: {e}", "warning")

add_info_to_product(product_items, "Source space computation completed successfully.", "success")
create_product_json(product_items)
print("Done.")
