"""
free_image_service.py – FREE AI Image Generation for NITHU AI

Uses open-source Stable Diffusion models via Hugging Face Inference API.
100% FREE with no API key required (uses public inference endpoints).

Supports:
- Stable Diffusion XL
- Multiple aspect ratios
- Style presets
- Image history
"""

import os
import logging
import re
import requests
import time
from datetime import datetime
from pathlib import Path
import hashlib

log = logging.getLogger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────
# Hugging Face public inference endpoints (FREE, no API key needed)
HF_ENDPOINTS = [
    "stabilityai/stable-diffusion-xl-base-1.0",
    "stabilityai/stable-diffusion-2-1",
    "runwayml/stable-diffusion-v1-5",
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
    "1:1": (512, 512),
    "16:9": (768, 432),
    "9:16": (432, 768),
    "4:3": (640, 480),
    "3:2": (768, 512),
}


def detect_image_request(message: str) -> tuple[bool, str, dict]:
    """
    Detect if the user is requesting an image generation.

    Returns:
        (is_image_request, extracted_prompt, options)

    Options include: style, aspect_ratio
    """
    message_lower = message.lower().strip()

    # Detect style
    style = "realistic"
    for style_name in STYLE_PRESETS.keys():
        if style_name in message_lower:
            style = style_name
            break

    # Detect aspect ratio
    aspect_ratio = "1:1"
    for ratio in ASPECT_RATIOS.keys():
        if ratio.replace(":", " by ") in message_lower or ratio in message_lower:
            aspect_ratio = ratio
            break

    # English patterns
    patterns = [
        r'^generate\s+(?:image\s+)?(.+)$',
        r'^create\s+(?:image\s+)?(.+)$',
        r'^draw\s+(.+)$',
        r'^make\s+(?:image\s+)?(.+)$',
        r'^(?:show\s+me\s+)?(?:an?\s+)?image\s+of\s+(.+)$',
    ]

    # Tamil/Tanglish patterns
    tamil_patterns = [
        r'(.+)\s+image\s+generate\s+(?:pannu|பண்ணு)',
        r'(.+)\s+(?:padm|படம்)\s+generate\s+(?:pannu|பண்ணு)',
        r'(.+)\s+image\s+(?:varaiy|வரை)',
    ]

    all_patterns = patterns + tamil_patterns

    for pattern in all_patterns:
        match = re.search(pattern, message_lower)
        if match:
            prompt = match.group(1).strip()
            # Clean up common words
            prompt = re.sub(r'\b(image|picture|photo|of|a|an)\b', '', prompt, flags=re.IGNORECASE)
            prompt = prompt.strip()

            if prompt:
                return True, prompt, {"style": style, "aspect_ratio": aspect_ratio}

    return False, "", {}


def enhance_prompt(prompt: str, style: str = "realistic") -> str:
    """Add style enhancements to the prompt."""
    style_suffix = STYLE_PRESETS.get(style, STYLE_PRESETS["realistic"])
    return f"{prompt}, {style_suffix}"


