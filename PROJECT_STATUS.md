# AutoToon Studio — Project Status

**Phase:** Milestone 2B — asset inspection notebook for downloaded `.blend` files
**Date:** 2026-12-21

| Milestone | Status |
| --- | --- |
| 0 — Environment and repository test | Done, merged in PR #1 |
| 1 — Colab notebook, robot scene, first 640×360 render | **Verified in Colab** on a T4 GPU runtime: Blender installed, scene rendered at 640×360 |
| 2A — Kael Varyn character system and preview notebook | Implemented; the Colab run exposed a 403 on the MPFB download |
| 2A.1 — Reliable MPFB install, verified activation, no silent fallback | Implemented; the Colab run then failed at the install check |
| 2A.2 — Headless extension installation | Implemented and validated here; **the real MPFB generator and the character's appearance are still unverified in Colab** |
| 2B — Asset inspection of a downloaded `.blend` | Implemented and validated here against stand-in models; **a real CGTrader file is still uninspected** |

No animation and no video export yet. Google Drive is used by the inspector only, to read
a model in place; nothing is uploaded. Everything here is
free software: no API keys, no accounts, no paid services.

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

## Milestone 1 — what was validated in this sandbox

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

## Milestone 1 — Colab results

Milestone 1 has now run in Google Colab on a T4 GPU runtime and passed: Blender installed
from the pinned archive, the scene built, and the 640×360 render completed. The items that
were unverified in the sandbox — the apt install, the real download and checksum, the `ldd`
check, the actual Cycles render and GPU detection on a T4 — are therefore confirmed.

Still open for Milestone 1: the render was reported as washed out, which is addressed by
the colour management, contrast and three-point lighting work in Milestone 2A.

## Milestone 2A — Kael Varyn

### Deliverables

| Path | Purpose |
| --- | --- |
| `CharacterStudio.ipynb` | 52-cell Run-All notebook: hardware, setup, libraries, FFmpeg, Blender, MPFB + CC0 assets, device choice, build, preview, optional cinematic views, turnaround, download |
| `character_studio/profile.py` | Loads and validates the three character definition files |
| `character_studio/measure.py` | Anthropometric landmarks, pure Python, deterministic |
| `character_studio/assets.py` | Pinned, licence-checked MPFB and CC0 asset handling with SHA-256 verification |
| `character_studio/base_body.py` | MPFB provider and the procedural loft fallback, plus rigging |
| `character_studio/face.py` | Brows, lids and lips |
| `character_studio/eyes.py` | Sclera, iris, pupil, catchlight and lash line |
| `character_studio/hair.py` | Hair cap, 14 layered clumps, 5 fringe strands, one silver streak |
| `character_studio/clothing.py` | Undershirt, asymmetrical jacket, hood, collar, trousers, tactical boots |
| `character_studio/armor.py` | Left pauldron with machined rim and strap |
| `character_studio/mech_arm.py` | Segmented forearm, joints, cyan strips, inscriptions, articulated hand |
| `character_studio/accessories.py` | ARC insignia, jacket inscriptions, belt, buckle, canister |
| `character_studio/materials.py` | Materials built from `materials.json` |
| `character_studio/studio.py` | Gradient backdrop, floor and four-light cinematic rig |
| `character_studio/camera.py` | Full-body and portrait framing that cannot clip feet, hair or hardware |
| `character_studio/render_profiles.py` | Draft/standard/high profiles and real GPU verification |
| `build_character.py` | Blender entry point: build, save `.blend`, render, report |
| `assets/characters/kael/*.json` | Permanent character, materials and identity definitions |
| `tools/build_character_notebook.py` | Regenerates the notebook from the modules |
| `tools/validate_character_notebook.py` | Structural and cross-file validation |

### Asset strategy and licensing

A human is not assembled from primitives. The pipeline prefers a real base mesh:

| Asset | Source | Version | Licence | Pin |
| --- | --- | --- | --- | --- |
| MPFB (human generator) | extensions.blender.org | 2.0.18 | GPL-3.0-or-later (code) | `c075b3e9…28a2dad`, 45,956,992 bytes |
| MakeHuman system assets | files.makehumancommunity.org | CC0 pack | **CC0-1.0** (assets) | `b542127a…028a0107`, 280,737,770 bytes |
| Blender | download.blender.org | 4.5.18 LTS | GPL | `1109ac22…81ffad`, 377,791,068 bytes |

