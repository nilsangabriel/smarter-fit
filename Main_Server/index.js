//index.js
const express = require('express');
const admin = require('firebase-admin');
require("dotenv").config();

// Decode Firebase credentials from an environment variable
const serviceAccount = JSON.parse(
  Buffer.from(process.env.FIREBASE_CONFIG, "base64").toString("utf-8")
);

admin.initializeApp({
  credential: admin.credential.cert(serviceAccount),
  databaseURL: 'https://smartfit-dd9e3-default-rtdb.asia-southeast1.firebasedatabase.app',
});

const registerUser = require('./register');
const findUser = require('./findUser');
const handlePrediction = require('./predict');
const validateQRCode= require("./validateQR");
const timerController = require("./timerController");

const app = express();
const port = 8080;
const db = admin.database();

app.use(express.json());

// Use the timer controller routes
app.use("/timer", timerController);

// Prediction API route
app.post('/predict', async (req, res) => {
  const { videoPath, uid } = req.body;

  if (!videoPath || !uid) {
    return res.status(400).json({
      success: false,
      message: 'Video path and UID are required',
    });
  }

  try {
    console.log("🔍 Received prediction request:", { videoPath, uid });

    const result = await handlePrediction(admin, videoPath, uid);

    if (!result.success || !result.videoUrl) {
      console.error("❌ Error during prediction:", result.message);
      return res.status(500).json({
        success: false,
        message: result.message,
      });
    }

    res.status(200).json({
      success: true,
      videoUrl: result.videoUrl,
      message: 'Video processed and saved!',
    });
  } catch (error) {
    console.error('❌ Error processing prediction:', error);
    res.status(500).json({
      success: false,
      message: 'Internal server error',
      error: error.message,
    });
  }
});

app.post("/validateQR", async (req, res) => {
  console.log("Received request:", req.body);  // Debugging

  const { sessionId, userUid } = req.body;

  if (!sessionId || !userUid) {
    console.log("Missing parameters"); // Debugging
    return res.status(400).json({ success: false, message: "Session ID and User UID are required" });
  }

  const result = await validateQRCode(sessionId, userUid);
  console.log("Validation result:", result); // Debugging

  res.status(result.success ? 200 : 400).json(result);
});

// Routes
app.post('/register', registerUser);
app.get('/user/:uid', findUser);

app.listen(port, "0.0.0.0", () => {
  console.log(`✅ Server is running on http://0.0.0.0:${port}`);
});
