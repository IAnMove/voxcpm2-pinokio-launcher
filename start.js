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
          HF_HUB_DISABLE_SYMLINKS: "1",
          HF_HOME: "../cache/HF_HOME",
          HF_HUB_CACHE: "../cache/HF_HOME/hub",
          HUGGINGFACE_HUB_CACHE: "../cache/HF_HOME/hub",
          TRANSFORMERS_CACHE: "../cache/HF_HOME/transformers",
          MODELSCOPE_CACHE: "../cache/modelscope",
          PYTORCH_CUDA_ALLOC_CONF: "expandable_segments:True,max_split_size_mb:128",
          CUDA_VISIBLE_DEVICES: "0"
        },
        message: [
          "python ../launch.py --model-id {{args.model_id || 'openbmb/VoxCPM-0.5B'}} --port {{port}}"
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
        url: "{{input.event[1]}}",
        model_id: "{{args.model_id || 'openbmb/VoxCPM-0.5B'}}",
        model_label: "{{args.model_label || 'Low VRAM'}}"
      }
    }
  ]
}
