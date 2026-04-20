module.exports = {
  run: [{
    method: "fs.rm",
    params: {
      path: "app/env"
    }
  }, {
    method: "fs.rm",
    params: {
      path: "cache"
    }
  }, {
    method: "fs.rm",
    params: {
      path: "run_output"
    }
  }, {
    method: "notify",
    params: {
      text: "Reset complete. The launcher code is kept, but the venv, cache, and previous summaries were removed."
    }
  }]
}
