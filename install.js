module.exports = {
  requires: {
    bundle: "ai"
  },
  run: [
    {
      when: "{{!exists('app')}}",
      method: "shell.run",
      params: {
        message: [
          "git clone --depth 1 https://github.com/OpenBMB/VoxCPM app"
        ]
      }
    },
    {
      method: "script.start",
      params: {
        uri: "torch.js",
        params: {
          venv: "env",
          path: "app"
        }
      }
    },
    {
      method: "shell.run",
      params: {
        venv: "env",
        path: "app",
        cache: "../cache",
        message: [
          "uv pip install -e .",
          "uv pip install hf-transfer fastapi uvicorn pydantic soundfile"
        ]
      }
    },
    {
      id: "end",
      method: "input",
      params: {
        title: "Install Complete",
        description: "VoxCPM is installed. Start launches the low-VRAM model by default."
      }
    }
  ]
}
