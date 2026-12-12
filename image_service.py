"""
image_service.py – DALL-E image generation for NITHU AI.

Integrates OpenAI's DALL-E 3 for generating images from text prompts.
"""

import os
import logging
import re
from openai import OpenAI, OpenAIError

log = logging.getLogger(__name__)


def _make_client() -> OpenAI:
    """Create an OpenAI client, raising ValueError if the key is missing."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key in ("your_api_key_here", "sk-...your-key-here..."):
        raise ValueError(
            "OPENAI_API_KEY is not set. "
            "Open the .env file and add your real OpenAI API key."
        )
    return OpenAI(api_key=api_key)


def detect_image_request(message: str) -> tuple[bool, str]:
    """
    Detect if the user is requesting an image generation.

    Returns:
        (is_image_request, extracted_prompt)

    Patterns detected:
    - "generate image [prompt]"
    - "create image [prompt]"
    - "draw [prompt]"
    - "make image [prompt]"
    - "image [prompt]னு generate பண்ணு"
    """
    message_lower = message.lower().strip()

    # English patterns
    patterns = [
        r'^generate\s+image\s+(.+)$',
        r'^create\s+image\s+(.+)$',
        r'^draw\s+(.+)$',
        r'^make\s+image\s+(.+)$',
        r'^image\s+of\s+(.+)$',
        r'^show\s+me\s+(.+)\s+image$',
        r'^generate\s+(.+)\s+image$',
    ]

    # Tamil/Tanglish patterns
    tamil_patterns = [
        r'(.+)\s+image\s+generate\s+pannu',
        r'(.+)\s+image\s+generate\s+பண்ணு',
        r'(.+)\s+image\s+வரைஞ்சு\s+காட்டு',
        r'(.+)\s+படம்\s+generate\s+பண்ணு',
    ]

    all_patterns = patterns + tamil_patterns

    for pattern in all_patterns:
        match = re.search(pattern, message_lower)
        if match:
            prompt = match.group(1).strip()
            # Clean up common words
            prompt = prompt.replace("image of", "").replace("picture of", "").strip()
            return True, prompt

    return False, ""


def generate_image(prompt: str, size: str = "1024x1024") -> dict:
    """
    Generate an image using DALL-E 3.

    Parameters:
        prompt: Text description of the image to generate
        size: Image size - "1024x1024", "1792x1024", or "1024x1792"

    Returns:
        dict with keys:
        - url: Direct URL to the generated image
        - revised_prompt: The actual prompt DALL-E used (may be enhanced)

    Raises:
        ValueError with user-friendly error message
    """
    try:
        client = _make_client()

        log.info(f"Generating image with DALL-E 3: {prompt[:50]}...")

        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size=size,
            quality="standard",  # "standard" or "hd"
            n=1,  # DALL-E 3 only supports n=1
        )

        image_url = response.data[0].url
        revised_prompt = getattr(response.data[0], 'revised_prompt', prompt)

        return {
            "url": image_url,
            "revised_prompt": revised_prompt,
        }

    except ValueError:
        raise

    except OpenAIError as exc:
        msg = str(exc)
        status = getattr(exc, "status_code", None)

        log.error(f"DALL-E API error (status={status}): {msg}")

        if status == 401:
            raise ValueError(
                "API key is invalid. Check your OPENAI_API_KEY in .env"
            )
        if status == 429:
            raise ValueError(
                "Rate limit exceeded. Please wait a moment and try again."
            )
        if status == 400:
            if "content_policy_violation" in msg.lower():
                raise ValueError(
                    "Image request violates OpenAI's content policy. "
                    "Please try a different prompt."
                )
            raise ValueError(f"Invalid request: {msg}")
        if status == 403:
            raise ValueError(
                "DALL-E access not available on your account. "
                "Check your billing at https://platform.openai.com/settings/billing"
            )

        raise ValueError("Image generation failed. Please try again.")

    except Exception as exc:
        log.exception(f"Unexpected error in image_service: {exc}")
        raise ValueError("An unexpected error occurred during image generation.")
