# AutoToon Studio — Project Status

**Phase:** 0 — Environment and repository test only
**Date:** 2026-12-21
**Status:** Repository and runtime verified; Blender and FFmpeg are not installed yet.

No animation engine code has been started, no heavy dependencies were installed,
and no paid services were used. This phase only measures what the current
sandbox provides.

## Repository

| Item | Value |
| --- | --- |
| Repository | `shadownoir1844-ui/Auto-studio` |
| Working branch at test time | `main` (`9532043 Initial commit`) |
| Contents before this test | `README.md` only |
| Clone type | Shallow clone (`git rev-parse --is-shallow-repository` → `true`) |
| Working tree | Clean before changes |

## Host environment

| Resource | Value | Verdict |
| --- | --- | --- |
| OS | Debian GNU/Linux 13 (trixie), kernel 6.8.0-1055-gke | OK |
| Python | 3.13.15 (`/usr/local/bin/python3`), pip 26.2.2 | OK — exceeds the 3.10 minimum |
| CPU | 4 vCPU, AMD EPYC 9B14 (2 cores × 2 threads) | OK for scene assembly and light rendering |
| RAM | 15.6 GiB total, ~13 GiB available, no swap | OK |
| Disk (`/workspace`) | 25 GB volume, 24.4 GB free | OK, tight for long renders |
| Disk (`/`) | 72 GB overlay, 35 GB free | OK |
| GPU | None — no `nvidia-smi`, no `/dev/dri` | **CPU-only rendering** |
| User | `openhands` (uid 10001), passwordless `sudo` available | OK for package installs |
| Network | `pypi.org` and `github.com` reachable (HTTP 200) | OK |
| Toolchain present | `git`, `gcc`, `make`, `curl`, `wget`, `python3 -m venv` | OK |
| `unzip` | Not installed | Minor gap |

## Blender and FFmpeg

Neither tool is installed on this image:

```
blender --version  -> command not found
ffmpeg  --version  -> command not found
```

Both are available from the Debian trixie repositories, so installation is
unblocked when the project reaches that phase:

| Package | Candidate version | Download | Installed size |
| --- | --- | --- | --- |
| `blender` | 4.3.2+dfsg-2 | ~26 MB | ~93 MB (+ dependencies) |
| `ffmpeg` | 7:7.1.6-0+deb13u1 | ~2 MB | ~2.7 MB (+ dependencies) |

A second, lighter option for later is the `bpy` wheel on PyPI, which provides
Blender's Python API without the full application. That choice belongs to the
next phase; nothing was installed here.

Note: `apt-get update` requires `sudo` on this image (the `openhands` user cannot
write `/var/lib/apt/lists` directly). Package metadata was refreshed with `sudo`
to confirm availability.

## Test results

`environment_test.py` is a standard-library-only script that reports Python,
platform, CPU, RAM, disk, GPU, Blender, and FFmpeg, then prints the readiness line.

Command:

```bash
python3 environment_test.py
```

Output:

```
AutoToon Studio environment check
-------------------------------------------------
Python     3.13.15 (ok)
Platform   Linux 6.8.0-1055-gke x86_64
CPU cores  4
RAM        15.6 GB
Free disk  24.4 GB
GPU        none detected
Blender    not installed
FFmpeg     not installed
-------------------------------------------------
Warning: required tool(s) missing: Blender, FFmpeg
AutoToon Studio is ready
```

Exit code: `0`. The required line `AutoToon Studio is ready` is printed.

## What succeeded

- Repository inspected; remote, branch, and history confirmed.
- Python 3.13.15, pip, `venv`, `gcc`, `make`, and `git` are all present and working.
- RAM, CPU, and disk measured; resources are adequate for development.
- Network access to PyPI and GitHub confirmed, so dependency installation will work later.
- `environment_test.py` created, executed, and verified with exit code 0.
- Blender and FFmpeg confirmed as installable from the configured apt sources.

## What failed or is missing

- **Blender is not installed.** No 3D rendering or scene processing is possible yet.
- **FFmpeg is not installed.** No video encoding or frame sequencing is possible yet.
- **No GPU.** Rendering will be CPU-only; render times must be budgeted accordingly.
- **`/workspace` is a 25 GB volume with 24.4 GB free.** Frame sequences for
  animation can be large; output should be written carefully or streamed.
- **`unzip` is not installed.** Only relevant if Blender is installed from a
  downloaded archive rather than apt.
- **Shallow clone.** Full history is unavailable until `git fetch --unshallow`.

## Recommended next steps

1. Install FFmpeg (small, ~3 MB) and choose between apt Blender and the `bpy` wheel.
2. Add a `requirements.txt` and a project `venv` once the first Python dependencies are known.
3. Add CI that runs `python3 environment_test.py` so environment drift is caught early.
4. Confirm the render budget for CPU-only output before designing the animation engine.

## Delivery status

| Item | Value |
| --- | --- |
| Branch | `chore/environment-test` (based on `main` @ `9532043`) |
| Local commit | Created, working tree clean |
| Push to `origin` | **Failed** — `403 Permission to shadownoir1844-ui/Auto-studio.git denied` |
| Pull request | Not opened — no branch on the remote to open it from |

The supplied GitHub credential can read the repository (API `GET` returns 200)
but cannot write to it. Creating a reference through the REST API returns
`403 Resource not accessible by integration`, which means the token carries
read-only repository permissions; this is a credential scope problem, not a
git or network problem. The commit exists locally and can be pushed unchanged
once a token with `Contents: write` permission is provided:

```bash
git push -u origin chore/environment-test
gh pr create --base main --head chore/environment-test \
  --title "Add environment test and project status for AutoToon Studio"
```
