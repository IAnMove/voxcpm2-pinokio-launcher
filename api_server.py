import argparse
import base64
import io
import re
import sys
import uuid
from pathlib import Path
from typing import Optional

import soundfile as sf
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field


ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT / "app"
OUTPUT_DIR = ROOT / "outputs" / "api"
REFERENCE_DIR = OUTPUT_DIR / "references"
sys.path.insert(0, str(APP_DIR))

from voxcpm import VoxCPM  # noqa: E402


class SpeechRequest(BaseModel):
    text: str = Field(..., description="Text to synthesize.")
    prompt_text: str = Field("", description="Transcript for the reference voice audio.")
    reference_wav_path: Optional[str] = Field(None, description="Local WAV path for voice cloning.")
    reference_audio_base64: Optional[str] = Field(None, description="Base64 encoded WAV for voice cloning.")
    control_instruction: str = Field("", description="Voice design instruction, for example 'speak like an old radio host'.")
    cfg_value: float = Field(2.0, ge=0.0, le=10.0)
    normalize: bool = False
    denoise: bool = False
    inference_timesteps: int = Field(10, ge=1, le=100)
    save_output: bool = True


def create_app(model_id: str) -> FastAPI:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    model = VoxCPM.from_pretrained(model_id, optimize=True)
    app = FastAPI(title="VoxCPM API", version="1.0")

    @app.get("/health")
    def health():
        return {"status": "ok", "model_id": model_id}

    @app.post("/v1/audio/speech")
    def speech(request: SpeechRequest):
        reference_wav_path = request.reference_wav_path
        temp_reference_path = None

        if request.reference_audio_base64:
            try:
                encoded_audio = request.reference_audio_base64
                if "," in encoded_audio:
                    encoded_audio = encoded_audio.split(",", 1)[1]
                audio_bytes = base64.b64decode(encoded_audio)
            except Exception as exc:
                raise HTTPException(status_code=400, detail="Invalid reference_audio_base64") from exc
            temp_reference_path = REFERENCE_DIR / f"{uuid.uuid4().hex}.wav"
            temp_reference_path.write_bytes(audio_bytes)
            reference_wav_path = str(temp_reference_path)

        text = (request.text or "").strip()
        if not text:
            raise HTTPException(status_code=400, detail="text is required")

        control = re.sub(r"[()（）]", "", request.control_instruction or "").strip()
        if control:
            text = f"({control}){text}"

        generate_kwargs = {
            "text": text,
            "reference_wav_path": reference_wav_path,
            "cfg_value": request.cfg_value,
            "inference_timesteps": request.inference_timesteps,
            "normalize": request.normalize,
            "denoise": request.denoise,
        }
        prompt_text = (request.prompt_text or "").strip()
        if prompt_text and reference_wav_path:
            generate_kwargs["prompt_wav_path"] = reference_wav_path
            generate_kwargs["prompt_text"] = prompt_text

        try:
            wav = model.generate(**generate_kwargs)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_reference_path and temp_reference_path.exists():
                temp_reference_path.unlink()

        audio = io.BytesIO()
        sample_rate = getattr(getattr(model, "tts_model", None), "sample_rate", 16000)
        sf.write(audio, wav, sample_rate, format="WAV")
        content = audio.getvalue()

        if request.save_output:
            output_path = OUTPUT_DIR / f"{uuid.uuid4().hex}.wav"
            output_path.write_bytes(content)

        return Response(content=content, media_type="audio/wav")

    @app.post("/v1/voices/design")
    def design_voice(request: SpeechRequest):
        return speech(request)

    return app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default="openbmb/VoxCPM-0.5B")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()

    app = create_app(args.model_id)
    print(f"VoxCPM API available at http://{args.host}:{args.port}", flush=True)
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
