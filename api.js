module.exports = {
  daemon: true,
  run: [
    {
      method: "shell.run",
      params: {
        venv: "env",
        path: "app",
        cache: "../cache",
        env: {
          TOKENIZERS_PARALLELISM: "false",
          HF_HUB_ENABLE_HF_TRANSFER: "1",
          PYTORCH_CUDA_ALLOC_CONF: "expandable_segments:True,max_split_size_mb:128",
          CUDA_VISIBLE_DEVICES: "0"
        },
        message: [
          "python ../api_server.py --model-id openbmb/VoxCPM-0.5B --port {{port}}"
        ],
        on: [{
          event: "/(http:\\/\\/[0-9.:]+)/",
          done: true
        }]
      }
    },
    {
      method: "local.set",
      params: {
        url: "{{input.event[1]}}"
      }
    }
  ]
}
