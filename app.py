from flask import Flask, render_template, request, jsonify
import os
from dotenv import load_dotenv
from pipeline.fashion_pipeline import ProductFashionPipeline

# ===============================
# SETUP
# ===============================
load_dotenv()

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads", "garments")
MODEL_DIR = os.path.join(BASE_DIR, "static", "models")
BG_DIR = os.path.join(BASE_DIR, "static", "backgrounds")

os.makedirs(UPLOAD_DIR, exist_ok=True)

pipeline = ProductFashionPipeline(os.getenv("FAL_KEY"))

# ===============================
# ROUTES
# ===============================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/assets")
def assets():
    models = [f for f in os.listdir(MODEL_DIR) if f.lower().endswith(("jpg", "png"))]
    backgrounds = [f for f in os.listdir(BG_DIR) if f.lower().endswith(("jpg", "png"))]

    return jsonify({
        "models": models,
        "backgrounds": backgrounds
    })


@app.route("/api/generate-prompt", methods=["POST"])
def generate_prompt():
    data = request.json

    prompt = pipeline.generate_prompt_only(
        garment_name=data["garment_name"],
        garment_type=data["garment_type"],
        pose=data["pose"],
        mood=data["mood"],
        camera_angle=data["camera_angle"]
    )

    return jsonify({
        "prompt": prompt
    })


@app.route("/api/generate", methods=["POST"])
def generate():
    # ---------- Save garment ----------
    garment_file = request.files["garment"]
    garment_path = os.path.join(UPLOAD_DIR, garment_file.filename)
    garment_file.save(garment_path)

    # ---------- Inputs ----------
    model_path = os.path.join(MODEL_DIR, request.form["model_image"])
    bg_path = os.path.join(BG_DIR, request.form["bg_image"])

    final_url = pipeline.process_complete(
        model_image=model_path,
        garment_image=garment_path,
        background_image=bg_path,
        garment_name=request.form["garment_name"],
        garment_type=request.form["garment_type"],
        pose=request.form["pose"],
        mood=request.form["mood"],
        camera_angle=request.form["camera_angle"],
        custom_prompt=request.form.get("prompt")
    )

    return jsonify({"image_url": final_url})


@app.route("/api/regenerate", methods=["POST"])
def regenerate():
    data = request.json

    final_image_url = pipeline.regenerate_from_generated_image(
        generated_image_url=data["generated_image_url"],
        new_prompt=data["prompt"]
    )

    return jsonify({
        "image_url": final_image_url
    })

@app.route("/api/generate-catalog", methods=["POST"])
def generate_catalog():
    data = request.json

    base_image = data["base_image_url"]

    shots = {
        "side": "same model, same outfit, slight side pose, looking away, editorial fashion photography",
        "walking": "same model walking naturally, dynamic pose, flowing dress, fashion campaign style",
        "closeup": "upper body close-up, focus on garment texture, soft depth of field",
        "back": "full body back view, model facing away, hair moved aside to reveal outfit back design"
    }

    results = {}

    for key, prompt in shots.items():
        image_url = pipeline.regenerate_from_generated_image(
            generated_image_url=base_image,
            new_prompt=prompt + ", same identity, same lighting, same background"
        )
        results[key] = image_url

    return jsonify(results)

# ===============================
# RUN
# ===============================
if __name__ == "__main__":
    app.run(debug=True)
