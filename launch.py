import argparse
import base64
import io
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Optional

import gradio as gr
import soundfile as sf
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT / "app"
CACHE_DIR = ROOT / "cache"
OUTPUT_DIR = ROOT / "outputs" / "api"
REFERENCE_DIR = OUTPUT_DIR / "references"

os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"
os.environ["HF_HOME"] = str(CACHE_DIR / "HF_HOME")
os.environ["HF_HUB_CACHE"] = str(CACHE_DIR / "HF_HOME" / "hub")
os.environ["HUGGINGFACE_HUB_CACHE"] = str(CACHE_DIR / "HF_HOME" / "hub")
os.environ["TRANSFORMERS_CACHE"] = str(CACHE_DIR / "HF_HOME" / "transformers")
os.environ["MODELSCOPE_CACHE"] = str(CACHE_DIR / "modelscope")
os.environ["VOXCPM_USER_DATA_DIR"] = str(ROOT / "data")
os.environ.setdefault("HF_HUB_ENABLE_HF_TRANSFER", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

sys.path.insert(0, str(APP_DIR))

import app as voxcpm_web_app  # noqa: E402
from ui_memory import create_persistent_demo_interface  # noqa: E402


class CachedVoxCPMDemo(voxcpm_web_app.VoxCPMDemo):
    def get_or_load_voxcpm(self):
        if self.voxcpm_model is not None:
            return self.voxcpm_model

        cache_dir = str(CACHE_DIR / "HF_HOME" / "hub")
        voxcpm_web_app.logger.info(f"Loading model: {self._model_id}")
        try:
            voxcpm_web_app.logger.info("Checking local Hugging Face cache before downloading.")
            self.voxcpm_model = voxcpm_web_app.voxcpm.VoxCPM.from_pretrained(
                self._model_id,
                cache_dir=cache_dir,
                local_files_only=True,
                optimize=True,
            )
            voxcpm_web_app.logger.info("Model loaded from local cache.")
        except Exception as exc:
            voxcpm_web_app.logger.info(f"Local model cache is missing or incomplete: {exc}")
            voxcpm_web_app.logger.info("Downloading missing model files.")
            self.voxcpm_model = voxcpm_web_app.voxcpm.VoxCPM.from_pretrained(
                self._model_id,
                cache_dir=cache_dir,
                local_files_only=False,
                optimize=True,
            )
            voxcpm_web_app.logger.info("Model downloaded and loaded successfully.")
        return self.voxcpm_model


class SpeechRequest(BaseModel):
    text: str = Field(..., description="Text to synthesize.")
    prompt_text: str = Field("", description="Transcript for the reference voice audio.")
    reference_wav_path: Optional[str] = Field(None, description="Local WAV path for voice cloning.")
    reference_audio_base64: Optional[str] = Field(None, description="Base64 encoded WAV for voice cloning.")
    control_instruction: str = Field("", description="Voice design instruction, for example 'warm calm narrator'.")
    cfg_value: float = Field(2.0, ge=0.0, le=10.0)
    normalize: bool = False
    denoise: bool = False
    inference_timesteps: int = Field(10, ge=1, le=100)
    save_output: bool = True


def _add_api_routes(app: FastAPI, demo, model_id: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    supports_reference_audio = "voxcpm2" in model_id.lower()

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "model_id": model_id,
            "supports_reference_audio": supports_reference_audio,
        }

    @app.post("/v1/audio/speech")
    def speech(request: SpeechRequest):
        reference_wav_path = request.reference_wav_path
        temp_reference_path = None

        has_reference_request = bool(
            request.reference_wav_path or request.reference_audio_base64 or request.prompt_text.strip()
        )
        if has_reference_request and not supports_reference_audio:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Voice cloning/reference audio requires the VoxCPM2 model. "
                    f"The active model is {model_id}."
                ),
            )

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
        try:
            sr, wav = demo.generate_tts_audio(
                text_input=text,
                control_instruction=control,
                reference_wav_path_input=reference_wav_path,
                prompt_text=request.prompt_text,
                cfg_value_input=request.cfg_value,
                do_normalize=request.normalize,
                denoise=request.denoise,
                inference_timesteps=request.inference_timesteps,
            )
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            if temp_reference_path and temp_reference_path.exists():
                temp_reference_path.unlink()

        audio = io.BytesIO()
        sf.write(audio, wav, sr, format="WAV")
        content = audio.getvalue()

        if request.save_output:
            output_path = OUTPUT_DIR / f"{uuid.uuid4().hex}.wav"
            output_path.write_bytes(content)

        return Response(content=content, media_type="audio/wav")

    @app.post("/v1/voices/design")
    def design_voice(request: SpeechRequest):
        return speech(request)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default="openbmb/VoxCPM-0.5B")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--server-name", default="127.0.0.1")
    parser.add_argument("--queue-status-rate", type=float, default=1.0)
    parser.add_argument("--queue-max-size", type=int, default=10)
    args = parser.parse_args()

    os.environ["VOXCPM_API_BASE_URL"] = f"http://{args.server_name}:{args.port}"

    demo = CachedVoxCPMDemo(model_id=args.model_id)
    interface = create_persistent_demo_interface(
        demo,
        voxcpm_web_app,
        ROOT / "data",
        model_id=args.model_id,
    )
    interface = interface.queue(
        status_update_rate=args.queue_status_rate,
        max_size=args.queue_max_size,
        default_concurrency_limit=1,
    )

    app = FastAPI(title="VoxCPM Web UI + API", version="1.0")
    _add_api_routes(app, demo, args.model_id)
    gr.mount_gradio_app(
        app,
        interface,
        path="/",
        server_name=args.server_name,
        server_port=args.port,
        show_error=True,
        i18n=voxcpm_web_app.I18N,
        theme=voxcpm_web_app._APP_THEME,
        css=voxcpm_web_app._CUSTOM_CSS,
        allowed_paths=[str(ROOT / "data")],
    )
    print(f"VoxCPM Web UI and API available at http://{args.server_name}:{args.port}", flush=True)
    uvicorn.run(app, host=args.server_name, port=args.port)


if __name__ == "__main__":
    main()
