const axios = require("axios");
const cloudinary = require("cloudinary").v2;
const fs = require("fs");
const path = require("path");
const { v4: uuidv4 } = require("uuid"); // Generate unique ID
require("dotenv").config();

cloudinary.config({
  cloud_name: process.env.CLOUDINARY_CLOUD_NAME,
  api_key: process.env.CLOUDINARY_API_KEY,
  api_secret: process.env.CLOUDINARY_API_SECRET,
});

async function handlePrediction(admin, videoPath, uid) {
  const db = admin.database();

  if (!videoPath || !uid) {
    return { success: false, message: "Video path and UID are required" };
  }

  try {
    console.log("🔄 Generating unique filename...");

    // Extract the original exercise name
    const originalFileName = path.basename(videoPath, ".mp4"); // Extracts 'LateralRaises'
    const uniqueId = uuidv4().slice(0, 8); // Generate 8-char unique ID
    const uniqueFileName = `${originalFileName}_${uniqueId}.mp4`; // e.g., LateralRaises_x7y8z9.mp4
    const uniqueFilePath = path.join(path.dirname(videoPath), uniqueFileName);

    console.log("✅ Unique video name:", uniqueFileName);

    console.log("🔄 Sending video to Python API for processing...");

    // Send unique filename to Python API
    const response = await axios.post(
      "http://localhost:5000/predict",
      { video_path: videoPath, output_name: uniqueFilePath }, // Ensure Python uses a unique filename
      { timeout: 60000 }
    );

    if (!response.data.success) {
      return { success: false, message: response.data.message };
    }

    let processedVideoPath = response.data.processed_video_path;
    console.log("✅ Processed video saved at:", processedVideoPath);

    if (!processedVideoPath) {
      console.error("❌ Error: Processed video path is undefined!");
      return { success: false, message: "Processed video path is missing" };
    }

    if (!fs.existsSync(processedVideoPath)) {
      console.error("❌ Error: Processed video file not found:", processedVideoPath);
      return { success: false, message: "Processed video file is missing" };
    }

    // Ensure the processed video filename remains unique
    const processedFileName = path.basename(processedVideoPath, ".mp4"); // e.g., "LateralRaises_x7y8z9"
    const exerciseName = processedFileName.split("_")[0]; // Extracts "LateralRaises"

    console.log("📁 Uploading to Cloudinary:", processedFileName);

    // Upload video to Cloudinary with a unique name
    const uploadResponse = await cloudinary.uploader.upload(processedVideoPath, {
      resource_type: "video",
      folder: `processed_videos/${exerciseName}`, // Store in correct folder
      public_id: processedFileName, // Ensure unique naming
      overwrite: false, // Prevent Cloudinary from replacing existing videos
    });

    console.log("✅ Video uploaded to Cloudinary:", uploadResponse.secure_url);

    // Save prediction result to Firebase
    const newEntryRef = db.ref(`predictions/${uid}`).push();
    await newEntryRef.set({
      processedVideoUrl: uploadResponse.secure_url,
      exercise: exerciseName,
      timestamp: new Date().toISOString(),
    });

    return { success: true, videoUrl: uploadResponse.secure_url, message: "Success!" };
  } catch (error) {
    console.error("❌ Error processing prediction:", error);
    return { success: false, message: "Internal server error" };
  }
}

module.exports = handlePrediction;
