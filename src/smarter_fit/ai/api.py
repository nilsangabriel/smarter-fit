"""Flask REST API server for SmarterFit AI inference."""

import os
from flask import Flask, jsonify, request

try:
    from smarter_fit.ai.service import Video_loader
except ImportError:
    from service import Video_loader

app = Flask(__name__)


@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "Request body must be JSON"}), 400

        video_path = data.get('video_path')
        if not video_path:
            return jsonify({"success": False, "message": "Video path is required"}), 400

        video_loader = Video_loader(video_path)
        processed_video = video_loader.process_video()

        if not processed_video or not os.path.exists(processed_video):
            return jsonify({"success": False, "message": "Processed video file is missing"}), 500

        return jsonify({
            "success": True,
            "message": "Video processed successfully",
            "processed_video_path": os.path.abspath(processed_video)
        })

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


if __name__ == '__main__':
    host = os.getenv("SMARTERFIT_AI_HOST", "0.0.0.0")
    port = int(os.getenv("SMARTERFIT_AI_PORT", 5000))
    app.run(host=host, port=port)
