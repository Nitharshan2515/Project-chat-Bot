"""
free_image_service.py – FREE AI Image Generation for NITHU AI

Uses Pollinations AI (100% FREE, no API key required) as primary provider,
with optional Hugging Face Router (HF_TOKEN) and OpenAI DALL-E (OPENAI_API_KEY) fallbacks.

Supports:
- Multiple aspect ratios
- Style presets
- Local image caching & cleanup
"""

import os
import logging
import re
import time
import hashlib
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
import requests

log = logging.getLogger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────
HF_ENDPOINTS = [
    "black-forest-labs/FLUX.1-schnell",
    "stabilityai/stable-diffusion-xl-base-1.0",
]

# Image storage
IMAGE_DIR = Path(__file__).parent / "static" / "generated_images"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

# Style presets
STYLE_PRESETS = {
    "realistic": "highly detailed, photorealistic, 8k, sharp focus",
    "anime": "anime style, manga, vibrant colors, detailed",
    "artistic": "artistic, oil painting, impressionist style",
    "3d": "3d render, octane render, cinematic lighting, detailed",
    "cinematic": "cinematic, dramatic lighting, film grain, epic",
    "illustration": "digital illustration, concept art, detailed",
}

# Aspect ratios (width, height)
ASPECT_RATIOS = {
    "1:1": (768, 768),
    "16:9": (1024, 576),
    "9:16": (576, 1024),
    "4:3": (800, 600),
    "3:2": (900, 600),
}


def detect_image_request(message: str) -> tuple[bool, str, dict]:
    """
    Detect if the user is requesting an image generation.

    Returns:
        (is_image_request, extracted_prompt, options)

    Options include: style, aspect_ratio
    """
    message_clean = (message or "").strip()
    message_lower = message_clean.lower()

    # Detect style
    style = "realistic"
    for style_name in STYLE_PRESETS:
        if re.search(rf"\b{re.escape(style_name)}\b", message_lower):
            style = style_name
            break

    # Detect aspect ratio
    aspect_ratio = "1:1"
    for ratio in ASPECT_RATIOS:
        if ratio.replace(":", " by ") in message_lower or ratio in message_lower:
            aspect_ratio = ratio
            break

    # Explicit English image patterns (avoid hijacking "create a python script" or "generate ideas")
    patterns = [
        r"^(?:generate|create|make)\s+(?:an?\s+)?(?:image|picture|photo|drawing|art|illustration|wallpaper|logo|portrait)\s*(?:of\s+)?(.+)$",
        r"^draw\s+(?:an?\s+)?(?:image\s+of\s+|picture\s+of\s+)?(.+)$",
        r"^(?:show\s+me\s+)?(?:an?\s+)?(?:image|picture|photo)\s+of\s+(.+)$",
        r"^(?:generate|create)\s+(.+?)\s+(?:image|picture|photo)$",
    ]

    # Tamil / Tanglish patterns
    tamil_patterns = [
        r"^(.+?)\s+(?:image|padam|படம்)\s+generate\s+(?:pannu|பண்ணு)$",
        r"^(.+?)\s+(?:image|padam|படம்)\s+(?:varai\w*|வரை\w*)$",
    ]

    for pattern in patterns + tamil_patterns:
        match = re.search(pattern, message_lower)
        if match:
            prompt = match.group(1).strip()
            prompt = re.sub(r"\b(image|picture|photo|of)\b", "", prompt, flags=re.IGNORECASE).strip()
            prompt = re.sub(r"\s{2,}", " ", prompt)
            if prompt:
                return True, prompt, {"style": style, "aspect_ratio": aspect_ratio}

    return False, "", {}


def enhance_prompt(prompt: str, style: str = "realistic") -> str:
    """Add style enhancements to the prompt."""
    style_suffix = STYLE_PRESETS.get(style, STYLE_PRESETS["realistic"])
    return f"{prompt}, {style_suffix}"


