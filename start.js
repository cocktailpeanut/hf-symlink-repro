module.exports = {
  run: [{
    method: "shell.run",
    params: {
      venv: "env",
      path: "app",
      env: {
        HF_HUB_DISABLE_SYMLINKS: "{{args && args.disable_symlinks === 'true' ? '1' : '0'}}",
        HF_HUB_DISABLE_SYMLINKS_WARNING: "{{args && args.disable_symlinks === 'true' ? '1' : '0'}}",
        PYTHONUNBUFFERED: "1"
      },
      message: [
        "python hf_symlink_repro.py --mode {{args && args.mode ? args.mode : 'forced-race'}} --runs {{args && args.runs ? args.runs : '25'}} --max-workers {{args && args.max_workers ? args.max_workers : '8'}} --probe-delay {{args && args.probe_delay ? args.probe_delay : '0.35'}} --repo-id \"{{args && args.repo_id ? args.repo_id : 'sshleifer/tiny-distilroberta-base'}}\" {{args && args.disable_symlinks === 'true' ? '--disable-symlinks' : ''}} {{args && args.keep_going === 'true' ? '--no-stop-on-failure' : ''}}"
      ]
    }
  }]
}
