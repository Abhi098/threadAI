import fal_client
import base64
import requests
import os
from typing import Optional
from PIL import Image


# ===============================
# ENV SETUP
# ===============================
os.environ["FAL_KEY"] = "836aca5a-dfcb-4677-9acb-9165d4a98aec:ce47ba8d41a0d5303a87e8835d2cae32"
fal_client.api_key = os.getenv("FAL_KEY")


class ProductFashionPipeline:
    """
    2-Step Fashion Image Pipeline

    STEP 1: Flux 2 Pro Edit
        - model image
        - garment image
        - background image
        → fully composed, realistic fashion photo

    STEP 2: ESRGAN Upscaler
        → 4x upscale (print ready)
    """

    def __init__(self, api_key: str):
        fal_client.api_key = api_key

    # =====================================================
    # STEP 1: FLUX 2 PRO EDIT (GARMENT + SCENE COMPOSITION)
    # =====================================================
    def step_1_flux_garment_and_scene(
        self,
        model_image_path: str,
        garment_image_path: str,
        background_image_path: str,
        garment_name: str,
        garment_type: str,
        pose: str = "standing",
        mood: str = "professional",
        camera_angle: str = "frontal",
        custom_prompt: Optional[str] = None,
        image_size: str = "portrait_4_3"
    ) -> str:

        print("=" * 90)
        print("🎨 STEP 1: Flux 2 Pro Edit (Garment + Scene Composition)")
        print("=" * 90)

        # Encode images
        def encode_image(path):
            with open(path, "rb") as f:
                return f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode()}"
            
        # Encode both images to base64
        with open(model_image_path, 'rb') as f:
            model_b64 = base64.b64encode(f.read()).decode()
            model_uri = f"data:image/jpeg;base64,{model_b64}"
        
        with open(garment_image_path, 'rb') as f:
            garment_b64 = base64.b64encode(f.read()).decode()
            garment_uri = f"data:image/jpeg;base64,{garment_b64}"

        with open(background_image_path, 'rb') as f:
            bg_b64 = base64.b64encode(f.read()).decode()
            bg_uri = f"data:image/jpeg;base64,{bg_b64}"

        # model_uri = encode_image(model_image_path)
        # garment_uri = encode_image(garment_image_path)
        # bg_uri = encode_image(background_image_path)

        prompt = custom_prompt or self._generate_flux_prompt(
            garment_name, garment_type, pose, mood, camera_angle
        )

        print("📝 Generated Prompt:")
        print(prompt)

        def on_queue_update(update):
            if isinstance(update, fal_client.InProgress):
                for log in update.logs:
                    print(f"   📝 {log['message']}")

        result = fal_client.subscribe(
            "fal-ai/flux-2-pro/edit",
            arguments={
                "image_urls": [model_uri, garment_uri, bg_uri],
                "prompt": prompt,
                "image_size": image_size,
                "output_format": "jpeg",
                "safety_tolerance": 2,
                "enable_safety_checker": True,
                "sync_mode": False
            },
            with_logs=True,
            on_queue_update=on_queue_update,
        )

        image = result["images"][0]
        print("✅ Flux generation complete")
        print(f"📤 Output: {image['url']}")
        print(f"📐 Resolution: {image['width']}×{image['height']}")
        print()

        return image["url"]

    # =====================================================
    # PROMPT GENERATOR (GARMENT + BACKGROUND REALISM)
    # =====================================================

    def _generate_flux_prompt(
    self,
    garment_name: str,
    garment_type: str,
    pose: str,
    mood: str,
    camera_angle: str
    ) -> str:

        # SAFE, FRONT-FACING CATALOG POSES
        pose_text = {
            "catalog": (
                "standing upright, front-facing, with natural weight shift; "
                "one knee slightly relaxed; "
                "arms relaxed naturally with a soft bend at the elbows; "
                "hands open and relaxed, fingers naturally separated"
            ),

            "confident": (
                "standing front-facing with subtle confidence; "
                "weight slightly shifted to one leg; "
                "one arm relaxed at the side, the other softly bent; "
                "hands relaxed with natural finger positioning"
            ),

            "relaxed": (
                "standing front-facing in a calm, relaxed posture; "
                "gentle weight shift; "
                "arms loosely relaxed with soft elbow bend; "
                "hands naturally open without tension"
            ),

            "editorial_still": (
                "standing front-facing with composed editorial posture; "
                "very subtle weight shift; "
                "arms relaxed with refined hand positioning; "
                "hands elegant but natural, not posed or stiff"
            )
        }.get(pose, "standing upright, front-facing in a neutral pose")

        # FRONT-FACING CAMERA ONLY
        camera_text = {
            "frontal": "eye-level frontal camera, straight-on angle",
            "catalog": "eye-level straight-on camera used in fashion catalog photography",
            "studio": "eye-level studio camera, front-facing composition",
            "lifestyle": "eye-level frontal camera with natural framing"
        }.get(camera_angle, "eye-level frontal camera")

        # MOOD — ACTUALLY USED
        mood_text = {
            "professional": "clean, polished, professional fashion aesthetic",
            "editorial": "high-fashion editorial styling with refined elegance",
            "casual": "relaxed, minimal everyday fashion aesthetic",
            "lifestyle": "natural, authentic lifestyle fashion mood"
        }.get(mood, "clean professional fashion aesthetic")

        return f"""
Create a photorealistic full-body fashion photograph.

Overall Aesthetic & Mood:
- {mood_text}
- Mood should be reflected subtly in posture, lighting, and expression
- Do not exaggerate styling or colors

Subject:
- A human model {pose_text}
- The model is facing the camera directly
- Wearing a {garment_type}: {garment_name}
- Garment fits naturally with realistic fabric drape, folds, gravity, and stitching

COLOR FIDELITY (CRITICAL – MUST FOLLOW):
- The garment colors must EXACTLY match the provided garment image
- Preserve the original hue, saturation, brightness, and undertone
- Do NOT recolor, shift hue, increase vibrancy, mute tones, or stylize colors
- The purple/lavender tones must remain identical to the garment reference image
- Patterns, prints, and contrast must remain unchanged
- Color accuracy is more important than lighting dramatization

Camera & Framing:
- {camera_text}
- Full body visible from head to toe, including footwear
- Correct anatomy, natural proportions, straight posture
- No cropping of head, hands, or feet

Scene Integration:
- Model is naturally placed inside the background environment
- Perspective, scale, and horizon line must match the background
- Feet firmly grounded on the floor surface
- Realistic contact shadows directly beneath the feet
- Soft ambient shadows consistent with background lighting
- No floating, no cutout edges, no pasted appearance

Lighting:
- Lighting must preserve garment color accuracy
- Avoid strong color casts from environment or background
- Neutral white-balanced lighting
- Shadows must not alter garment color perception
- Skin tones remain natural and neutral

Styling Rules:
- Appropriate neutral footwear that does not affect garment color perception
- Minimal accessories only if suitable
- No additional garments or design changes

Final Output:
- Looks like a real DSLR catalog photoshoot
- Accurate color reproduction suitable for e-commerce
- Must not look AI-generated, recolored, stylized, or artistically altered

STRICT CONSISTENCY RULES:
- same model identity
- same face
- same body proportions
- same outfit exactly
- same colors and textures
- same background
- no redesign, no variation in garment

        """

