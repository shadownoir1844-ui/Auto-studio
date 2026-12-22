[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shadownoir1844-ui/Auto-studio/blob/main/AutoStudio.ipynb)

[![Open Character Studio in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shadownoir1844-ui/Auto-studio/blob/main/CharacterStudio.ipynb)

[![Open Inspector in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shadownoir1844-ui/Auto-studio/blob/main/ModelInspector.ipynb)

# AutoToon Studio — NULL//ARC

A free, cloud-based Blender animation production system that runs on Google Colab, and
the production home of **NULL//ARC**, an original mature science-fantasy series.

## Notebooks

| Notebook | Badge | What it does |
| --- | --- | --- |
| `AutoStudio.ipynb` | first badge | **Milestone 1.** Environment check, pinned Blender install, a robot scene and a first 640×360 render. |
| `CharacterStudio.ipynb` | second badge | **Milestone 2A.** Builds the protagonist **Kael Varyn** (`kael_varyn_001`) and renders cinematic character previews. |
| `ModelInspector.ipynb` | third badge | **Asset inspection.** Opens a downloaded `.blend` from Drive, inventories it, answers four production questions and renders three diagnostic views. |

All three notebooks are Run-All safe on a free Colab runtime, need no API keys and use no paid
services. Milestone 1 is preserved exactly as it shipped: `AutoStudio.ipynb` and the
`autostudio/` modules are unchanged by Milestone 2A.

## The character

Kael Varyn is a 17-year-old, 1.78 m, 7.5-head-tall original protagonist: layered black
hair with one silver temple streak, a black asymmetrical hooded jacket, a mechanical left
forearm with articulated fingers and restrained cyan detail, and the recurring triangular
ARC insignia.

The character is defined by three files that are the single source of truth:

| File | Contents |
| --- | --- |
| `assets/characters/kael/character.json` | Identity, proportions, features, rig, view framing, outputs |
| `assets/characters/kael/materials.json` | Palette, material specs and the three-point lighting rig |
| `assets/characters/kael/identity.json` | Story identity, visual motifs and continuity rules |

## Character strategy

A person is not assembled from spheres. The pipeline prefers a real anatomical base mesh:

1. **MPFB 2.0.18** (official Blender extension platform, GPL-3.0-or-later code) generates
   the human body from **CC0** MakeHuman system assets, and adds a standard rig.
2. Custom geometry is layered on top: face detail, eyes, hair, clothing, armour, the
   mechanical forearm, inscriptions and insignia. Garments are shrinkwrapped and thickened
   so they sit on the body.
3. If MPFB cannot run, **character generation stops**. A procedural lofted body exists, but
   it is opt-in (`--allow-fallback` plus `ALLOW_FALLBACK = True`) because a substitute that
   ignores the art direction hides the real failure.

Downloads are multi-source with a browser user agent, every archive is SHA-256 checked, a
manual upload is offered if every source fails, and Drive caching is optional. After the
build the notebook prints a seven-line status report: Blender, MPFB installed, MPFB
activated, MakeHuman assets, real human generated, fallback used, GPU active.

Every external asset is pinned by SHA-256 and licence-checked; see `PROJECT_STATUS.md`.

Manual downloads, if the automatic path ever fails:

| Asset | Link |
| --- | --- |
| MPFB 2.0.18 | <https://extensions.blender.org/add-ons/mpfb/> |
| CC0 system assets | <https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html> |

## Repository layout

| Path | Purpose |
| --- | --- |
| `AutoStudio.ipynb` | Milestone 1 notebook (generated) |
| `CharacterStudio.ipynb` | Milestone 2A notebook (generated) |
| `autostudio/` | Milestone 1 scene modules |
| `character_studio/` | Character modules: body providers, face, eyes, hair, clothing, armour, mechanical arm, materials, studio, camera, render profiles |
| `build_scene.py` | Milestone 1 Blender entry point |
| `build_character.py` | Milestone 2A Blender entry point |
| `assets/characters/kael/` | Permanent character definition |
| `tools/build_notebook.py` | Regenerates `AutoStudio.ipynb` |
| `tools/build_character_notebook.py` | Regenerates `CharacterStudio.ipynb` |
| `tools/validate_character_notebook.py` | Structural and cross-file validation |
| `ModelInspector.ipynb` | Asset inspection notebook (generated) |
| `tools/inspect_model.py` | Blender-side inspector: inventory, rig, shape keys, textures, diagnostic renders |
| `tools/build_inspector_notebook.py` | Regenerates `ModelInspector.ipynb` |
| `tools/validate_inspector_notebook.py` | Inspector notebook validation |
| `environment_test.py` | Host environment sanity check |
| `PROJECT_STATUS.md` | Environment, milestones, validation results and limitations |

All notebooks embed their modules, so the notebook and the repository cannot drift. Edit
the modules, then run the matching `tools/build_*_notebook.py`.

## Inspecting a downloaded model

`ModelInspector.ipynb` opens a `.blend` you keep in Google Drive and reports what is
actually inside it before any animation work starts:

| Question | Reported as |
| --- | --- |
| Is the head and hair separable? | YES/NO with the matching object names |
| Is clothing a separate object? | YES/NO with the matching object names |
| Is there an existing animation rig? | YES/NO with bone and skinning evidence |
| Are facial shape keys present? | YES/NO with the key names |

It also lists every object, parent-child link, material and texture, and renders a front
view, a portrait and a three-quarter view in a neutral studio.

The model is never uploaded and never committed: `.gitignore` blocks `*.blend`, `*.blend1`
and `*.blend2`.
