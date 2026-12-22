"""
ComfyUI-Kling-4-5 — Zero-VRAM ComfyUI custom nodes for Kuaishou Kling 4.5 (Kling 4.5 Preview).

Nodes included:
  1. Kling45TextToVideo        — 3–45s (or "auto") single-pass native 44.1 kHz stereo audio video, up to 52,000 chars
  2. Kling45FirstLastFrame     — First Frame, Last-Frame-Only, or First+Last Frame I2V (accepts ComfyUI IMAGE tensors or URLs)
  3. Kling45AnimeSakugaStudio  — 2D Anime & 4-Beat Sakuga Fight Builder (anti-3D drift + 180-deg spatial lock + JA/EN lip-sync)
  4. Kling45DraftTo1080P       — Upgrades any 14-day 480p Sample taskId to frame-locked 1080p ($0.16745/s, saves 40.7%–64%)

Docs & Workflow Guide: https://apimodels.app/kling-4-5-comfyui
Interactive 2D Anime Studio: https://apimodels.app/kling-4-5-anime
Playground & API: https://apimodels.app/models/kling-4.5
"""

from __future__ import annotations

import base64
import io
import json
import os
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

DEFAULT_ENDPOINT = "https://api.apimodels.app/v1/video/generations"
MODELS = ["kling-4.5", "kling-4.5-preview"]
RESOLUTIONS = ["480p", "1080p"]
ASPECT_RATIOS = ["16:9", "9:16", "21:9", "4:3", "1:1", "3:4", "adaptive"]
ANIME_STYLES = [
    "2D Theatrical Japanese Sakuga (Hand-Drawn Cel, Zero 3D CGI)",
    "90s Retro Cel Anime (Film Grain, Paint Bleed, High-Contrast Shadows)",
    "Shinkai Golden-Hour Dramatic Lighting (Volumetric Clouds, Lens Flare)",
    "Dark Seinen Ink & Monochrome Impact Frames (Sumi-e Slash Lines)",
]


def _resolve_api_key(api_key: str) -> str:
    key = (api_key or "").strip() or os.environ.get("APIMODELS_API_KEY", "").strip()
    if not key:
        cred_path = Path.home() / ".apimodels" / "credentials.json"
        if cred_path.is_file():
            try:
                data = json.loads(cred_path.read_text(encoding="utf-8"))
                key = str(data.get("apiKey") or data.get("api_key") or "").strip()
            except Exception:
                pass
    if not key:
        raise ValueError(
            "Missing APIMODELS API key. Paste your sk_... key into api_key, export APIMODELS_API_KEY, "
            "or claim $0.20 free trial credit (covers one 3s 480p draft at $0.125) at https://apimodels.app/kling-4-5-comfyui"
        )
    return key


def _output_dir() -> Path:
    try:
        import folder_paths  # type: ignore
        return Path(folder_paths.get_output_directory())
    except Exception:
        out = Path(tempfile.gettempdir()) / "comfyui_kling_4_5_outputs"
        out.mkdir(parents=True, exist_ok=True)
        return out


def _image_tensor_to_data_uri(image_tensor: Any) -> str:
    import numpy as np
    from PIL import Image

    if image_tensor is None:
        return ""
    arr = image_tensor.detach().cpu().numpy() if hasattr(image_tensor, "detach") else image_tensor
    if arr.ndim == 4:
        arr = arr[0]
    frame = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    pil = Image.fromarray(frame)
    buf = io.BytesIO()
    pil.save(buf, format="JPEG", quality=93)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def validate_kling45_request(body: Dict[str, Any]) -> Dict[str, Any]:
    if "draft_task_id" in body and body["draft_task_id"]:
        if not str(body["draft_task_id"]).strip():
            raise ValueError("draft_task_id cannot be empty.")
        return body

    prompt = str(body.get("prompt") or "").strip()
    has_frame = bool(body.get("first_frame_url") or body.get("last_frame_url"))
    if not prompt and not has_frame:
        raise ValueError("Kling 4.5 requires a prompt (or first_frame_url / last_frame_url for I2V).")
    if len(prompt) > 52000:
        raise ValueError(f"prompt length ({len(prompt)}) exceeds Kling 4.5 52,000-character limit.")

    res = body.get("resolution", "480p")
    if res not in RESOLUTIONS:
        raise ValueError(f"resolution '{res}' invalid; Kling 4.5 supports {RESOLUTIONS}.")

    dur = body.get("duration", 5)
    if dur != "auto" and not (isinstance(dur, int) and 3 <= dur <= 45):
        raise ValueError("duration must be an integer from 3 to 45, or 'auto'.")

    if "aspect_ratio" in body and body["aspect_ratio"] not in ASPECT_RATIOS:
        raise ValueError(f"aspect_ratio '{body['aspect_ratio']}' invalid; must be one of {ASPECT_RATIOS}.")

    return body


