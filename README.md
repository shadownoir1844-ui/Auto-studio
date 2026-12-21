[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shadownoir1844-ui/Auto-studio/blob/main/AutoStudio.ipynb)

# AutoToon Studio

A free, cloud-based Blender animation production system that runs on Google Colab.

**Milestone 1 — first scene and first render.** The notebook checks the Colab
hardware, installs a pinned and checksum-verified Blender LTS release, verifies
FFmpeg, builds an original robot character and a colourful outdoor set, frames the
camera automatically and renders a 640×360 test image. It then shows the image and
saves the editable `.blend` project.

Click the badge above to open `AutoStudio.ipynb` in Colab and choose
`Runtime ▸ Run all`. No API keys, no paid services and no Google Drive access.

## Repository layout

| Path | Purpose |
| --- | --- |
| `AutoStudio.ipynb` | The Colab notebook (generated, run this) |
| `autostudio/` | Reusable Blender scene modules: character, world, camera, render |
| `build_scene.py` | Blender entry point: build the scene, save `.blend`, render |
| `tools/build_notebook.py` | Regenerates the notebook from the modules above |
| `environment_test.py` | Host environment sanity check |
| `PROJECT_STATUS.md` | Environment, milestones and test results |

`AutoStudio.ipynb` is generated: edit the modules in `autostudio/` or the template in
`tools/build_notebook.py`, then run `python3 tools/build_notebook.py` to rebuild it.
