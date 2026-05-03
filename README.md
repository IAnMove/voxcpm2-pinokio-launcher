# VoxCPM Low VRAM Pinokio Launcher

This launcher installs and starts [OpenBMB VoxCPM](https://github.com/OpenBMB/VoxCPM), a tokenizer-free multilingual text-to-speech system with voice design and voice cloning support.

The default Start action launches the lower VRAM `openbmb/VoxCPM-0.5B` model. The upstream README lists VoxCPM-0.5B at about 5 GB VRAM and VoxCPM2 at about 8 GB VRAM, so this launcher favors the smaller model for constrained GPUs.

## Use

1. Click **Install**.
2. Click **Start Web UI** for the low-VRAM model, or **Start Web UI VoxCPM2** for the larger model.
3. Open the **Open Web UI** tab when it appears.

The first generation may take longer because model files are downloaded into the local `cache` folder.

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

On Windows, Hugging Face can fail with `WinError 1314` when it tries to create symlinks in a shared cache. This launcher sets the following environment variables for install/start/API scripts:

```text
HF_HUB_DISABLE_SYMLINKS=1
HF_HOME=../cache/HF_HOME
HF_HUB_CACHE=../cache/HF_HOME/hub
```

That keeps VoxCPM model downloads inside this launcher and avoids the Windows symlink privilege requirement.

## Models

The launcher includes two selectable profiles:

- **Low VRAM:** `openbmb/VoxCPM-0.5B`, used by **Start Web UI** and **Start API**.
- **VoxCPM2:** `openbmb/VoxCPM2`, used by **Start Web UI VoxCPM2** and **Start API VoxCPM2**.

## API

There are two API options:

- **Dedicated HTTP API:** click **Start API** or **Start API VoxCPM2**. This returns WAV audio directly and exposes OpenAPI docs at `/docs`.
- **Gradio API:** click one of the Web UI launchers. The Gradio API is available as `/generate`.

### Dedicated HTTP API

Replace `PORT` with the port shown by **Start API**.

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

Use `reference_wav_path` for a local file path available to the API process, or send `reference_audio_base64`.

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
