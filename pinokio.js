module.exports = {
  version: "7.0",
  menu: async (kernel, info) => {
    const installed = info.exists("app/env")
    const items = []

    if (kernel.platform !== "win32") {
      items.push({
        type: "label",
        html: "Windows-focused launcher. Forced-race mode still works here, but exact mode is mainly for Windows."
      })
    }

    if (info.running("install.js")) {
      items.push({
        default: true,
        icon: "fa-solid fa-plug",
        text: "Installing",
        href: "install.js"
      })
      return items
    }

    if (!installed) {
      items.push({
        default: true,
        icon: "fa-solid fa-plug",
        text: "Install 0.36.2",
        href: "install.js",
        params: {
          version: "0.36.2"
        }
      }, {
        icon: "fa-solid fa-flask",
        text: "Install latest",
        href: "install.js",
        params: {
          latest: "true"
        }
      })
      return items
    }

    if (info.running("start.js")) {
      items.push({
        type: "label",
        html: "Running repro"
      })
    }

    items.push({
      default: true,
      icon: "fa-solid fa-bug",
      text: "Forced race / env off",
      href: "start.js",
      params: {
        mode: "forced-race",
        disable_symlinks: "false",
        runs: "25",
        max_workers: "8",
        probe_delay: "0.35"
      }
    }, {
      icon: "fa-solid fa-shield-halved",
      text: "Forced race / env on",
      href: "start.js",
      params: {
        mode: "forced-race",
        disable_symlinks: "true",
        runs: "25",
        max_workers: "8",
        probe_delay: "0.35"
      }
    }, {
      icon: "fa-solid fa-repeat",
      text: "Exact / env off / 25 attempts",
      href: "start.js",
      params: {
        mode: "exact",
        disable_symlinks: "false",
        runs: "25",
        max_workers: "8"
      }
    }, {
      icon: "fa-solid fa-check-double",
      text: "Exact / env on / 25 attempts",
      href: "start.js",
      params: {
        mode: "exact",
        disable_symlinks: "true",
        runs: "25",
        max_workers: "8"
      }
    }, {
      icon: "fa-solid fa-plug",
      text: "Reinstall 0.36.2",
      href: "install.js",
      params: {
        version: "0.36.2"
      }
    }, {
      icon: "fa-solid fa-flask",
      text: "Reinstall latest",
      href: "install.js",
      params: {
        latest: "true"
      }
    }, {
      icon: "fa-solid fa-rotate",
      text: "Update pinned deps",
      href: "update.js"
    }, {
      icon: "fa-solid fa-trash",
      text: "Reset cache + venv",
      href: "reset.js"
    })

    return items
  }
}