def _submit_and_poll(
    body: Dict[str, Any],
    api_key: str,
    endpoint: str = DEFAULT_ENDPOINT,
    poll_interval_sec: int = 5,
    timeout_sec: int = 900,
    download_mp4: bool = True,
) -> Tuple[str, str, str]:
    validate_kling45_request(body)
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "ComfyUI-Kling-4-5/1.0.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            created = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Kling 4.5 submit HTTP {exc.code}: {detail}") from exc

    data = created.get("data") or created
    task_id = str(data.get("taskId") or data.get("task_id") or "")
    if not task_id:
        raise RuntimeError(f"Unexpected Kling 4.5 response without taskId: {created}")

    deadline = time.time() + timeout_sec
    video_url = ""
    while time.time() < deadline:
        time.sleep(poll_interval_sec)
        poll_req = urllib.request.Request(
            f"{endpoint}?task_id={task_id}",
            headers={"Authorization": f"Bearer {api_key}", "User-Agent": "ComfyUI-Kling-4-5/1.0.0"},
        )
        with urllib.request.urlopen(poll_req, timeout=30) as resp:
            polled = json.loads(resp.read().decode("utf-8"))
        pdata = polled.get("data") or polled
        state = str(pdata.get("state") or pdata.get("status") or "").lower()
        if state in ("completed", "succeeded", "success"):
            urls = pdata.get("resultUrls") or pdata.get("result_urls") or []
            video_url = str(urls[0] if urls else pdata.get("video_url") or pdata.get("url") or "")
            break
        if state in ("failed", "canceled", "error"):
            raise RuntimeError(f"Kling 4.5 task {task_id} failed ($0.00 billed): {pdata}")
    else:
        raise TimeoutError(f"Kling 4.5 task {task_id} still running after {timeout_sec}s; poll ?task_id={task_id}")

    local_path = ""
    if download_mp4 and video_url:
        res_tag = "1080p_upgrade" if body.get("draft_task_id") else str(body.get("resolution", "mp4"))
        target = _output_dir() / f"kling45_{res_tag}_{task_id}.mp4"
        urllib.request.urlretrieve(video_url, str(target))
        local_path = str(target)

    return (video_url, local_path, task_id)


class Kling45TextToVideo:
    CATEGORY = "Kling 4.5 (Preview)"
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("video_url", "local_mp4_path", "task_id")
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": (
                        "Shot 1 [00:00-00:05]: 35mm anamorphic tracking shot through a rain-drenched Neo-Tokyo alley, "
                        "neon reflections rippling across wet asphalt, distant thunder.\n"
                        "Shot 2 [00:05-00:10]: Medium close-up as a courier lifts her visor and speaks clearly: "
                        "\"Signal locked. Launching in three.\""
                    ),
                }),
                "model": (MODELS, {"default": "kling-4.5"}),
                "resolution": (RESOLUTIONS, {"default": "480p"}),
                "duration": ("INT", {"default": 10, "min": 3, "max": 45, "step": 1}),
                "auto_duration": ("BOOLEAN", {"default": False}),
                "aspect_ratio": (ASPECT_RATIOS, {"default": "16:9"}),
            },
            "optional": {
                "api_key": ("STRING", {"default": ""}),
                "download_mp4": ("BOOLEAN", {"default": True}),
            },
        }

    def generate(
        self,
        prompt: str,
        model: str,
        resolution: str,
        duration: int,
        auto_duration: bool,
        aspect_ratio: str,
        api_key: str = "",
        download_mp4: bool = True,
    ) -> Tuple[str, str, str]:
        key = _resolve_api_key(api_key)
        body: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "duration": "auto" if auto_duration else int(duration),
            "aspect_ratio": aspect_ratio,
        }
        return _submit_and_poll(body, key, download_mp4=download_mp4)


