"""
test_free_image.py – Test FREE image generation

Quick test to verify Stable Diffusion integration works.
"""

import free_image_service

def test_detection():
    """Test image request detection."""
    print("Testing image request detection...")

    tests = [
        ("generate image cat", True),
        ("create image sunset", True),
        ("draw landscape", True),
        ("hello world", False),
        ("Generate creative ideas", False),
        ("cat image generate pannu", True),
    ]

    for text, expected in tests:
        is_img, prompt, opts = free_image_service.detect_image_request(text)
        status = "✓" if is_img == expected else "✗"
        print(f"  {status} '{text}' → {is_img} (expected {expected})")
        if is_img and prompt:
            print(f"      Prompt: '{prompt}', Options: {opts}")

    print()


def test_generation():
    """Test actual image generation."""
    print("Testing FREE image generation...")
    print("Note: First generation may take 30-60 seconds (model loading)")
    print()

    prompt = "cute cat"
    print(f"Generating: {prompt}")

    result = free_image_service.generate_image(
        prompt,
        style="realistic",
        aspect_ratio="1:1"
    )

    if result.get("success"):
        print("✓ Image generated successfully!")
        print(f"  URL: {result['url']}")
        print(f"  Path: {result['image_path']}")
        print(f"  Model: {result['model']}")
        print(f"  Enhanced: {result['enhanced_prompt']}")
    else:
        print("✗ Generation failed")
        print(f"  Error: {result.get('error')}")

    print()


def test_styles_and_ratios():
    """Test available options."""
    print("Available styles:")
    for style in free_image_service.STYLE_PRESETS.keys():
        print(f"  - {style}")

    print("\nAvailable aspect ratios:")
    for ratio, size in free_image_service.ASPECT_RATIOS.items():
        print(f"  - {ratio} ({size[0]}x{size[1]})")

    print()


if __name__ == "__main__":
    print("=" * 60)
    print("FREE AI Image Generation Test")
    print("=" * 60)
    print()

    test_detection()
    test_styles_and_ratios()

    # Only test generation if user confirms (takes time)
    response = input("Test actual image generation? (may take 30s) [y/N]: ")
    if response.lower() == 'y':
        test_generation()
        print("Check static/generated_images/ folder for the image!")
    else:
        print("Skipping generation test.")

    print()
    print("=" * 60)
    print("Test complete!")
    print("=" * 60)