#     def _generate_flux_prompt(
#         self,
#         garment_name: str,
#         garment_type: str,
#         pose: str,
#         mood: str,
#         camera_angle: str
#     ) -> str:

#         pose_text = {
#             "standing": "standing naturally with balanced posture",
#             "walking": "mid-step walking pose with natural motion",
#             "sitting": "sitting comfortably with relaxed posture",
#             "dynamic": "dynamic confident fashion pose"
#         }.get(pose, "standing naturally")

#         camera_text = {
#             "frontal": "eye-level frontal camera",
#             "3-4-view": "three-quarter angle camera with depth",
#             "elevated": "slightly elevated camera looking down",
#             "lifestyle": "natural candid lifestyle framing"
#         }.get(camera_angle, "eye-level frontal camera")

#         mood_text = {
#             "professional": "clean professional studio aesthetic",
#             "editorial": "high fashion editorial styling",
#             "casual": "relaxed everyday style",
#             "lifestyle": "authentic lifestyle mood"
#         }.get(mood, "professional aesthetic")

#         return f"""
# Create a photorealistic full-body fashion photograph.

# Subject:
# - A human model {pose_text}
# - Wearing a {garment_type}: {garment_name}
# - Clothing fits perfectly with realistic fabric drape, folds, gravity, and stitching

# Camera & Composition:
# - {camera_text}
# - Full body visible from head to toe
# - Correct anatomy, proportions, and posture
# - Feet firmly grounded on the floor

# Scene Integration:
# - Model is naturally placed inside the background environment
# - Perspective, scale, and horizon match the background image
# - Realistic contact shadows beneath feet
# - Ambient shadows consistent with scene lighting
# - No cutout edges, no pasted or floating appearance

# Lighting:
# - Lighting direction and color temperature match the background
# - Natural shadow falloff on body and clothing
# - Accurate skin tones and true-to-life colors

# Styling Rules:
# - Appropriate footwear visible
# - Minimal accessories only if suitable
# - No extra garments or hallucinated clothing

