module.exports = {
  env: [{
    key: "HF_TOKEN",
    title: "Hugging Face Token",
    description: "Optional, but recommended for higher rate limits and more reliable model downloads. Create one at https://huggingface.co/settings/tokens"
  }],
  run: [{
    method: "input",
    params: {
      title: "HF_TOKEN configured",
      description: "The token was saved to this launcher's ENVIRONMENT file. Start or restart VoxCPM to use it."
    }
  }]
}