class Kling45FirstLastFrame:
    CATEGORY = "Kling 4.5 (Preview)"
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("video_url", "local_mp4_path", "task_id")
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {
                    "multiline": True,
                    "default": "Smooth camera push-in preserving exact character design, natural hair and cloth physics, crisp ambient foley.",
                }),
                "model": (MODELS, {"default": "kling-4.5"}),
                "resolution": (RESOLUTIONS, {"default": "480p"}),
                "duration": ("INT", {"default": 10, "min": 3, "max": 45, "step": 1}),
                "auto_duration": ("BOOLEAN", {"default": False}),
            },
            "optional": {
                "first_frame_image": ("IMAGE",),
                "last_frame_image": ("IMAGE",),
                "first_frame_url": ("STRING", {"default": ""}),
                "last_frame_url": ("STRING", {"default": ""}),
                "api_key": ("STRING", {"default": ""}),
                "download_mp4": ("BOOLEAN", {"default": True}),
            },
        }

    def generate(
        self,
        prompt: str,
        model: str,
        resolution: str,
        duration: int,
        auto_duration: bool,
        first_frame_image: Any = None,
        last_frame_image: Any = None,
        first_frame_url: str = "",
        last_frame_url: str = "",
        api_key: str = "",
        download_mp4: bool = True,
    ) -> Tuple[str, str, str]:
        key = _resolve_api_key(api_key)
        first = (first_frame_url or "").strip() or _image_tensor_to_data_uri(first_frame_image)
        last = (last_frame_url or "").strip() or _image_tensor_to_data_uri(last_frame_image)
        if not first and not last:
            raise ValueError("Provide at least one keyframe via first_frame_image / first_frame_url or last_frame_image / last_frame_url.")

        body: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "resolution": resolution,
            "duration": "auto" if auto_duration else int(duration),
        }
        if first:
            body["first_frame_url"] = first
        if last:
            body["last_frame_url"] = last
        return _submit_and_poll(body, key, download_mp4=download_mp4)


def build_four_beat_sakuga_prompt(
    anime_style: str,
    spatial_anchor: str,
    beat1_anticipation: str,
    beat2_speed_ramp: str,
    beat3_impact_frame: str,
    beat4_follow_through: str,
    spoken_dialogue: str = "",
) -> str:
    parts = [
        f"Style lock: {anime_style}. Crisp 2D hand-drawn key animation on 1s and 2s, clean ink linework, flat cel shading, zero 3D CGI plastic look, zero live-action drift.",
        f"180-degree camera axis lock: {spatial_anchor.strip()}",
        f"Beat 1 [Anticipation]: {beat1_anticipation.strip()}",
        f"Beat 2 [Speed-Ramp & 2D Smear Frames]: {beat2_speed_ramp.strip()}",
        f"Beat 3 [Monochrome Impact Frame]: {beat3_impact_frame.strip()}",
        f"Beat 4 [Follow-Through & Settle]: {beat4_follow_through.strip()}",
    ]
    if (spoken_dialogue or "").strip():
        parts.append(f"Native synced voice & foley: {spoken_dialogue.strip()}")
    return "\n".join(parts)