# Final Output:
# - Looks like a real DSLR fashion shoot
# - Not AI-generated, not composited, not overlaid
# """


    def generate_prompt_only(
        self,
        garment_name: str,
        garment_type: str,
        pose: str,
        mood: str,
        camera_angle: str
    ) -> str:
        """
        Generates ONLY the Flux prompt without calling the API
        """
        return self._generate_flux_prompt(
            garment_name=garment_name,
            garment_type=garment_type,
            pose=pose,
            mood=mood,
            camera_angle=camera_angle
        )




    # =====================================================
    # STEP 2: ESRGAN UPSCALER
    # =====================================================
    def step_2_upscale(
        self,
        image_url: str,
        scale: int = 4,
        model: str = "RealESRGAN_x4plus"
    ) -> str:

        print("=" * 90)
        print("📈 STEP 2: ESRGAN Upscaling")
        print("=" * 90)

        def on_queue_update(update):
            if isinstance(update, fal_client.InProgress):
                for log in update.logs:
                    print(f"   📝 {log['message']}")

        result = fal_client.subscribe(
            "fal-ai/esrgan",
            arguments={
                "image_url": image_url,
                "scale": scale,
                "model": model,
                "output_format": "jpeg",
                "face": False,
                "tile": 0
            },
            with_logs=True,
            on_queue_update=on_queue_update,
        )

        image = result["image"]
        print("✅ Upscaling complete")
        print(f"📤 Output: {image['url']}")
        print(f"📐 Resolution: {image['width']}×{image['height']}")
        print()

        return image["url"]

    # =====================================================
    # COMPLETE PIPELINE
    # =====================================================
    def process_complete(
        self,
        model_image: str,
        garment_image: str,
        background_image: str,
        garment_name: str,
        garment_type: str,
        pose: str = "standing",
        mood: str = "professional",
        camera_angle: str = "frontal",
        custom_prompt: str = None
        
    ) -> str:

        print("\n🚀 STARTING FASHION PIPELINE\n")

        composed_url = self.step_1_flux_garment_and_scene(
            model_image,
            garment_image,
            background_image,
            garment_name,
            garment_type,
            pose,
            mood,
            camera_angle,
            custom_prompt
        )

        final_url = self.step_2_upscale(composed_url)

        print("🎉 PIPELINE COMPLETE")
        print(f"📸 Final Image: {final_url}")
        print("💰 Estimated Cost: ~$0.20")
        print("📐 Output: 4000×6000 px\n")

        return final_url
    

    def _flux_edit_from_image(
        self,
        image_url: str,
        prompt: str
    ) -> str:
        """
        Flux edit using an existing generated image
        """

        def on_queue_update(update):
            if isinstance(update, fal_client.InProgress):
                for log in update.logs:
                    print(log["message"])

        result = fal_client.subscribe(
            "fal-ai/flux-2-pro/edit",
            arguments={
                "image_urls": [image_url],  # 🔑 ONLY generated image
                "prompt": prompt,
                "image_size": "portrait_4_3",
                "output_format": "jpeg",
                "safety_tolerance": 2,
                "enable_safety_checker": True,
                "sync_mode": False
            },
            with_logs=True,
            on_queue_update=on_queue_update
        )

        image = result["images"][0]
        return image["url"]

    
    def regenerate_from_generated_image(
        self,
        generated_image_url: str,
        new_prompt: str
        ) -> str:
        """
        Regenerate by refining an already generated image
        using a new prompt, then upscale.
        """

        # STEP 1: Flux EDIT using generated image
        flux_image_url = self._flux_edit_from_image(
            image_url=generated_image_url,
            prompt=new_prompt
        )

        # STEP 2: Upscale
        final_image_url = self.step_2_upscale(flux_image_url)

        return final_image_url


    # =====================================================
    # SAVE IMAGE
    # =====================================================
    def save_image(self, url: str, output_path: str, show: bool = True):
        r = requests.get(url)
        r.raise_for_status()
        with open(output_path, "wb") as f:
            f.write(r.content)
        if show:
            img = Image.open(output_path)
            img.show()  


# =====================================================
# USAGE EXAMPLE
# =====================================================
if __name__ == "__main__":

    pipeline = ProductFashionPipeline(os.getenv("FAL_KEY"))

    final_image_url = pipeline.process_complete(
        model_image=r"D:\zAIFashion\gpt_model\output_model\974a93c0575e43718b69620b052759a2_fullbody.png",
        garment_image=r"D:\zAIFashion\gpt_model\test_images_removed\Classy Cotton Summer Suit.jpg",
        background_image=r"D:\zAIFashion\gpt_model\final_bg_removed\download (13).jpg",
        garment_name="Classy Cotton Summer Suit",
        garment_type="Cotton Summer Suit",
        pose="catalog",
        mood="professional",
        camera_angle="catalog"
    )

    output_path = r"D:\zAIFashion\gpt_model\final_fashion_image.jpg"
    pipeline.save_image(final_image_url, output_path, show=True)
    print(f"✅ Image saved to {output_path}")