CC0 means the generated character can be used commercially without attribution. Both
archives were downloaded during this milestone and their SHA-256 values were computed
locally and pinned, so a changed or tampered download is refused. No copyrighted
character model is downloaded, and no paid service is involved.

### What was validated in this sandbox

| Check | Method | Result |
| --- | --- | --- |
| Notebook schema | `nbformat` 4.5 validation | Pass |
| All code cells parse | `ast.parse` on 38 code cells | Pass |
| Notebook matches repository | Byte comparison of 25 embedded files | Pass |
| Every CLI flag used exists | Flag sets compared with `build_character.py` | Pass |
| Notebook runs end to end | 35 of 38 cells executed through IPython; only apt and the two large downloads skipped | Pass |
| Module compile step | All 25 written files compiled in the notebook | Pass |
| Full character build | `build_character.py` against a stub `bpy` with real `mathutils` | Pass |
| Layered parts | 103 objects: face 6, eyes 10, hair 21, clothing 17, armour 3, mechanical arm 38, accessories 8 | Pass |
| Rigging | 20-bone armature, automatic weights | Pass |
| Portrait framing | 1.76 m camera distance, 0.50 m frame, target at eye level | Pass |
| Full-body framing | 7.59 m distance, 2.14 m frame for a 1.78 m figure (no clipping) | Pass |
| Turnaround | All four views framed correctly in one run | Pass |
| GPU really used | With a simulated device: `gpu_active: true`, backend OPTIX | Pass |
| CPU fallback | Without a device: warns and renders on CPU | Pass |
| MPFB fallback path | `--provider auto` falls back with a visible warning | Pass |
| Asset pinning | Both archives downloaded and hashed locally | Pass |

The stub harness caught four real defects during development: palette names leaking into
material colours as strings, an explicit RGB triple crashing the palette lookup,
`add_plane` being called with an unsupported rotation argument, and portrait framing that
used the whole body width and pushed the camera 4.3 m away instead of 1.8 m.

### What still needs a real Colab run

| Item | Risk |
| --- | --- |
| **MPFB headless generation** | **Highest risk.** Written against the real service API and the `mpfb.add_standard_rig` operator, but never executed. If it fails, the notebook falls back and says so. |
| CC0 pack installation through MPFB | Untested; the pack is downloaded and hashed, but the install call is unverified |
| Visual quality of the face, hair and hardware | No image was rendered in this sandbox. Proportions and placement are computed, not judged. |
| Material appearance | Skin subsurface, hair anisotropy and cyan emission are tuned blind |
| Render times | Draft/standard/high sample counts are guesses for a T4 and for 2 vCPU |
| Memory | Blender plus a subdivided character plus Cycles should fit in 12.7 GB, but this is unmeasured |

The polygon count reported by the stub (842) only counts bmesh-generated geometry, because
the stub's primitive operators do not tessellate. The real count in Blender will be much
higher, and the subdivision modifier adds detail at render time.

### Milestone 1 — known limitations

- **No animation.** The rig and weights exist; nothing is keyframed.
- **No facial rig.** Brows, lids and lips are geometry; shape keys are future work.
- **Cycles only**, for the same reason as Milestone 1: headless EEVEE is unreliable.
- **One character.** The asset structure supports more, but only Kael is defined.
- **The fallback body is not production quality.** It exists so the notebook never dies
  silently, and it is always labelled in the output.
- **0.7 GB downloaded per Colab session** (Blender 377 MB, CC0 assets 281 MB, MPFB 46 MB).
  A Drive or `/content` cache is a later optimisation.

## Milestone 2A.1 — Colab 403 failure and the reliable install path

The first real Colab run (T4) failed inside `assets.download()` with `HTTP Error 403:
Forbidden` while fetching MPFB, and then rendered the procedural substitute, which looked
exactly as bad as a substitute should: blob hair, floating eyes, wrong anatomy.

### Root cause

`extensions.blender.org` rejects the default `Python-urllib/*` user agent. Reproduced
precisely:

| Request | Result |
| --- | --- |
| `curl` default user agent | `302` to the media CDN |
| `curl` with `-A "Python-urllib/3.11"` | **`403 Forbidden`** |
| `urllib.request` default | **`403 Forbidden`** |
| `urllib.request` with a browser user agent | `200`, 45,956,992 bytes |

So the archive was never bad and the URL was never wrong. The request was refused.

### What changed

