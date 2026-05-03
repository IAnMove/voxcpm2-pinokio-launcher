module.exports = {
  version: "7.0",
  title: "VoxCPM",
  description: "Tokenizer-free multilingual text-to-speech and voice cloning with low-VRAM and VoxCPM2 Web UI/API launch modes.",
  icon: "icon.svg",
  menu: async (kernel, info) => {
    let installed = info.exists("app/env")
    let running = {
      install: info.running("install.js"),
      start: info.running("start.js"),
      start_v2: info.running("start_v2.js"),
      api: info.running("api.js"),
      api_v2: info.running("api_v2.js"),
      hf_token: info.running("hf_token.js"),
      update: info.running("update.js"),
      reset: info.running("reset.js")
    }
    const runningItems = [
      { key: "start", href: "start.js", label: "Web UI Low VRAM", open: "Open Web UI" },
      { key: "start_v2", href: "start_v2.js", label: "Web UI VoxCPM2", open: "Open Web UI VoxCPM2" },
      { key: "api", href: "api.js", label: "API Low VRAM", open: "Open API Docs" },
      { key: "api_v2", href: "api_v2.js", label: "API VoxCPM2", open: "Open API Docs VoxCPM2" }
    ]
    if (running.install) {
      return [{
        default: true,
        icon: "fa-solid fa-plug",
        text: "Installing",
        href: "install.js",
      }]
    } else if (installed) {
      const active = runningItems.find((item) => running[item.key])
      if (active) {
        let local = info.local(active.href)
        if (local && local.url) {
          return [{
            default: true,
            icon: "fa-solid fa-rocket",
            text: active.open,
            href: active.key.startsWith("api") ? `${local.url}/docs` : local.url,
          }, {
            icon: "fa-solid fa-terminal",
            text: active.label,
            href: active.href,
          }]
        } else {
          return [{
            default: true,
            icon: "fa-solid fa-terminal",
            text: active.label,
            href: active.href,
          }]
        }
      } else if (running.update) {
        return [{
          default: true,
          icon: "fa-solid fa-terminal",
          text: "Updating",
          href: "update.js",
        }]
      } else if (running.hf_token) {
        return [{
          default: true,
          icon: "fa-solid fa-key",
          text: "Configuring Hugging Face Token",
          href: "hf_token.js",
        }]
      } else if (running.reset) {
        return [{
          default: true,
          icon: "fa-solid fa-terminal",
          text: "Resetting",
          href: "reset.js",
        }]
      } else {
        return [{
          default: true,
          icon: "fa-solid fa-power-off",
          text: "<div><strong>Start Web UI</strong><div>Low VRAM: VoxCPM-0.5B</div></div>",
          href: "start.js",
        }, {
          icon: "fa-solid fa-gauge-high",
          text: "<div><strong>Start Web UI VoxCPM2</strong><div>Higher quality, more VRAM</div></div>",
          href: "start_v2.js",
        }, {
          icon: "fa-solid fa-code",
          text: "<div><strong>Start API</strong><div>Low VRAM: VoxCPM-0.5B</div></div>",
          href: "api.js",
        }, {
          icon: "fa-solid fa-code",
          text: "<div><strong>Start API VoxCPM2</strong><div>Higher quality, more VRAM</div></div>",
          href: "api_v2.js",
        }, {
          icon: "fa-solid fa-key",
          text: "<div><strong>Hugging Face Token</strong><div>Recommended for model downloads</div></div>",
          href: "hf_token.js",
        }, {
          icon: "fa-solid fa-rotate",
          text: "Update",
          href: "update.js",
        }, {
          icon: "fa-solid fa-plug",
          text: "Reinstall",
          href: "install.js",
        }, {
          icon: "fa-regular fa-circle-xmark",
          text: "<div><strong>Reset</strong><div>Remove app, environment, and model cache</div></div>",
          href: "reset.js",
          confirm: "Remove VoxCPM, its virtual environment, and local model cache?"
        }]
      }
    } else {
      return [{
        default: true,
        icon: "fa-solid fa-plug",
        text: "Install",
        href: "install.js",
      }, {
        icon: "fa-solid fa-key",
        text: "Hugging Face Token",
        href: "hf_token.js",
      }]
    }
  }
}
