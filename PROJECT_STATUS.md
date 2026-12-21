# AutoToon Studio — Project Status

**Phase:** Milestone 1 — Colab notebook and first render
**Date:** 2026-12-21

| Milestone | Status |
| --- | --- |
| 0 — Environment and repository test | Done, merged in PR #1 |
| 1 — Colab notebook, robot scene, first 640×360 render | Implemented and validated locally; the Colab run itself is still unverified |

No animation, no video export and no Google Drive integration yet. Everything in
this milestone is free software and needs no API keys.

## Repository

| Item | Value |
| --- | --- |
| Repository | `shadownoir1844-ui/Auto-studio` |
| Base branch | `main` |
| Clone type | Shallow clone (`git fetch --unshallow` for full history) |

| Path | Purpose |
| --- | --- |
| `AutoStudio.ipynb` | The Colab notebook, 31 cells (19 code), generated |
| `autostudio/common.py` | Materials, primitives, bevelling, parenting, bounds helpers |
| `autostudio/character.py` | The blue robot mascot |
| `autostudio/world.py` | Ground, hills, trees, grass, flowers, clouds, sun and sky |
| `autostudio/camera.py` | Automatic camera framing from the character bounds |
| `autostudio/render_setup.py` | Cycles settings, GPU probing and CPU fallback |
| `autostudio/gpu_probe.py` | Prints the render devices Blender can use, as JSON |
| `build_scene.py` | Blender entry point: build, save `.blend`, render, write `render_info.json` |
| `tools/build_notebook.py` | Regenerates the notebook from the modules |
| `environment_test.py` | Host environment sanity check from Milestone 0 |

## Pinned Blender release

| Item | Value |
| --- | --- |
| Version | 4.5 LTS, build 4.5.18 |
| URL | `https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz` |
| SHA-256 | `1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad` |
| Download size | 377,791,068 bytes (verified with an HTTP `HEAD` request) |
| Checksum source | `blender-4.5.18.sha256`, published on the same server |
| Licence | GPL, free, no account required |

The notebook verifies the archive against that checksum and aborts on any mismatch.
Blender is unpacked into `/content/AutoStudio`, never installed system-wide.

## What was validated in this sandbox

The sandbox has no Blender, so nothing here proves the render looks good. It does
prove the notebook and the scene code are structurally sound and that their logic
runs.

| Check | Method | Result |
| --- | --- | --- |
| Notebook is valid `nbformat` 4.5 | `nbformat.validate` in a throwaway venv | Pass |
| Every code cell parses | `ast.parse` on all 19 code cells | Pass |
| Notebook modules match the repo | Byte comparison of each `%%writefile` cell against its file | Pass |
| Notebook runs end to end | All 18 non-apt cells executed in order through IPython | Pass |
| Hardware detection cell | Executed for real against this host | Pass |
| CPU fallback | Executed with no Blender present; plan became Cycles/CPU/32 samples | Pass |
| GPU path | Stub Cycles device injected; plan became Cycles/GPU/96 samples and reached the render settings | Pass |
| Download and SHA-256 helpers | Real HTTP fetch of the published checksum file | Pass |
| Scene build and render flow | `build_scene.py` executed against a stub `bpy` with real `mathutils` | Pass |
| Command-line arguments | `--out-dir`, `--samples`, `--device`, `--resolution` honoured | Pass |
| Module API cross-reference | Every function `build_scene.py` calls exists in the modules | Pass |

The stub-`bpy` run built 36 character parts with a total height of 3.023 units
(antenna included) and framed the camera at 8.658 units, which matches the framing
math by hand. It also caught two real defects during development: an unguarded
`Principled BSDF` node lookup that would have raised an opaque `AttributeError`, and
parenting that read `matrix_world` before the depsgraph had updated. Both are fixed.

## What still needs testing in Colab

| Item | Why it cannot be tested here |
| --- | --- |
| `apt-get` install of the system libraries | Needs Colab's root-capable VM and network |
| Blender download and checksum over the real URL | Deliberately skipped: 377 MB of heavy software |
| `ldd` shared-library check on the real binary | No real Blender to inspect |
| Headless Cycles render of 640×360 | Needs real Blender; CPU time on 2 vCPU is unmeasured |
| GPU detection on a T4 runtime | No GPU in this sandbox; only the decision logic was exercised |
| Visual quality of the image | Requires a real render to judge composition and colour |
| Opening `AutoToon_Milestone1.blend` in desktop Blender | Needs a desktop Blender |
| `google.colab.files.download` behaviour | Colab-only API; the fallback path was tested |

## Sandbox environment (Milestone 0 record)

| Resource | Value |
| --- | --- |
| OS | Debian GNU/Linux 13 (trixie), kernel 6.8.0-1055-gke |
| Python | 3.13.15, pip 26.2.2, `venv` available |
| CPU | 4 vCPU, AMD EPYC 9B14 |
| RAM | 15.6 GiB, no swap |
| Disk | `/workspace` 24.4 GB free |
| GPU | None |
| Blender / FFmpeg | Not installed (and deliberately not installed) |

## Known limitations

- **No animation yet.** The character is one static pose; the root empty exists so
  Milestone 2 can keyframe it.
- **Cycles only.** Headless EEVEE needs a GPU or an EGL context and fails on many
  Colab runtimes, so the notebook always uses Cycles.
- **CPU render time is unmeasured.** 32 samples at 640×360 with denoising is the
  guess; it may need lowering on a slow runtime.
- **Colab sessions do not persist.** Blender is re-downloaded once per session,
  about a minute. A Drive or `/content` cache is a later optimisation.
- **The notebook is generated.** Editing it in Colab will diverge from the modules
  until `tools/build_notebook.py` is re-run.
- **The stub harness is not Blender.** It proves our logic, not that Blender 4.5
  accepts every API call. The Colab run is the real test.

## Next steps

1. Run the notebook on a free Colab CPU runtime and a T4 GPU runtime, and record
   timings and any Blender API errors in this file.
2. Add keyframed animation to `AutoToon_Robot_Root` and render a short frame
   sequence, then encode it with the FFmpeg that is already verified in Step 4.
3. Add a CI job that runs `python3 tools/build_notebook.py` and the structural
   checks so notebook drift is caught on every pull request.