| Change | Detail |
| --- | --- |
| Browser user agent | Every request sends a real user agent and a Referer |
| Multi-source download | MPFB: official download endpoint, then official media CDN. CC0 pack: `files.` then `files2.makehumancommunity.org` |
| Per-source verification | Each source must match the pinned SHA-256 and byte size before it is accepted |
| Manual upload | If every source fails, the notebook calls `google.colab.files.upload()` and verifies the upload the same way |
| Drive caching | Optional; verified archives are copied to `/content/drive/MyDrive/AutoToonStudio/assets` and restored next session |
| Extension install | `blender --command extension install-file -r user`, then the installed folder is confirmed on disk |
| Real activation | `bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")` inside Blender, then an actual import |
| Asset install | MPFB's own sequence: `check_asset_pack_zip` → `fix_and_extract_asset_pack_zip` → `update_all_asset_lists` |
| Status report | Seven YES/NO lines after the build, printed every run |
| No silent fallback | `--provider` defaults to `mpfb`; the substitute needs `--allow-fallback` and `ALLOW_FALLBACK = True` |
| Rig is mandatory | A failed standard rig now stops the build instead of shipping an unriggable character |
| No `--factory-startup` | It ignores user preferences, which is where the extension lives. Removed from every build command |

### API corrected against the shipped 2.0.18 source

The previous code called `AssetService.install_asset_pack_zip(...)`, which **does not
exist** in MPFB 2.0.18. Verified against the archive:

| Claim | Reality in 2.0.18 |
| --- | --- |
| `HumanService.create_human(mask_helpers, detailed_helpers, extra_vertex_groups, feet_on_ground, scale=0.1, macro_detail_dict=None)` | Confirmed |
| `mpfb.add_standard_rig` operator | Confirmed |
| `AssetService.install_asset_pack_zip(...)` | **Does not exist**; replaced by `check_asset_pack_zip` + `fix_and_extract_asset_pack_zip` + `update_all_asset_lists` |
| `AssetService.system_assets_pack_is_installed()` | Confirmed, used for the asset status |
| Extension layout | Flat root: `blender_manifest.toml` (`id = "mpfb"`), `services/`, `ui/`, `entities/`, `data/`; imports as `bl_ext.user_default.mpfb` |

### Manual download, if you ever need it

| Asset | Official page | Direct file |
| --- | --- | --- |
| MPFB 2.0.18 | <https://extensions.blender.org/add-ons/mpfb/> | <https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip> |
| CC0 system assets | <https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html> | <https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip> |

Upload the zip when the notebook prompts. The SHA-256 is checked either way.

### Validated here

| Check | Result |
| --- | --- |
| Root cause reproduced (user agent) | Pass |
| MPFB downloaded from the official endpoint over the real network, 45,956,992 bytes, hash matched | Pass |
| MPFB official media CDN serves the same length and hash | Pass |
| CC0 primary source responds `200` with 280,737,770 bytes (full hash pinned in 2A) | Pass |
| CC0 `files2` mirror responds `200` with the same length | Pass |
| Every configured source returns `200` (a guessed mirror that `404`ed was removed) | Pass |
| Extension install into the user repository (stubbed Blender) | Pass |
| Activation, import, version and asset detection inside Blender (stub shaped like 2.0.18) | Pass |
| CC0 pack install through `check`/`fix_and_extract`/`update_all_asset_lists` | Pass |
| Missing MPFB stops the build with exit code 2 and an actionable message | Pass |
| Missing assets without a pack stops with a clear message | Pass |
| Missing rig stops the build | Pass |
| `--allow-fallback` is required for the substitute | Pass |
| Notebook end to end: 39 of 42 cells executed in order | Pass |
| Both notebooks still validate | Pass |

### Not verified here, and why

| Item | Why |
| --- | --- |
| Real `HumanService.create_human` output | No Blender in this sandbox; the call shape is confirmed against source but never executed |
| Real `mpfb.add_standard_rig` behaviour | Same reason |
| Blender actually installing the extension zip | Stubbed: the fake binary returns success |
| Manual upload flow | Needs the Colab upload widget |
| Drive mount and cache | Needs a real Google Drive |
| CC0 mirror full hash | The mirror delivered about 17 KB/s from this sandbox; the full hash was verified from the primary host in 2A, and both hosts agree on length and boundaries |
| Real character appearance | Still no render here |