def generate_image_hf(prompt: str, style: str = "realistic",
                       aspect_ratio: str = "1:1", timeout: int = 60) -> dict:
    """
    Generate image using Hugging Face Inference API (FREE).

    Returns:
        dict with keys: success, image_path, url, error
    """
    try:
        # Enhance prompt with style
        enhanced_prompt = enhance_prompt(prompt, style)
        width, height = ASPECT_RATIOS.get(aspect_ratio, (512, 512))

        log.info(f"Generating image: {enhanced_prompt[:50]}... ({width}x{height})")

        # Try multiple endpoints for reliability
        for model_id in HF_ENDPOINTS:
            try:
                api_url = f"https://api-inference.huggingface.co/models/{model_id}"

                payload = {
                    "inputs": enhanced_prompt,
                    "parameters": {
                        "width": width,
                        "height": height,
                        "num_inference_steps": 20,
                    }
                }

                # Hugging Face Inference API is FREE and public
                response = requests.post(
                    api_url,
                    json=payload,
                    timeout=timeout,
                    headers={"Content-Type": "application/json"}
                )

                # Check if model is loading (503)
                if response.status_code == 503:
                    # Model is loading, try next one
                    log.warning(f"Model {model_id} is loading, trying next...")
                    continue

                if response.status_code == 200:
                    # Save image
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()[:8]
                    filename = f"img_{timestamp}_{prompt_hash}.png"
                    filepath = IMAGE_DIR / filename

                    with open(filepath, "wb") as f:
                        f.write(response.content)

                    # Generate URL path
                    url = f"/static/generated_images/{filename}"

                    log.info(f"Image generated successfully: {filename}")

                    return {
                        "success": True,
                        "image_path": str(filepath),
                        "url": url,
                        "filename": filename,
                        "model": model_id,
                        "enhanced_prompt": enhanced_prompt,
                    }

                # Other errors
                error_msg = f"API error {response.status_code}"
                try:
                    error_data = response.json()
                    error_msg = error_data.get("error", error_msg)
                except:
                    pass

                log.warning(f"Failed with {model_id}: {error_msg}")

            except requests.exceptions.Timeout:
                log.warning(f"Timeout with {model_id}, trying next...")
                continue
            except Exception as e:
                log.warning(f"Error with {model_id}: {e}")
                continue

        # All endpoints failed
        return {
            "success": False,
            "error": "All image generation models are currently busy. Please try again in a moment.",
        }

    except Exception as e:
        log.exception(f"Unexpected error in generate_image_hf: {e}")
        return {
            "success": False,
            "error": "Image generation failed. Please try again.",
        }


def generate_image(prompt: str, style: str = "realistic",
                   aspect_ratio: str = "1:1") -> dict:
    """
    Main entry point for image generation.

    Returns:
        dict with keys:
        - success (bool)
        - url (str) - web-accessible URL
        - image_path (str) - local file path
        - error (str) - error message if failed
    """
    return generate_image_hf(prompt, style, aspect_ratio)


def cleanup_old_images(days: int = 7) -> int:
    """
    Clean up generated images older than N days.

    Returns:
        Number of files deleted
    """
    try:
        cutoff_time = time.time() - (days * 24 * 60 * 60)
        deleted = 0

        for filepath in IMAGE_DIR.glob("img_*.png"):
            if filepath.stat().st_mtime < cutoff_time:
                filepath.unlink()
                deleted += 1
                log.info(f"Deleted old image: {filepath.name}")

        return deleted
    except Exception as e:
        log.error(f"Error cleaning up images: {e}")
        return 0


# Optional: Local Stable Diffusion support
def generate_image_local(prompt: str, style: str = "realistic",
                         aspect_ratio: str = "1:1") -> dict:
    """
    Generate image using local Stable Diffusion model.

    Requires:
    - pip install diffusers transformers accelerate torch
    - CUDA-compatible GPU recommended

    This is a fallback for when you want to run completely locally.
    """
    try:
        # Check if dependencies are available
        try:
            from diffusers import StableDiffusionPipeline
            import torch
        except ImportError:
            return {
                "success": False,
                "error": "Local model dependencies not installed. Using cloud API.",
            }

        # Initialize pipeline (cached after first load)
        if not hasattr(generate_image_local, 'pipe'):
            log.info("Loading local Stable Diffusion model...")
            generate_image_local.pipe = StableDiffusionPipeline.from_pretrained(
                "runwayml/stable-diffusion-v1-5",
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            )
            if torch.cuda.is_available():
                generate_image_local.pipe = generate_image_local.pipe.to("cuda")

        pipe = generate_image_local.pipe

        # Generate
        enhanced_prompt = enhance_prompt(prompt, style)
        width, height = ASPECT_RATIOS.get(aspect_ratio, (512, 512))

        image = pipe(
            enhanced_prompt,
            width=width,
            height=height,
            num_inference_steps=25,
        ).images[0]

        # Save
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        prompt_hash = hashlib.md5(prompt.encode()).hexdigest()[:8]
        filename = f"img_{timestamp}_{prompt_hash}.png"
        filepath = IMAGE_DIR / filename

        image.save(filepath)
        url = f"/static/generated_images/{filename}"

        return {
            "success": True,
            "image_path": str(filepath),
            "url": url,
            "filename": filename,
            "model": "local-sd-1.5",
            "enhanced_prompt": enhanced_prompt,
        }

    except Exception as e:
        log.exception(f"Local generation failed: {e}")
        return {
            "success": False,
            "error": f"Local generation failed: {str(e)}",
        }
