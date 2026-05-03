# VoxCPM Low VRAM Pinokio Launcher

This launcher installs and starts [OpenBMB VoxCPM](https://github.com/OpenBMB/VoxCPM), a tokenizer-free multilingual text-to-speech system with voice design and voice cloning support.

The default Start action launches the lower VRAM `openbmb/VoxCPM-0.5B` model. The upstream README lists VoxCPM-0.5B at about 5 GB VRAM and VoxCPM2 at about 8 GB VRAM, so this launcher favors the smaller model for constrained GPUs. Both model choices use the same `start.js` process, so Pinokio only has one normal Web UI/API server to stop.

## Features

- One-click Pinokio install/start/update/reset flow.
- Two launch profiles: low-VRAM VoxCPM-0.5B and full VoxCPM2.
- Combined Web UI and HTTP API on the same local server.
- Built-in `/v1/audio/speech` API that returns WAV audio directly.
- Web UI API helper that generates one-line `curl` and PowerShell commands from the current UI fields.
- Prompt history for voice/control prompts and target text.
- Saved voice library that copies reference audio into this launcher's local `data/voices` folder.
- Local model cache with Hugging Face symlink fixes for Windows.
- Optional Hugging Face token helper for faster and more reliable downloads.

## Install With Pinokio

Install from this GitHub repository:

```text
https://github.com/IAnMove/voxcpm2-pinokio-launcher
```

In Pinokio:

1. Open Pinokio.
2. Choose **Download from URL** or the equivalent GitHub/import option.
3. Paste the repository URL above.
4. Open the installed app and click **Install**.
5. Start either the low-VRAM or VoxCPM2 profile.

If the repository has the GitHub topic `pinokio`, it can also appear in Pinokio Community search after indexing.

## Use

1. Click **Install**.
2. Click **Start Web UI + API** for the low-VRAM model, or the VoxCPM2 start option for the larger model.
3. Open the **Open Web UI** tab when it appears.

The first generation may take longer because model files are downloaded into the local `cache` folder.
On restart, the launcher checks the local Hugging Face cache first and only downloads missing or incomplete model files.

## Web UI Memory

The Web UI includes a **Remember prompts and saved voices** checkbox.

- Prompt history remembers recent `Control Instruction` / voice prompts and `Target Text` values after generation.
- Selecting a history item fills the matching input. Voice/control history fills `Control Instruction`, or `Prompt Text` when cloning transcript mode is enabled.
- History is kept newest first and deduplicated automatically.
- Use **Prompt history** -> **Edit prompt history** to edit or delete saved prompts, then click **Save history edits**.
- Saved voices copies the current reference audio into `data/voices` with the name you enter, so it can be selected again after restarting the app.
- All UI memory is stored locally in `data/ui_state.json` and `data/voices`, and is ignored by git.

## Language

VoxCPM does not expose a separate language selector in the upstream UI. Language is inferred from the target text and the optional control instruction.

Examples:

- Spanish: write the target text in Spanish and use a Spanish instruction such as `voz femenina joven, tono calmado, acento neutro`.
- English: write the target text in English and use an English instruction such as `warm young woman, calm pacing`.
- Dialects: write dialect-specific words directly in the target text and describe the dialect in the control instruction.

For reference-audio cloning, the `Ultimate Cloning Mode` transcript field is also automatic: SenseVoice detects the reference language.

## Hugging Face Downloads

If Hugging Face prints `You are sending unauthenticated requests to the HF Hub`, click **Hugging Face Token** in the sidebar and enter a token from:

```text
https://huggingface.co/settings/tokens
```

The token is saved to this launcher's `ENVIRONMENT` file as `HF_TOKEN`.

On Windows, Hugging Face can fail with `WinError 1314` when it tries to create symlinks in a shared cache. This launcher sets the following environment variables for install/start scripts:

```text
HF_HUB_DISABLE_SYMLINKS=1
HF_HOME=../cache/HF_HOME
HF_HUB_CACHE=../cache/HF_HOME/hub
```

That keeps VoxCPM model downloads inside this launcher and avoids the Windows symlink privilege requirement.

## Models

The launcher includes two selectable profiles. Both profiles launch through `start.js`; the menu passes the selected model as a parameter.

| Launcher option | Model | Approx. VRAM | Best for | Reference-audio cloning |
|---|---|---:|---|---|
| **Start Web UI + API** | `openbmb/VoxCPM-0.5B` | ~5 GB | Lower VRAM GPUs, fast testing, voice design from text instructions | No |
| **Start Web UI + API VoxCPM2** | `openbmb/VoxCPM2` | ~8 GB | Higher quality, multilingual generation, voice cloning | Yes |

VRAM numbers are upstream estimates and can vary by GPU, driver, PyTorch version, text length, denoising, and concurrent requests.

## API

The Web UI and HTTP API run together on the same port.

- **HTTP API:** click either Web UI + API model option. The same server returns WAV audio directly and exposes OpenAPI docs at `/docs`.
- **Gradio API:** the same Web UI server also exposes Gradio's `/generate` endpoint.
- **Web UI API helper:** open the **API curl** panel in the Web UI. It generates ready-to-run one-line `curl` and PowerShell commands from the current UI fields, with copy buttons next to each command. If the low-VRAM model is active, reference-audio fields are omitted because cloning requires VoxCPM2.

### How The API Works

1. Start one Web UI + API model option in Pinokio.
2. Copy the port from the Web UI URL. For example, if Pinokio opens `http://127.0.0.1:42030`, then `PORT` is `42030`.
3. Optional health check: open `http://127.0.0.1:PORT/health`. It returns JSON with `status`, `model_id`, and `supports_reference_audio`.
4. Optional interactive docs: open `http://127.0.0.1:PORT/docs`.
5. Send `POST /v1/audio/speech` with JSON. The response body is a WAV file.

Minimal Python test:

```python
from pathlib import Path

import requests


BASE_URL = "http://127.0.0.1:PORT"  # Replace PORT with the Pinokio Web UI port.

health = requests.get(f"{BASE_URL}/health", timeout=10)
health.raise_for_status()
print("API health:", health.json())

payload = {
    "text": "Hola, esta voz se ha generado desde la API local de VoxCPM.",
    "control_instruction": "voz femenina joven, cálida, natural, ritmo tranquilo",
    "cfg_value": 2.0,
    "normalize": False,
    "denoise": False,
    "inference_timesteps": 10,
}

response = requests.post(
    f"{BASE_URL}/v1/audio/speech",
    json=payload,
    timeout=300,
)
response.raise_for_status()

output_path = Path("voxcpm_api_test.wav")
output_path.write_bytes(response.content)
print(f"Saved {output_path.resolve()}")
```

Voice cloning test with a local reference WAV. This requires the VoxCPM2 start option; the low-VRAM model does not support `reference_wav_path`.

```python
from pathlib import Path

import requests


BASE_URL = "http://127.0.0.1:PORT"

payload = {
    "text": "Este texto debería sonar parecido a la voz de referencia.",
    "reference_wav_path": "C:/path/to/reference.wav",
    "prompt_text": "Transcript exacto o aproximado del audio de referencia.",
    "control_instruction": "mantener una voz natural y clara",
    "inference_timesteps": 10,
}

response = requests.post(
    f"{BASE_URL}/v1/audio/speech",
    json=payload,
    timeout=300,
)
response.raise_for_status()
Path("voxcpm_clone_test.wav").write_bytes(response.content)
```

If you want to send audio bytes instead of a local path, use `reference_audio_base64` in the JSON payload.

### HTTP API

Replace `PORT` with the port shown by **Start Web UI + API**.

#### Text to speech

```bash
curl -X POST "http://127.0.0.1:PORT/v1/audio/speech" \
  -H "Content-Type: application/json" \
  -d '{"text":"VoxCPM is generating speech locally.","control_instruction":"warm calm female voice"}' \
  --output speech.wav
```

#### Voice design

Voice design creates a new voice from the `control_instruction` without a reference audio file.

```bash
curl -X POST "http://127.0.0.1:PORT/v1/voices/design" \
  -H "Content-Type: application/json" \
  -d '{"text":"This is a custom designed voice.","control_instruction":"older male narrator, slow pace, deep voice"}' \
  --output designed_voice.wav
```

#### Voice cloning

Use `reference_wav_path` for a local file path available to the API process, or send `reference_audio_base64`. Voice cloning requires the VoxCPM2 start option; `openbmb/VoxCPM-0.5B` supports voice design via `control_instruction`, not reference-audio cloning.

```bash
curl -X POST "http://127.0.0.1:PORT/v1/audio/speech" \
  -H "Content-Type: application/json" \
  -d '{"text":"This should follow the reference voice.","reference_wav_path":"C:/path/to/reference.wav","prompt_text":"Transcript of the reference audio."}' \
  --output cloned_voice.wav
```

JavaScript:

```javascript
import fs from "node:fs";

const response = await fetch("http://127.0.0.1:PORT/v1/audio/speech", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    text: "VoxCPM is generating speech locally.",
    control_instruction: "warm calm female voice"
  })
});

const audio = Buffer.from(await response.arrayBuffer());
await fs.promises.writeFile("speech.wav", audio);
```

Python:

```python
import requests

payload = {
    "text": "VoxCPM is generating speech locally.",
    "control_instruction": "warm calm female voice",
}
response = requests.post("http://127.0.0.1:PORT/v1/audio/speech", json=payload)
response.raise_for_status()
open("speech.wav", "wb").write(response.content)
```

### Gradio API

The Web UI exposes a Gradio API named `/generate`. Replace `PORT` with the port shown in the Open Web UI URL.

#### JavaScript

```javascript
import { Client } from "@gradio/client";

const client = await Client.connect("http://127.0.0.1:PORT");
const result = await client.predict("/generate", [
  "VoxCPM is generating speech locally.",
  "",
  null,
  false,
  "",
  2.0,
  false,
  false,
  10
]);

console.log(result.data);
```

#### Python

```python
from gradio_client import Client

client = Client("http://127.0.0.1:PORT")
result = client.predict(
    "VoxCPM is generating speech locally.",
    "",
    None,
    False,
    "",
    2.0,
    False,
    False,
    10,
    api_name="/generate",
)

print(result)
```

#### Curl

```bash
curl -X POST "http://127.0.0.1:PORT/gradio_api/call/generate" \
  -H "Content-Type: application/json" \
  -d '{"data":["VoxCPM is generating speech locally.","",null,false,"",2.0,false,false,10]}'
```

The response contains an event ID. Fetch the result with:

```bash
curl "http://127.0.0.1:PORT/gradio_api/call/generate/EVENT_ID"
```