The honest summary: the 403 is fixed and proven against the real network, the install path
is now verified rather than assumed, and the substitute can no longer appear silently. The
remaining unknown is whether MPFB's generator and rig behave as the source says inside a
real Blender.


## Milestone 2A.2 — the extension installed nothing, and nobody noticed

After PR #4 the Colab run downloaded MPFB successfully and then failed at the install
check:

```
AssertionError: MPFB was not installed into Blender's user repository.
installed_extension_dir() returned None
```

The download was fine. The installation was not.

### Root cause

Two independent problems, both silent:

| Problem | Effect |
| --- | --- |
| `install-file` was called with `-r user` | The default user repository module is `user_default`. Headless Blender accepted the unknown repo, exited `0`, and wrote nothing |
| `~/.config/blender/<version>/extensions/user_default` did not exist | A fresh container has no Blender configuration tree, so there was nowhere to install into |
| Exit code was treated as success | `returncode == 0` was never checked against the filesystem, so an empty install passed |

### What changed

| Change | Detail |
| --- | --- |
| Folder is created | `user_extensions_dir()` resolves the version from `blender --version` and creates `.../extensions/user_default` |
| Correct repository name | `-r user_default` is tried first, then `-r user` for older builds |
| Result is verified | After every attempt the filesystem is searched; a zero exit code with no extension on disk counts as a failure |
| Direct extraction fallback | If the CLI does not produce an extension, the verified archive is extracted into the user repository |
| Manifest at the root | Extraction strips a single wrapping folder so `blender_manifest.toml` and `__init__.py` sit at the root of `.../user_default/mpfb` |
| Full logging | Command line, exit code and every stdout and stderr line are printed |
| Discovery widened | `XDG_CONFIG_HOME`, `~/.config`, Flatpak config, `XDG_DATA_HOME`, `~/.local/share`, `scripts/addons`, `scripts/addons_core`, and `/usr/share/blender` |
| Module resolved | `bl_ext.<repo>.mpfb` is discovered from the registered repositories instead of assumed; if no repository exposes it, the folder is loaded directly and reported as `import_mode: direct` |
| Repository repair | If no repository covers the folder and Blender offers `extension_repo_add`, one is registered |

### Validated here

| Check | Result |
| --- | --- |
| Real archive extracts to 2422 files with the manifest at the extension root | Pass |
| CLI installs correctly (`-r user_default`) | Pass |
| CLI exits 0 and installs nothing (the reported symptom) | Pass: falls back to extraction |
| CLI exits 1 | Pass: falls back to extraction |
| Archive wrapped in a single folder | Pass: prefix stripped |
| Archive with no manifest | Pass: rejected with the file listing |
| Discovery: user repo, other repo, legacy addons, addons_core, data root, Flatpak, `XDG_CONFIG_HOME` | Pass |
| Empty home reports nothing installed | Pass |
| `mpfb_check` exit code 1 when MPFB is missing, 0 when usable | Pass |
| Real notebook step 6 cell executed verbatim, both install paths | Pass |
| Module resolution: repository, direct load, and not-installed | Pass |

### Not verified here

| Item | Why |
| --- | --- |
| Real Blender installing and enabling the extension | No Blender in this sandbox; the CLI is simulated |
| Real MPFB `__init__.py` importing in `direct` mode | It needs the real `bpy.utils`; the direct path was proven with a package-shaped stand-in |
| The CC0 asset install inside real Blender | Same reason |
| Character appearance | Still no render here |

What is now true: the installer can no longer report success while writing nothing, and if
Blender's own command does not install the extension the notebook installs it itself.

## Milestone 2B — Asset inspection

A downloaded `.blend` from a marketplace is a black box. Before any animation work it is
worth knowing what is actually inside, because the answers decide the next three months of
work: a merged mesh with no rig is a different project from a rigged, morph-targeted
character.

`ModelInspector.ipynb` answers four questions and shows the evidence for each.

| Question | How it is decided | Why the evidence matters |
| --- | --- | --- |
| Head and hair separable? | A head-role object exists that is not the body object, and hair or eyes are distinct objects too | A single merged mesh cannot be separated without editing |
| Clothing separate? | At least one clothing-role object that is not the body object | Costume swaps become a mesh and material swap |
| Existing rig? | An armature exists, has bones, and at least one mesh is bound by an armature modifier or parenting | An armature that deforms nothing is not a rig |
| Facial shape keys? | Any shape key matching blink, eye, smile, mouth, jaw, brow, lip or viseme vocabulary | Morph-based expressions need named keys to keyframe |

