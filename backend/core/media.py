import os
import json
import base64
import hashlib
from pathlib import Path
import time
import uuid
import asyncio
import httpx
import cv2
import numpy as np
import imageio.v2 as imageio
from PIL import Image
import io
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
from backend.core.credentials import load_settings
from backend.core.paths import DATA_DIR

load_dotenv()

MEDIA_DIR = str(DATA_DIR / 'media')
IMAGES_DIR = os.path.join(MEDIA_DIR, "images")
VIDEOS_DIR = os.path.join(MEDIA_DIR, "videos")
GALLERY_INDEX = os.path.join(MEDIA_DIR, "gallery.json")

os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(VIDEOS_DIR, exist_ok=True)

IMAGE_MODELS = {
    "flux.1-dev": "black-forest-labs/flux.1-dev",
    "flux.1-schnell": "black-forest-labs/flux.1-schnell",
    "sd-3.5-large": "stabilityai/stable-diffusion-3.5-large",
    "sdxl": "stabilityai/stable-diffusion-xl",
    "sana": "nvidia/sana"
}

VIDEO_MODELS = {
    "cosmos-1.0-diffusion-7b": "nvidia/cosmos-1.0-diffusion-7b",
    "cosmos-1.0-diffusion-14b": "nvidia/cosmos-1.0-diffusion-14b",
    "cosmos-1.0-autoregressive-4b": "nvidia/cosmos-1.0-autoregressive-4b",
    "cosmos-1.0-autoregressive-12b": "nvidia/cosmos-1.0-autoregressive-12b"
}

