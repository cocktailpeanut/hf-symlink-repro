module.exports = {
  run: [{
    method: "shell.run",
    params: {
      venv: "env",
      path: "app",
      message: [
        "uv pip install -U pip setuptools wheel",
        "uv pip install -r requirements.txt",
        "{{args && args.latest === 'true' ? 'uv pip install --upgrade --force-reinstall huggingface_hub' : ''}}",
        "{{args && args.version && args.version !== '0.36.2' ? 'uv pip install --upgrade --force-reinstall huggingface_hub==' + args.version : ''}}"
      ]
    }
  }, {
    method: "notify",
    params: {
      text: "Install complete. Run one of the repro variants from the menu."
    }
  }]
}
