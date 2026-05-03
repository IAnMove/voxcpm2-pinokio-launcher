module.exports = {
  run: [
    {
      method: "shell.run",
      params: {
        message: "{{platform === 'win32' ? 'git pull --ff-only || exit /b 0' : 'git pull --ff-only || true'}}"
      }
    },
    {
      when: "{{exists('app')}}",
      method: "shell.run",
      params: {
        path: "app",
        message: "git pull --ff-only"
      }
    },
    {
      when: "{{exists('app/env')}}",
      method: "shell.run",
      params: {
        venv: "env",
        path: "app",
        cache: "../cache",
        message: "uv pip install -e ."
      }
    }
  ]
}
