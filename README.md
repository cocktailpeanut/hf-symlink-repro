# HF Symlink Repro

Windows-focused Pinokio launcher for reproducing and validating Hugging Face Hub cache symlink failures. It is intentionally independent of any specific app and only exercises `huggingface_hub` behavior.

## What It Does

- Installs a small Python environment with a pinned or latest `huggingface_hub`
- Runs `snapshot_download(...)` against a tiny public model repo
- Uses fresh per-attempt `HF_HOME` directories so each attempt exercises first-time cache population
- Provides two repro modes:
  - `exact`: no monkeypatches, just repeated first-run downloads
  - `forced-race`: simulates the Windows symlink privilege path to make the race far easier to trigger
- Lets you compare:
  - `HF_HUB_DISABLE_SYMLINKS=0`
  - `HF_HUB_DISABLE_SYMLINKS=1`

## How To Use

1. Install either the pinned `0.36.2` build or the latest `huggingface_hub`.
2. Run `Forced race / env off`.
   This should reproduce the failure path if the installed version still reaches symlink creation.
3. Run `Forced race / env on`.
   If the installed version honors `HF_HUB_DISABLE_SYMLINKS`, this variant should avoid the failure.
4. Run `Exact / env off / 25 attempts` on a non-admin Windows machine if you want to probe the real timing-dependent behavior without monkeypatching.
5. Inspect `run_output/last_summary.json` for the final structured summary.

### Notes

- `forced-race` is the deterministic validation path.
- `exact` is closer to the real bug, but it may not fail on every machine or every run.
- This launcher is Windows-focused. On macOS/Linux, `forced-race` still helps test whether a given `huggingface_hub` version respects the env toggle.
- The launcher defaults to `25` attempts. Forced-race runs still stop on the first reproduced failure unless you explicitly pass `keep_going=true`.

## Programmatic Access

### Python

```python
import subprocess
import sys
from pathlib import Path

app_dir = Path("app")
subprocess.run(
    [
        sys.executable,
        "hf_symlink_repro.py",
        "--mode", "forced-race",
        "--runs", "1",
        "--max-workers", "8",
        "--disable-symlinks",
    ],
    cwd=app_dir,
    check=False,
)
```

### JavaScript

```javascript
import { spawn } from "node:child_process";

const proc = spawn(
  "python",
  [
    "hf_symlink_repro.py",
    "--mode", "exact",
    "--runs", "25",
    "--max-workers", "8"
  ],
  { cwd: "./app", stdio: "inherit" }
);

proc.on("exit", (code) => {
  console.log("repro finished with code", code);
});
```

### Curl

This launcher does not expose an HTTP server, so there is no Curl API surface. Use the Pinokio buttons or invoke the Python CLI directly.