class Kling45AnimeSakugaStudio:
    CATEGORY = "Kling 4.5 (Preview)"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("video_url", "local_mp4_path", "task_id", "compiled_sakuga_prompt")
    FUNCTION = "generate"

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "anime_style": (ANIME_STYLES, {"default": ANIME_STYLES[0]}),
                "spatial_anchor": ("STRING", {
                    "default": "Silver-haired swordsman in crimson haori stays strictly on screen-left; armored rival stays on screen-right across every cut.",
                }),
                "beat1_anticipation": ("STRING", {
                    "multiline": True,
                    "default": "[00:00-00:03] Low-angle wide shot on rain-soaked temple tiles: swordsman lowers center of gravity, thumb clicks katana guard open, raindrops trembling on steel.",
                }),
                "beat2_speed_ramp": ("STRING", {
                    "multiline": True,
                    "default": "[00:03-00:08] Explosive whip-pan dash with elongated 2D hand-drawn smear frames and shattered water splash arcs as he crosses the courtyard in three frames.",
                }),
                "beat3_impact_frame": ("STRING", {
                    "multiline": True,
                    "default": "[00:08-00:11] 2-frame high-contrast black-and-white monochrome impact flash as blades collide, radial spark burst and shockwave ring clearing the rain.",
                }),
                "beat4_follow_through": ("STRING", {
                    "multiline": True,
                    "default": "[00:11-00:15] Tight close-up settle as crimson haori snaps in the wind, chest breathing, sheathing blade with a crisp metallic click.",
                }),
                "spoken_dialogue": ("STRING", {
                    "default": 'Calm, resolute Japanese male voice: "これが新時代の作画——一撃で決める！" with heavy rain, steel clash, and thunder foley.',
                }),
                "resolution": (RESOLUTIONS, {"default": "480p"}),
                "duration": ("INT", {"default": 15, "min": 3, "max": 45, "step": 1}),
                "aspect_ratio": (ASPECT_RATIOS, {"default": "16:9"}),
            },
            "optional": {
                "character_keyframe_image": ("IMAGE",),
                "character_keyframe_url": ("STRING", {"default": ""}),
                "api_key": ("STRING", {"default": ""}),
                "download_mp4": ("BOOLEAN", {"default": True}),
            },
        }

    def generate(
        self,
        anime_style: str,
        spatial_anchor: str,
        beat1_anticipation: str,
        beat2_speed_ramp: str,
        beat3_impact_frame: str,
        beat4_follow_through: str,
        spoken_dialogue: str,
        resolution: str,
        duration: int,
        aspect_ratio: str,
        character_keyframe_image: Any = None,
        character_keyframe_url: str = "",
        api_key: str = "",
        download_mp4: bool = True,
    ) -> Tuple[str, str, str, str]:
        key = _resolve_api_key(api_key)
        compiled = build_four_beat_sakuga_prompt(
            anime_style=anime_style,
            spatial_anchor=spatial_anchor,
            beat1_anticipation=beat1_anticipation,
            beat2_speed_ramp=beat2_speed_ramp,
            beat3_impact_frame=beat3_impact_frame,
            beat4_follow_through=beat4_follow_through,
            spoken_dialogue=spoken_dialogue,
        )
        first = (character_keyframe_url or "").strip() or _image_tensor_to_data_uri(character_keyframe_image)
        body: Dict[str, Any] = {
            "model": "kling-4.5",
            "prompt": compiled,
            "resolution": resolution,
            "duration": int(duration),
        }
        if first:
            body["first_frame_url"] = first
        else:
            body["aspect_ratio"] = aspect_ratio
        video_url, local_path, task_id = _submit_and_poll(body, key, download_mp4=download_mp4)
        return (video_url, local_path, task_id, compiled)


class Kling45DraftTo1080P:
    CATEGORY = "Kling 4.5 (Preview)"
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("video_1080p_url", "local_1080p_mp4_path", "upgrade_task_id")
    FUNCTION = "upgrade"

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "draft_task_id": ("STRING", {"default": ""}),
                "enable_upgrade": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "api_key": ("STRING", {"default": ""}),
                "download_mp4": ("BOOLEAN", {"default": True}),
            },
        }

    def upgrade(
        self,
        draft_task_id: str,
        enable_upgrade: bool,
        api_key: str = "",
        download_mp4: bool = True,
    ) -> Tuple[str, str, str]:
        tid = (draft_task_id or "").strip()
        if not enable_upgrade:
            return ("", "", tid)
        if not tid:
            raise ValueError("Pass a completed 480p Sample task_id from the past 14 days into draft_task_id.")
        key = _resolve_api_key(api_key)
        body = {
            "model": "kling-4.5",
            "draft_task_id": tid,
        }
        return _submit_and_poll(body, key, download_mp4=download_mp4)


NODE_CLASS_MAPPINGS = {
    "Kling45TextToVideo": Kling45TextToVideo,
    "Kling45FirstLastFrame": Kling45FirstLastFrame,
    "Kling45AnimeSakugaStudio": Kling45AnimeSakugaStudio,
    "Kling45DraftTo1080P": Kling45DraftTo1080P,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Kling45TextToVideo": "Kling 4.5 45s Text-to-Video (Preview)",
    "Kling45FirstLastFrame": "Kling 4.5 First / Last Frame I2V",
    "Kling45AnimeSakugaStudio": "Kling 4.5 2D Anime & 4-Beat Sakuga Studio",
    "Kling45DraftTo1080P": "Kling 4.5 480p Draft -> 1080p Upgrade (draft_task_id)",
}
