module.exports = {
  version: "7.0",
  title: "VoxCPM",
  description: "Tokenizer-free multilingual text-to-speech and voice cloning with combined Web UI/API launch modes.",
  icon: "icon.svg",
  menu: async (kernel, info) => {
    let installed = info.exists("app/env")
    let running = {
      install: info.running("install.js"),
      start: info.running("start.js"),
      legacy_start_v2: info.running("start_v2.js"),
      hf_token: info.running("hf_token.js"),
      update: info.running("update.js"),
      reset: info.running("reset.js")
    }
    const modelOptions = {
      low: {
        model_id: "openbmb/VoxCPM-0.5B",
        model_label: "Low VRAM"
      },
      v2: {
        model_id: "openbmb/VoxCPM2",
        model_label: "VoxCPM2"
      }
    }
    if (running.install) {
      return [{
        default: true,
        icon: "fa-solid fa-plug",
        text: "Installing",
        href: "install.js",
      }]
    } else if (installed) {
      if (running.start || running.legacy_start_v2) {
        let local = info.local("start.js")
        const runningLabel = local && local.model_label ? `Web UI + API ${local.model_label}` : "Web UI + API"
        const menu = []
        if (local && local.url) {
          menu.push({
            default: true,
            icon: "fa-solid fa-rocket",
            text: "Open Web UI",
            href: local.url,
          }, {
            icon: "fa-solid fa-code",
            text: "Open API Docs",
            href: `${local.url}/docs`,
          }, {
            icon: "fa-solid fa-terminal",
            text: runningLabel,
            href: "start.js",
          })
        } else {
          menu.push({
            default: true,
            icon: "fa-solid fa-terminal",
            text: running.start ? runningLabel : "Legacy VoxCPM2 process",
            href: running.start ? "start.js" : "start_v2.js",
          })
        }
        if (running.start && running.legacy_start_v2) {
          menu.push({
            icon: "fa-solid fa-triangle-exclamation",
            text: "<div><strong>Legacy VoxCPM2 process</strong><div>Stop this old start_v2.js session too</div></div>",
            href: "start_v2.js",
          })
        }
        return menu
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
          text: "<div><strong>Start Web UI + API</strong><div>Low VRAM: VoxCPM-0.5B</div></div>",
          href: "start.js",
          params: modelOptions.low,
        }, {
          icon: "fa-solid fa-gauge-high",
          text: "<div><strong>Start Web UI + API</strong><div>VoxCPM2: higher quality, more VRAM</div></div>",
          href: "start.js",
          params: modelOptions.v2,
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