Objects are classified by name, so the report lists the matched object names next to every
answer. A wrong classification is visible, not hidden behind a score.

### What the notebook does

1. Detects the Colab hardware.
2. Mounts Google Drive and finds the `.blend`.
3. Installs the same pinned, SHA-256-verified Blender 4.5.18 as Milestone 1.
4. Writes `autostudio/render_setup.py` and `tools/inspect_model.py` to disk.
5. Runs the inspector in background Blender.
6. Shows a front view, a portrait and a three-quarter view rendered in a neutral studio.
7. Prints the answer table and the inventory, and offers the report as a zip.

### Search that survives real Drive folders

The search is the part that breaks first in practice, so it is deliberately forgiving:

| Behaviour | Detail |
| --- | --- |
| Normalised matching | Names are lowercased and stripped of spaces and punctuation, so `character kael`, `charecharacter kael` and `Character_Kael_v2` all match |
| Hint list | `character kael`, `charecharacter kael`, `character kale`, `charcter kael`, `kael character`, `kael`, `autotoon` |
| Whole-Drive fallback | If no folder matches, it scans for `.blend` files and ranks them |
| Ranking | Inside a hinted folder first, then a path mentioning `kael`, then most recently modified |
| Failure safety | Permission errors are ignored, hidden folders skipped, the walk has a 90 s budget and a 200 file cap |
| Manual override | `BLEND_OVERRIDE` skips the search entirely |

### Validated here

No Blender and no Google Drive exist in this sandbox, so the inspector was executed against
a stand-in `bpy` that models objects, meshes, armatures, vertex groups, shape keys, packed
and missing images, and a render call that writes a PNG. The notebook itself was executed
cell by cell, with `/content` paths redirected to a temporary tree.

| Check | Result |
| --- | --- |
| Rigged, separated model: four answers YES, textures packed | Pass |
| Single merged mesh, no rig, no shape keys, missing texture: four answers NO plus a warning | Pass |
| Report contents: hierarchy, roles, vertex groups, bones, actions, facial key names | Pass |
| Three renders produced and reported | Pass |
| Notebook Run All: search, install, inspect, display, table, zip | Pass |
| Drive folder named `charecharacter kael` (the reported typo) is matched | Pass |
| Locked folder (mode 000) is skipped without crashing | Pass |
| Empty Drive, missing Drive root: clear error naming the fix | Pass |
| Decoy `.blend` outside the hinted folder is not chosen | Pass |
| `BLEND_OVERRIDE` beats the search | Pass |
| Whole-Drive fallback when no folder matches | Pass |
| Newest file mentioning `kael` wins over an older one | Pass |
| `--no-render` still writes the report | Pass |
| Missing `.blend` exits 2 with a message | Pass |
| Step 7 falls back to a plain table when pandas is unavailable | Pass |
| Both notebook builders and the inspector validator | Pass, 0 failures |

### Not verified here

| Item | Why |
| --- | --- |
| Real Blender opening a real CGTrader `.blend` | No Blender in this sandbox; the CLI is simulated |
| Real Cycles renders and their visual quality | Same reason; the render call is stubbed |
| Google Drive mounting and real Drive traversal speed | No Colab here; a local tree stood in |
| The actual contents of the user's model | The file has not been inspected yet |

### Privacy

The model never leaves the user's Drive and is never committed. `.gitignore` blocks
`*.blend`, `*.blend1` and `*.blend2`, and the validator fails if any `.blend` file is ever
tracked by git.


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

## Milestone 1 — known limitations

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

1. Re-run `CharacterStudio.ipynb` in Colab with the fixed installer and record the result of
   every row in the 2A.1 "Not verified here" table, starting with the seven-line status
   report. MPFB installed, activated, assets available and real human generated must all
   read YES before judging the character.
2. Judge the character against the art direction and tune proportions, hair and
   hardware from a real render, not from the numbers.
3. Milestone 3: keyframe the rig, render a short shot and encode it with the FFmpeg
   already verified in Step 4.
4. Add a CI job that runs every notebook builder and every validator so notebook
   drift is caught on every pull request.
5. Run `ModelInspector.ipynb` on the real CGTrader model and record the four answers. The
   result decides Milestone 3: rig from scratch, or animate the existing rig.