class MediaEngine:
    """
    NVIDIA NIM Generative Visual and Video Studio Engine.
    Powers FLUX.1, SD 3.5, Sana, and NVIDIA Cosmos 1.0 Diffusion / Autoregressive video generation.
    Includes anti-blackout validation and multi-model fallback.
    """

    @classmethod
    def _get_api_key(cls) -> str:
        config = load_settings()
        if config.get('settingRoutingPolicy', 'local_only') not in ('balanced', 'nvidia_only'):
            raise PermissionError('Cloud media requires Balanced or NVIDIA Only routing in workspace privacy settings.')
        return config.get('settingKeyNvidia') or os.getenv('NVIDIA_API_KEY', '')

    @classmethod
    def _get_desktop_dir(cls) -> str:
        user_profile = os.environ.get("USERPROFILE", "")
        desktop = os.path.join(user_profile, "Desktop")
        if os.path.exists(desktop):
            return desktop
        return MEDIA_DIR

    @classmethod
    def _save_gallery_record(cls, record: Dict[str, Any]):
        gallery = []
        if os.path.exists(GALLERY_INDEX):
            try:
                with open(GALLERY_INDEX, "r", encoding="utf-8") as f:
                    gallery = json.load(f)
            except Exception:
                gallery = []
        gallery.insert(0, record)
        with open(GALLERY_INDEX, "w", encoding="utf-8") as f:
            json.dump(gallery[:200], f, indent=2)

    @classmethod
    async def generate_image(
        cls,
        prompt: str,
        negative_prompt: str = "",
        model: str = "black-forest-labs/flux.1-dev",
        aspect_ratio: str = "16:9",
        steps: int = 28,
        cfg_scale: float = 3.5,
        seed: Optional[int] = None
    ) -> Dict[str, Any]:
        api_key = cls._get_api_key()
        if not api_key:
            raise ValueError("NVIDIA_API_KEY is not configured in Settings or .env.")

        # Clean prompt without stacking repetitive modifiers that trigger safety blackouts
        clean_prompt = prompt.strip()
        candidate_models = [
            IMAGE_MODELS.get(model, model),
            "black-forest-labs/flux.1-schnell",
            "stabilityai/stable-diffusion-3.5-large"
        ]

        img_bytes = None
        used_model = None

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        async with httpx.AsyncClient() as client:
            for cand_model in candidate_models:
                if "/" not in cand_model:
                    cand_model = f"black-forest-labs/{cand_model}"
                url = f"https://ai.api.nvidia.com/v1/genai/{cand_model}"

                payload: Dict[str, Any] = {"prompt": clean_prompt}
                if "stabilityai" in cand_model or "sd" in cand_model:
                    if negative_prompt:
                        payload["negative_prompt"] = negative_prompt
                    if cfg_scale:
                        payload["cfg_scale"] = cfg_scale
                    if steps:
                        payload["steps"] = steps

                try:
                    response = await client.post(url, headers=headers, json=payload, timeout=90.0)
                    if response.status_code == 422:
                        response = await client.post(url, headers=headers, json={"prompt": clean_prompt}, timeout=90.0)

                    if response.status_code != 200:
                        continue

                    data = response.json()
                    artifacts = data.get("artifacts", [])
                    if not artifacts:
                        continue

                    first_art = artifacts[0]
                    # Check for safety filter blackout
                    if first_art.get("finishReason") == "CONTENT_FILTERED":
                        print(f"[IMAGE GEN] {cand_model} flagged CONTENT_FILTERED, trying next model...")
                        continue

                    b64_content = first_art.get("base64", "")
                    if not b64_content:
                        continue

                    decoded = base64.b64decode(b64_content)
                    
                    # Validate image is not pure pitch black
                    test_im = Image.open(io.BytesIO(decoded))
                    arr = np.array(test_im)
                    if arr.mean() < 2.0:
                        print(f"[IMAGE GEN] {cand_model} returned pure black image (mean {arr.mean():.1f}), trying fallback...")
                        continue

                    img_bytes = decoded
                    used_model = cand_model
                    break
                except Exception as ex:
                    print(f"[IMAGE GEN] Error trying {cand_model}: {ex}")
                    continue

        if not img_bytes:
            raise ValueError("Failed to generate image from NVIDIA NIM API (all model attempts returned empty or filtered).")

        item_id = str(uuid.uuid4())[:8]
        filename = f"nvidia_image_{item_id}.png"
        local_path = os.path.join(IMAGES_DIR, filename)
        desktop_path = os.path.join(cls._get_desktop_dir(), filename)

        with open(local_path, "wb") as f:
            f.write(img_bytes)

        try:
            with open(desktop_path, "wb") as f:
                f.write(img_bytes)
        except Exception:
            pass

        record = {
            "id": item_id,
            "type": "image",
            "prompt": prompt,
            "model": used_model,
            "aspect_ratio": aspect_ratio,
            "filename": filename,
            "local_path": local_path,
            "desktop_path": desktop_path,
            "relative_url": f"/media/images/{filename}",
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        cls._save_gallery_record(record)
        return record

    @classmethod
    async def generate_video(
        cls,
        prompt: str,
        model: str = "nvidia/cosmos-1.0-diffusion-7b",
        num_frames: int = 96,
        fps: int = 24,
        guidance_scale: float = 7.0,
        seed: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Generates video via local Cosmos NIM container (if running) or synthesizes
        a cinematic motion video via NVIDIA FLUX.1 + HTML5-compatible H.264 encoding.
        Success requires persisted nonempty bytes; codec/playback readiness is
        separate from persistence verification.
        """
        api_key = cls._get_api_key()
        publisher_model = VIDEO_MODELS.get(model, model)
        if "/" not in publisher_model:
            publisher_model = f"nvidia/{publisher_model}"

        item_id = str(uuid.uuid4())[:8]
        filename = f"nvidia_cosmos_{item_id}.mp4"
        local_path = os.path.join(VIDEOS_DIR, filename)
        desktop_path = os.path.join(cls._get_desktop_dir(), filename)

        # 1. Try local/custom NIM container if available
        custom_nim_url = os.getenv("COSMOS_NIM_URL", "").strip()
        local_urls = [custom_nim_url] if custom_nim_url else ["http://127.0.0.1:8000/v1/infer", "http://localhost:8000/v1/infer"]
        
        video_bytes = None
        nim_payload = None
        for l_url in local_urls:
            if not l_url: continue
            try:
                async with httpx.AsyncClient() as client:
                    res = await client.post(l_url, json={"prompt": prompt, "num_frames": num_frames}, timeout=5.0)
                    if res.status_code == 200:
                        data = res.json()
                        if "artifacts" in data and len(data["artifacts"]) > 0:
                            b64 = data["artifacts"][0].get("base64", "")
                            nim_payload = b64
                            break
            except Exception:
                pass

        if nim_payload is not None:
            # Invalid successful responses must not silently become a different
            # generation method, nor create a success/gallery receipt.
            try:
                video_bytes = base64.b64decode(nim_payload, validate=True)
            except (ValueError,TypeError):
                raise ValueError('Cosmos returned invalid video bytes.') from None
            if not video_bytes:
                raise ValueError('Cosmos returned empty video bytes.')
            with open(local_path, 'xb') as handle:
                handle.write(video_bytes)
                handle.flush()
                os.fsync(handle.fileno())
            if Path(local_path).read_bytes() != video_bytes:
                raise IOError('Persisted video failed byte verification.')

        # 2. If no local container, synthesize cinematic camera video using NVIDIA FLUX.1 keyframe base
        if not video_bytes:
            print('[VIDEO SYNTH] Generating still-image animation.')
            img_rec = await cls.generate_image(
                prompt=prompt,
                model="black-forest-labs/flux.1-dev",
                aspect_ratio="16:9"
            )
            base_img_path = img_rec["local_path"]
            
            # Load image with PIL in RGB
            pil_img = Image.open(base_img_path).convert("RGB")
            target_w = 864  # Divisible by 16 for H.264 compliance
            target_h = 480  # Divisible by 16
            pil_img = pil_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
            
            # Double check pixel mean
            arr_check = np.array(pil_img)
            if arr_check.mean() < 5.0:
                print(f"[VIDEO SYNTH] Base image has low brightness ({arr_check.mean():.1f}), applying lighting enhancement...")
                # Apply gamma correction / auto contrast
                pil_img = Image.fromarray(np.clip(arr_check * 1.5 + 20, 0, 255).astype(np.uint8))

            # Generate smooth cinematic zoom/pan motion across frames
            total_frames = max(72, num_frames)
            
            # Write video using standard H.264 codec (universal browser support)
            writer = imageio.get_writer(
                local_path,
                format='FFMPEG',
                mode='I',
                fps=fps,
                codec='libx264',
                pixelformat='yuv420p',
                macro_block_size=16
            )

            for i in range(total_frames):
                t = i / float(total_frames)
                # Subtle cinematic zoom (1.0 -> 1.14)
                scale = 1.0 + 0.14 * (1.0 - np.cos(t * np.pi)) / 2.0
                # Subtle camera pan
                dx = int(24 * np.sin(t * np.pi))
                dy = int(12 * np.sin(t * np.pi))

                scaled_w = int(target_w * scale)
                scaled_h = int(target_h * scale)
                scaled_img = pil_img.resize((scaled_w, scaled_h), Image.Resampling.BILINEAR)
                scaled_arr = np.array(scaled_img)

                # Crop back to target dimensions
                x1 = max(0, (scaled_w - target_w) // 2 + dx)
                y1 = max(0, (scaled_h - target_h) // 2 + dy)
                x2 = min(scaled_w, x1 + target_w)
                y2 = min(scaled_h, y1 + target_h)

                crop = scaled_arr[y1:y2, x1:x2]
                if crop.shape[0] != target_h or crop.shape[1] != target_w:
                    crop = np.array(Image.fromarray(crop).resize((target_w, target_h)))

                # Write frame to video (RGB)
                writer.append_data(crop)

            writer.close()
            print(f"[VIDEO SYNTH] Successfully encoded vibrant H.264 MP4 ({total_frames} frames) to {local_path}")

        if not Path(local_path).is_file() or Path(local_path).stat().st_size == 0:
            raise IOError('Video output was not persisted.')
        persisted = Path(local_path).read_bytes()
        digest = hashlib.sha256(persisted).hexdigest()

        # Desktop copy is optional; report absence accurately.
        try:
            if os.path.exists(local_path):
                with open(local_path, "rb") as f_in:
                    with open(desktop_path, "wb") as f_out:
                        f_out.write(f_in.read())
        except Exception:
            desktop_path = None

        record = {
            "id": item_id,
            "type": "video",
            "generation_method": "cosmos_nim" if video_bytes else "still_image_animation",
            "sha256": digest,
            "byte_size": len(persisted),
            "provider": "local_nim" if video_bytes else "nvidia_image_plus_local_encoder",
            "prompt": prompt,
            "model": publisher_model if video_bytes else "flux-image-pan-zoom",
            "filename": filename,
            "local_path": local_path,
            "desktop_path": desktop_path,
            "relative_url": f"/media/videos/{filename}",
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        cls._save_gallery_record(record)
        return record

    @classmethod
    def get_gallery(cls) -> List[Dict[str, Any]]:
        if os.path.exists(GALLERY_INDEX):
            try:
                with open(GALLERY_INDEX, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []
