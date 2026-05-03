import json
import os
import re
import shutil
from pathlib import Path
from typing import Optional

import gradio as gr


MAX_HISTORY_ITEMS = 30


def _default_ui_state() -> dict:
    return {
        "remember": True,
        "control_history": [],
        "text_history": [],
        "voices": [],
    }


def _load_ui_state(state_path: Path) -> dict:
    state = _default_ui_state()
    if state_path.exists():
        try:
            loaded = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                state.update(loaded)
        except Exception:
            pass
    state["remember"] = bool(state.get("remember", True))
    state["control_history"] = [
        item for item in state.get("control_history", []) if isinstance(item, str) and item.strip()
    ][:MAX_HISTORY_ITEMS]
    state["text_history"] = [
        item for item in state.get("text_history", []) if isinstance(item, str) and item.strip()
    ][:MAX_HISTORY_ITEMS]
    state["voices"] = [
        item
        for item in state.get("voices", [])
        if isinstance(item, dict) and item.get("name") and item.get("path")
    ]
    return state


def _save_ui_state(state_path: Path, state: dict) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _remember_value(items: list, value: str) -> list:
    value = (value or "").strip()
    if not value:
        return items[:MAX_HISTORY_ITEMS]
    filtered = [item for item in items if item != value]
    return [value, *filtered][:MAX_HISTORY_ITEMS]


def _dedupe_history_lines(value: str) -> list:
    items = []
    seen = set()
    for line in (value or "").splitlines():
        item = line.strip()
        if item and item not in seen:
            items.append(item)
            seen.add(item)
    return items[:MAX_HISTORY_ITEMS]


def _history_text(items: list) -> str:
    return "\n".join(item for item in items if isinstance(item, str) and item.strip())


def _voice_choices(state: dict) -> list:
    return [
        voice["name"]
        for voice in state.get("voices", [])
        if voice.get("name") and voice.get("path") and Path(voice["path"]).exists()
    ]


def _safe_voice_filename(name: str, source_path: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip()).strip("._-") or "voice"
    suffix = Path(source_path).suffix.lower() or ".wav"
    return f"{stem}{suffix}"


def _shell_single_quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"


