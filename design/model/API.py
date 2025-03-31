#API.py
from flask import Flask, request, jsonify
from main import Video_loader
import os

app = Flask(__name__)

@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.get_json()
        video_path = data.get('video_path')

        if not video_path:
            return jsonify({"success": False, "message": "Video path is required"}), 400

        # ✅ Pass video_path when creating the Video_Loader instance
        video_loader = Video_loader(video_path)  
        processed_video = video_loader.process_video()  # ✅ Call the method

        # ✅ Ensure processed video path exists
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
    app.run(host='0.0.0.0', port=5000)
