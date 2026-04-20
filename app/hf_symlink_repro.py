import argparse
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path


DEFAULT_REPO_ID = "sshleifer/tiny-distilroberta-base"
DEFAULT_RUNS = 25
DEFAULT_MAX_WORKERS = 8
DEFAULT_PROBE_DELAY = 0.35


def _bool_env(name):
    value = os.environ.get(name, "")
    return value.lower() in {"1", "true", "yes", "on"}


def _print_header(title):
    print("=" * 78)
    print(title)
    print("=" * 78)


def _write_summary(summary):
    summary_dir = Path(__file__).resolve().parent.parent / "run_output"
    summary_dir.mkdir(parents=True, exist_ok=True)
    summary_path = summary_dir / "last_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"[controller] wrote summary to {summary_path}")


def _scan_disable_symlink_refs():
    import huggingface_hub

    root = Path(huggingface_hub.__file__).resolve().parent
    refs = {}
    for file_path in sorted(root.rglob("*.py")):
        hits = []
        for idx, line in enumerate(file_path.read_text(errors="ignore").splitlines(), start=1):
            if "HF_HUB_DISABLE_SYMLINKS" in line:
                hits.append({"line": idx, "text": line.strip()})
        if hits:
            refs[str(file_path.relative_to(root))] = hits
    return refs


def _patch_forced_race(delay):
    import huggingface_hub.file_download as fd

    original_symlink = fd.os.symlink

    def simulated_symlink(src, dst, *args, **kwargs):
        dst_text = os.fspath(dst)
        if "dummy_file_dst" in dst_text:
            time.sleep(delay)
        raise OSError(1314, "A required privilege is not held by the client")

    fd.os.symlink = simulated_symlink
    return original_symlink


def child_main(args):
    _print_header(f"child attempt {args.attempt} / mode={args.mode}")
    print(f"[child] platform={sys.platform}")
    print(f"[child] python={sys.version.split()[0]}")
    print(f"[child] HF_HOME={os.environ.get('HF_HOME')}")
    print(f"[child] HF_HUB_DISABLE_SYMLINKS={os.environ.get('HF_HUB_DISABLE_SYMLINKS')}")
    print(f"[child] HF_HUB_DISABLE_SYMLINKS_WARNING={os.environ.get('HF_HUB_DISABLE_SYMLINKS_WARNING')}")

    import huggingface_hub
    from huggingface_hub import snapshot_download

    print(f"[child] huggingface_hub={huggingface_hub.__version__}")
    ref_scan = _scan_disable_symlink_refs()
    print("[child] source references to HF_HUB_DISABLE_SYMLINKS:")
    print(json.dumps(ref_scan, indent=2))

    if args.mode == "forced-race":
        _patch_forced_race(args.probe_delay)
        print(f"[child] forced-race patch enabled with probe delay {args.probe_delay:.2f}s")
    else:
        print("[child] exact mode: no monkeypatches")

    try:
        snapshot_path = snapshot_download(
            repo_id=args.repo_id,
            max_workers=args.max_workers,
        )
        print(f"[child] snapshot_download returned: {snapshot_path}")
        print("[child] OUTCOME=download_ok")
        return 0
    except Exception as exc:
        print(f"[child] OUTCOME=exception type={type(exc).__name__}")
        print(f"[child] exception={exc}")
        print(traceback.format_exc())
        return 1


def _stream_child(cmd, env):
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="")
    return proc.wait()


def controller_main(args):
    launcher_root = Path(__file__).resolve().parent.parent
    base_hf_home = launcher_root / "cache" / "HF_HOME"
    base_hf_home.mkdir(parents=True, exist_ok=True)

    _print_header(f"controller / mode={args.mode}")
    print(f"[controller] launcher_root={launcher_root}")
    print(f"[controller] base_hf_home={base_hf_home}")
    print(f"[controller] repo_id={args.repo_id}")
    print(f"[controller] runs={args.runs}")
    print(f"[controller] max_workers={args.max_workers}")
    print(f"[controller] disable_symlinks={args.disable_symlinks}")
    print(f"[controller] stop_on_failure={args.stop_on_failure}")

    attempts = []
    observed_failure = False

    for attempt in range(1, args.runs + 1):
        attempt_hf_home = base_hf_home / f"attempt-{attempt:03d}"
        if attempt_hf_home.exists():
            import shutil
            shutil.rmtree(attempt_hf_home, ignore_errors=True)
        attempt_hf_home.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["HF_HOME"] = str(attempt_hf_home)
        env["HF_HUB_DISABLE_SYMLINKS"] = "1" if args.disable_symlinks else "0"
        env["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1" if args.disable_symlinks else "0"

        cmd = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--child",
            "--attempt",
            str(attempt),
            "--mode",
            args.mode,
            "--repo-id",
            args.repo_id,
            "--max-workers",
            str(args.max_workers),
            "--probe-delay",
            str(args.probe_delay),
        ]

        print()
        print(f"[controller] starting attempt {attempt}/{args.runs}")
        print(f"[controller] child HF_HOME={attempt_hf_home}")
        print(f"[controller] child command={' '.join(cmd)}")

        code = _stream_child(cmd, env)
        attempts.append({
            "attempt": attempt,
            "hf_home": str(attempt_hf_home),
            "exit_code": code,
        })
        if code != 0:
            observed_failure = True
            print(f"[controller] observed failure on attempt {attempt}")
            if args.stop_on_failure:
                break

    summary = {
        "mode": args.mode,
        "repo_id": args.repo_id,
        "runs_requested": args.runs,
        "runs_completed": len(attempts),
        "max_workers": args.max_workers,
        "disable_symlinks": args.disable_symlinks,
        "probe_delay": args.probe_delay,
        "observed_failure": observed_failure,
        "attempts": attempts,
    }

    _print_header("summary")
    print(json.dumps(summary, indent=2))
    if observed_failure:
        print("[controller] RESULT=reproduced_failure")
    else:
        print("[controller] RESULT=no_failure_observed")
    _write_summary(summary)
    return 0


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--attempt", type=int, default=0)
    parser.add_argument("--mode", choices=["exact", "forced-race"], default="forced-race")
    parser.add_argument("--repo-id", default=DEFAULT_REPO_ID)
    parser.add_argument("--runs", type=int, default=DEFAULT_RUNS)
    parser.add_argument("--max-workers", type=int, default=DEFAULT_MAX_WORKERS)
    parser.add_argument("--probe-delay", type=float, default=DEFAULT_PROBE_DELAY)
    parser.add_argument("--disable-symlinks", action="store_true")
    parser.add_argument("--no-stop-on-failure", dest="stop_on_failure", action="store_false")
    parser.set_defaults(stop_on_failure=True)
    return parser.parse_args()


def main():
    args = parse_args()
    if args.child:
        return child_main(args)
    return controller_main(args)


if __name__ == "__main__":
    raise SystemExit(main())