def _powershell_single_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def create_persistent_demo_interface(demo, app_module, data_dir: Path, model_id: str = ""):
    state_path = data_dir / "ui_state.json"
    voice_library_dir = data_dir / "voices"
    app_module.gr.set_static_paths(paths=[Path.cwd().absolute() / "assets"])
    api_base_url = os.environ.get("VOXCPM_API_BASE_URL", "http://127.0.0.1:PORT")
    supports_reference_audio = "voxcpm2" in (model_id or "").lower()

    def _generate(
        text: str,
        control_instruction: str,
        ref_wav: Optional[str],
        use_prompt_text: bool,
        prompt_text_value: str,
        cfg_value: float,
        do_normalize: bool,
        denoise: bool,
        dit_steps: int,
    ):
        actual_prompt_text = prompt_text_value.strip() if use_prompt_text else ""
        actual_control = "" if use_prompt_text else control_instruction
        sr, wav_np = demo.generate_tts_audio(
            text_input=text,
            control_instruction=actual_control,
            reference_wav_path_input=ref_wav,
            prompt_text=actual_prompt_text,
            cfg_value_input=cfg_value,
            do_normalize=do_normalize,
            denoise=denoise,
            inference_timesteps=int(dit_steps),
        )
        return (sr, wav_np)

    def _on_toggle_instant(checked):
        if checked:
            return (
                gr.update(visible=True, value="", placeholder="Recognizing reference audio..."),
                gr.update(visible=False),
            )
        return (
            gr.update(visible=False),
            gr.update(visible=True, interactive=True),
        )

    def _run_asr_if_needed(checked, audio_path):
        if not checked or not audio_path:
            return gr.update()
        try:
            asr_text = demo.prompt_wav_recognition(audio_path)
            return gr.update(value=asr_text)
        except Exception:
            return gr.update(value="")

    def _set_remember(remember: bool):
        state = _load_ui_state(state_path)
        state["remember"] = bool(remember)
        _save_ui_state(state_path, state)
        return "Memory enabled." if remember else "Memory disabled."

    def _save_prompt_history(
        remember: bool,
        target_text_value: str,
        control_instruction_value: str,
        use_prompt_text: bool,
        prompt_text_value: str,
    ):
        state = _load_ui_state(state_path)
        state["remember"] = bool(remember)
        if remember:
            voice_prompt = prompt_text_value if use_prompt_text else control_instruction_value
            state["control_history"] = _remember_value(state["control_history"], voice_prompt)
            state["text_history"] = _remember_value(state["text_history"], target_text_value)
        _save_ui_state(state_path, state)
        return (
            gr.update(choices=state["control_history"]),
            gr.update(choices=state["text_history"]),
            _history_text(state["control_history"]),
            _history_text(state["text_history"]),
        )

    def _apply_history_value(selected_value: Optional[str]):
        if not selected_value:
            return gr.update()
        return gr.update(value=selected_value)

    def _apply_voice_history_value(selected_value: Optional[str], use_prompt_text: bool):
        if not selected_value:
            return gr.update(), gr.update()
        if use_prompt_text:
            return gr.update(), gr.update(value=selected_value)
        return gr.update(value=selected_value), gr.update()

    def _save_history_editor(remember: bool, control_history_text: str, target_history_text: str):
        state = _load_ui_state(state_path)
        state["remember"] = bool(remember)
        state["control_history"] = _dedupe_history_lines(control_history_text)
        state["text_history"] = _dedupe_history_lines(target_history_text)
        _save_ui_state(state_path, state)
        return (
            gr.update(choices=state["control_history"], value=None),
            gr.update(choices=state["text_history"], value=None),
            _history_text(state["control_history"]),
            _history_text(state["text_history"]),
            "Prompt history saved.",
        )

    def _clear_voice_history(remember: bool, target_history_text: str):
        state = _load_ui_state(state_path)
        state["remember"] = bool(remember)
        state["control_history"] = []
        state["text_history"] = _dedupe_history_lines(target_history_text)
        _save_ui_state(state_path, state)
        return (
            gr.update(choices=[], value=None),
            "",
            "Voice/control prompt history cleared.",
        )

    def _clear_target_history(remember: bool, control_history_text: str):
        state = _load_ui_state(state_path)
        state["remember"] = bool(remember)
        state["control_history"] = _dedupe_history_lines(control_history_text)
        state["text_history"] = []
        _save_ui_state(state_path, state)
        return (
            gr.update(choices=[], value=None),
            "",
            "Target text history cleared.",
        )

    def _save_voice(remember: bool, voice_name: str, audio_path: Optional[str], prompt_text_value: str):
        state = _load_ui_state(state_path)
        state["remember"] = bool(remember)
        if not remember:
            _save_ui_state(state_path, state)
            return gr.update(choices=_voice_choices(state)), "Enable memory before saving voices.", gr.update()
        if not audio_path:
            return gr.update(choices=_voice_choices(state)), "Upload or record a reference audio first.", gr.update()

        name = (voice_name or "").strip() or Path(audio_path).stem or "Voice"
        voice_library_dir.mkdir(parents=True, exist_ok=True)
        destination = voice_library_dir / _safe_voice_filename(name, audio_path)
        shutil.copy2(audio_path, destination)

        state["voices"] = [voice for voice in state["voices"] if voice.get("name") != name]
        state["voices"].insert(
            0,
            {
                "name": name,
                "path": str(destination),
                "prompt_text": (prompt_text_value or "").strip(),
            },
        )
        _save_ui_state(state_path, state)
        return (
            gr.update(choices=_voice_choices(state), value=name),
            f"Saved voice: {name}",
            gr.update(value=""),
        )

    def _load_voice(selected_voice: Optional[str]):
        if not selected_voice:
            return gr.update(), gr.update(), ""
        state = _load_ui_state(state_path)
        for voice in state.get("voices", []):
            if voice.get("name") == selected_voice:
                path = voice.get("path")
                if path and Path(path).exists():
                    return (
                        gr.update(value=path),
                        gr.update(value=voice.get("prompt_text", "")),
                        f"Loaded voice: {selected_voice}",
                    )
                return gr.update(), gr.update(), f"Missing audio file for: {selected_voice}"
        return gr.update(), gr.update(), "Saved voice not found."

    def _build_api_commands(
        target_text_value: str,
        control_instruction_value: str,
        ref_wav: Optional[str],
        use_prompt_text: bool,
        prompt_text_value: str,
        cfg_value: float,
        do_normalize: bool,
        denoise: bool,
        dit_steps: int,
    ) -> tuple[str, str, str]:
        payload = {
            "text": target_text_value or "",
            "control_instruction": "" if use_prompt_text else (control_instruction_value or ""),
            "cfg_value": cfg_value,
            "normalize": bool(do_normalize),
            "denoise": bool(denoise),
            "inference_timesteps": int(dit_steps),
        }
        note = f"Command targets the active Web UI/API process: `{model_id or 'unknown'}`."
        if ref_wav and supports_reference_audio:
            payload["reference_wav_path"] = ref_wav
        elif ref_wav:
            note = (
                "Reference audio is not included because this Web UI/API process is using "
                f"`{model_id}`. Start the VoxCPM2 option to use voice cloning."
            )
        if use_prompt_text and prompt_text_value and supports_reference_audio:
            payload["prompt_text"] = prompt_text_value
        elif use_prompt_text and prompt_text_value:
            note = (
                "Prompt transcript is not included because this Web UI/API process is using "
                f"`{model_id}`. Start the VoxCPM2 option to use transcript-guided cloning."
            )

        endpoint = api_base_url + "/v1/audio/speech"
        payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        curl_command = (
            f"curl -X POST {_shell_single_quote(endpoint)} "
            f"-H 'Content-Type: application/json' "
            f"-d {_shell_single_quote(payload_json)} "
            "--output speech.wav"
        )
        powershell_command = (
            f"Invoke-WebRequest -Uri {_powershell_single_quote(endpoint)} "
            "-Method Post "
            "-ContentType 'application/json; charset=utf-8' "
            f"-Body {_powershell_single_quote(payload_json)} "
            "-OutFile 'speech.wav'"
        )
        return curl_command, powershell_command, note

    initial_state = _load_ui_state(state_path)
    I18N = app_module.I18N

    with gr.Blocks() as interface:
        gr.HTML(
            '<div class="logo-container">'
            '<img src="/gradio_api/file=assets/voxcpm_logo.png" alt="VoxCPM Logo">'
            "</div>"
        )
        gr.Markdown(I18N("usage_instructions"))
        gr.Markdown(
            f"**Active model:** `{model_id or 'unknown'}`"
            + (" - reference audio cloning enabled." if supports_reference_audio else " - voice design only; start VoxCPM2 for reference audio cloning.")
        )

        with gr.Row():
            with gr.Column():
                reference_wav = gr.Audio(
                    sources=["upload", "microphone"],
                    type="filepath",
                    label=I18N("reference_audio_label"),
                )
                remember_inputs = gr.Checkbox(
                    value=initial_state["remember"],
                    label="Remember prompts and saved voices",
                    info="Stores prompt history and copied reference voices in this launcher's data folder.",
                    elem_classes=["switch-toggle"],
                )
                with gr.Accordion("Saved voice library", open=False):
                    saved_voice = gr.Dropdown(
                        choices=_voice_choices(initial_state),
                        label="Saved voices",
                        interactive=True,
                    )
                    voice_name = gr.Textbox(
                        value="",
                        label="Name for current reference voice",
                        placeholder="e.g. Warm narrator / Maria calm / Old radio voice",
                        lines=1,
                    )
                    save_voice_btn = gr.Button("Save current reference voice", size="sm")
                    voice_status = gr.Markdown("")
                show_prompt_text = gr.Checkbox(
                    value=False,
                    label=I18N("show_prompt_text_label"),
                    info=I18N("show_prompt_text_info"),
                    elem_classes=["switch-toggle"],
                )
                prompt_text = gr.Textbox(
                    value="",
                    label=I18N("prompt_text_label"),
                    placeholder=I18N("prompt_text_placeholder"),
                    lines=2,
                    visible=False,
                )
                control_instruction = gr.Textbox(
                    value="",
                    label=I18N("control_label"),
                    placeholder=I18N("control_placeholder"),
                    lines=2,
                )
                text = gr.Textbox(
                    value=app_module.DEFAULT_TARGET_TEXT,
                    label=I18N("target_text_label"),
                    lines=3,
                )
                with gr.Accordion("Prompt history", open=False):
                    control_history = gr.Dropdown(
                        choices=initial_state["control_history"],
                        label="Voice / Control prompt history",
                        interactive=True,
                    )
                    text_history = gr.Dropdown(
                        choices=initial_state["text_history"],
                        label="Target text history",
                        interactive=True,
                    )
                    gr.Markdown("Newest entries are shown first. Selecting an entry fills the matching input.")
                    with gr.Accordion("Edit prompt history", open=False):
                        control_history_editor = gr.Textbox(
                            value=_history_text(initial_state["control_history"]),
                            label="Voice / Control prompts, newest first",
                            info="One prompt per line. Edit text or delete lines, then save.",
                            lines=7,
                        )
                        text_history_editor = gr.Textbox(
                            value=_history_text(initial_state["text_history"]),
                            label="Target texts, newest first",
                            info="One target text per line. Edit text or delete lines, then save.",
                            lines=7,
                        )
                        with gr.Row():
                            save_history_btn = gr.Button("Save history edits", size="sm")
                            clear_control_history_btn = gr.Button("Clear voice prompts", size="sm")
                            clear_text_history_btn = gr.Button("Clear target texts", size="sm")
                        history_status = gr.Markdown("")

                with gr.Accordion(I18N("advanced_settings_title"), open=False):
                    DoDenoisePromptAudio = gr.Checkbox(
                        value=False,
                        label=I18N("ref_denoise_label"),
                        elem_classes=["switch-toggle"],
                        info=I18N("ref_denoise_info"),
                    )
                    DoNormalizeText = gr.Checkbox(
                        value=False,
                        label=I18N("normalize_label"),
                        elem_classes=["switch-toggle"],
                        info=I18N("normalize_info"),
                    )
                    cfg_value = gr.Slider(
                        minimum=1.0,
                        maximum=3.0,
                        value=2.0,
                        step=0.1,
                        label=I18N("cfg_label"),
                        info=I18N("cfg_info"),
                    )
                    dit_steps = gr.Slider(
                        minimum=1,
                        maximum=50,
                        value=10,
                        step=1,
                        label=I18N("dit_steps_label"),
                        info=I18N("dit_steps_info"),
                    )

                run_btn = gr.Button(I18N("generate_btn"), variant="primary", size="lg")

            with gr.Column():
                audio_output = gr.Audio(label=I18N("generated_audio_label"))
                with gr.Accordion("API curl", open=True):
                    with gr.Row():
                        curl_command = gr.Textbox(
                            value="Click Refresh API commands to generate curl from the current UI fields.",
                            label="curl one-liner",
                            lines=2,
                            max_lines=3,
                            interactive=False,
                            scale=8,
                        )
                        copy_curl_btn = gr.Button("Copy curl", size="sm", scale=1)
                    with gr.Row():
                        powershell_command = gr.Textbox(
                            value="Click Refresh API commands to generate PowerShell from the current UI fields.",
                            label="PowerShell one-liner",
                            lines=2,
                            max_lines=3,
                            interactive=False,
                            scale=8,
                        )
                        copy_powershell_btn = gr.Button("Copy PowerShell", size="sm", scale=1)
                    refresh_curl_btn = gr.Button("Refresh API commands", size="sm")
                    copy_status = gr.Markdown("")
                    api_command_note = gr.Markdown(
                        f"Command targets the active Web UI/API process: `{model_id or 'unknown'}`."
                    )
                    gr.Markdown(
                        "Both commands call `/v1/audio/speech` and save `speech.wav`. The curl version is best for Bash/macOS/Linux; the PowerShell version is best for Windows PowerShell."
                    )
                gr.Markdown(I18N("examples_footer"))

        show_prompt_text.change(
            fn=_on_toggle_instant,
            inputs=[show_prompt_text],
            outputs=[prompt_text, control_instruction],
        ).then(
            fn=_run_asr_if_needed,
            inputs=[show_prompt_text, reference_wav],
            outputs=[prompt_text],
        )

        remember_inputs.change(fn=_set_remember, inputs=[remember_inputs], outputs=[voice_status], api_name=False)
        save_voice_btn.click(
            fn=_save_voice,
            inputs=[remember_inputs, voice_name, reference_wav, prompt_text],
            outputs=[saved_voice, voice_status, voice_name],
            show_progress=False,
            api_name=False,
        )
        saved_voice.change(
            fn=_load_voice,
            inputs=[saved_voice],
            outputs=[reference_wav, prompt_text, voice_status],
            show_progress=False,
            api_name=False,
        )
        control_history.change(
            fn=_apply_voice_history_value,
            inputs=[control_history, show_prompt_text],
            outputs=[control_instruction, prompt_text],
            show_progress=False,
            api_name=False,
        )
        text_history.change(
            fn=_apply_history_value,
            inputs=[text_history],
            outputs=[text],
            show_progress=False,
            api_name=False,
        )
        refresh_curl_btn.click(
            fn=_build_api_commands,
            inputs=[
                text,
                control_instruction,
                reference_wav,
                show_prompt_text,
                prompt_text,
                cfg_value,
                DoNormalizeText,
                DoDenoisePromptAudio,
                dit_steps,
            ],
            outputs=[curl_command, powershell_command, api_command_note],
            show_progress=False,
            api_name=False,
        )
        copy_curl_btn.click(
            fn=None,
            inputs=[curl_command],
            outputs=[copy_status],
            js="async (command) => { await navigator.clipboard.writeText(command || ''); return 'Copied curl command.'; }",
            show_progress=False,
            api_name=False,
        )
        copy_powershell_btn.click(
            fn=None,
            inputs=[powershell_command],
            outputs=[copy_status],
            js="async (command) => { await navigator.clipboard.writeText(command || ''); return 'Copied PowerShell command.'; }",
            show_progress=False,
            api_name=False,
        )
        save_history_btn.click(
            fn=_save_history_editor,
            inputs=[remember_inputs, control_history_editor, text_history_editor],
            outputs=[
                control_history,
                text_history,
                control_history_editor,
                text_history_editor,
                history_status,
            ],
            show_progress=False,
            api_name=False,
        )
        clear_control_history_btn.click(
            fn=_clear_voice_history,
            inputs=[remember_inputs, text_history_editor],
            outputs=[control_history, control_history_editor, history_status],
            show_progress=False,
            api_name=False,
        )
        clear_text_history_btn.click(
            fn=_clear_target_history,
            inputs=[remember_inputs, control_history_editor],
            outputs=[text_history, text_history_editor, history_status],
            show_progress=False,
            api_name=False,
        )
        run_btn.click(
            fn=_save_prompt_history,
            inputs=[remember_inputs, text, control_instruction, show_prompt_text, prompt_text],
            outputs=[control_history, text_history, control_history_editor, text_history_editor],
            show_progress=False,
            api_name=False,
        )
        run_btn.click(
            fn=_build_api_commands,
            inputs=[
                text,
                control_instruction,
                reference_wav,
                show_prompt_text,
                prompt_text,
                cfg_value,
                DoNormalizeText,
                DoDenoisePromptAudio,
                dit_steps,
            ],
            outputs=[curl_command, powershell_command, api_command_note],
            show_progress=False,
            api_name=False,
        )
        run_btn.click(
            fn=_generate,
            inputs=[
                text,
                control_instruction,
                reference_wav,
                show_prompt_text,
                prompt_text,
                cfg_value,
                DoNormalizeText,
                DoDenoisePromptAudio,
                dit_steps,
            ],
            outputs=[audio_output],
            show_progress=True,
            api_name="generate",
        )

    return interface