def _save_image_bytes(content: bytes, prompt: str, ext: str = "jpg") -> dict:
    """Save image bytes into static/generated_images and return metadata."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    prompt_hash = hashlib.md5(prompt.encode("utf-8")).hexdigest()[:8]
    filename = f"img_{timestamp}_{prompt_hash}.{ext}"
    filepath = IMAGE_DIR / filename

    with open(filepath, "wb") as f:
        f.write(content)

    return {
        "image_path": str(filepath),
        "url": f"/static/generated_images/{filename}",
        "filename": filename,
    }


def _generate_pollinations(enhanced_prompt: str, prompt: str, width: int, height: int, timeout: int = 60) -> dict | None:
    """Generate an image via Pollinations AI (100% free, no API key required)."""
    encoded = quote(enhanced_prompt)
    seed = int(time.time()) % 1000000
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width={width}&height={height}&nologo=true&seed={seed}"
    )
    try:
        response = requests.get(url, timeout=timeout)
        content_type = response.headers.get("content-type", "").lower()
        if response.status_code == 200 and content_type.startswith("image/") and len(response.content) > 1000:
            ext = "png" if "png" in content_type else "jpg"
            saved = _save_image_bytes(response.content, prompt, ext=ext)
            return {
                "success": True,
                **saved,
                "model": "pollinations/flux",
                "enhanced_prompt": enhanced_prompt,
            }
        log.warning("Pollinations image returned status=%s content_type=%s", response.status_code, content_type)
    except Exception as exc:
        log.warning("Pollinations image error: %s", exc)
    return None


def _generate_hf_router(enhanced_prompt: str, prompt: str, width: int, height: int, timeout: int = 60) -> dict | None:
    """Generate an image via Hugging Face Router if HF_TOKEN is configured."""
    hf_token = os.getenv("HF_TOKEN", "").strip()
    if not hf_token or hf_token.startswith("your_"):
        return None

    for model_id in HF_ENDPOINTS:
        try:
            api_url = f"https://router.huggingface.co/hf-inference/models/{model_id}"
            response = requests.post(
                api_url,
                headers={
                    "Authorization": f"Bearer {hf_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "inputs": enhanced_prompt,
                    "parameters": {"width": width, "height": height},
                },
                timeout=timeout,
            )
            content_type = response.headers.get("content-type", "").lower()
            if response.status_code == 200 and content_type.startswith("image/") and len(response.content) > 1000:
                ext = "png" if "png" in content_type else "jpg"
                saved = _save_image_bytes(response.content, prompt, ext=ext)
                return {
                    "success": True,
                    **saved,
                    "model": model_id,
                    "enhanced_prompt": enhanced_prompt,
                }
            log.warning("HF router image %s failed: %s", model_id, response.status_code)
        except Exception as exc:
            log.warning("HF router image error on %s: %s", model_id, exc)
    return None


def generate_image(prompt: str, style: str = "realistic",
                   aspect_ratio: str = "1:1") -> dict:
    """
    Main entry point for image generation.

    Returns:
        dict with keys: success, url, image_path, model, enhanced_prompt, error
    """
    if style not in STYLE_PRESETS:
        style = "realistic"
    if aspect_ratio not in ASPECT_RATIOS:
        aspect_ratio = "1:1"

    enhanced_prompt = enhance_prompt(prompt, style)
    width, height = ASPECT_RATIOS[aspect_ratio]

    log.info("Generating image: %s... (%dx%d, style=%s)", enhanced_prompt[:60], width, height, style)

    # 1. Primary: Pollinations AI (FREE, no key needed)
    result = _generate_pollinations(enhanced_prompt, prompt, width, height)
    if result:
        return result

    # 2. Secondary: Hugging Face Router (if HF_TOKEN is set)
    result = _generate_hf_router(enhanced_prompt, prompt, width, height)
    if result:
        return result

    # 3. Optional: OpenAI DALL-E fallback (if OPENAI_API_KEY is set)
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    if openai_key and not openai_key.startswith("your_") and openai_key != "sk-...":
        try:
            import image_service
            dalle_res = image_service.generate_image(enhanced_prompt)
            return {
                "success": True,
                "url": dalle_res["url"],
                "image_path": None,
                "model": "dall-e-3",
                "enhanced_prompt": dalle_res.get("revised_prompt", enhanced_prompt),
            }
        except Exception as exc:
            log.warning("DALL-E fallback failed: %s", exc)

    # 4. Direct browser-side Pollinations URL fallback (useful on cloud IPs like Render)
    encoded = quote(enhanced_prompt)
    seed = int(time.time()) % 1000000
    direct_url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width={width}&height={height}&nologo=true&seed={seed}"
    )
    return {
        "success": True,
        "url": direct_url,
        "image_path": None,
        "model": "pollinations/flux-direct",
        "enhanced_prompt": enhanced_prompt,
    }


def cleanup_old_images(days: int = 7) -> int:
    """
    Clean up generated images older than N days.

    Returns:
        Number of files deleted
    """
    try:
        cutoff_time = time.time() - (days * 24 * 60 * 60)
        deleted = 0

        for pattern in ("img_*.png", "img_*.jpg"):
            for filepath in IMAGE_DIR.glob(pattern):
                if filepath.stat().st_mtime < cutoff_time:
                    filepath.unlink()
                    deleted += 1
                    log.info("Deleted old image: %s", filepath.name)

        return deleted
    except Exception as exc:
        log.error("Error cleaning up images: %s", exc)
        return 0
