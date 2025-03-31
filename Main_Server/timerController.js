const express = require('express');
const axios = require("axios");
const router = express.Router();

const raspberryPiUrl = "http://127.0.0.1:5000"; // Ensure consistency

// Start Timer
router.post("/startTimer", async (req, res) => {
  try {
    const response = await axios.post(`${raspberryPiUrl}/startTimer`);
    return res.status(response.status).json(response.data);
  } catch (error) {
    console.error("Error starting timer:", error);
    return res.status(500).json({ error: error.message });
  }
});

// Stop Timer
router.post("/stopTimer", async (req, res) => {
  try {
    const response = await axios.post(`${raspberryPiUrl}/stopTimer`);
    return res.status(response.status).json(response.data);
  } catch (error) {
    console.error("Error stopping timer:", error);
    return res.status(500).json({ error: error.message });
  }
});

// Sync Timer
router.get("/syncTimer", async (req, res) => {
  try {
    const response = await axios.get(`${raspberryPiUrl}/syncTimer`);
    return res.status(response.status).json(response.data);
  } catch (error) {
    console.error("Error syncing timer:", error);
    return res.status(500).json({ error: error.message });
  }
});

// Logout
router.post("/logout", async (req, res) => {
  try {
    const response = await axios.post(`${raspberryPiUrl}/logout`);
    return res.status(response.status).json(response.data);
  } catch (error) {
    console.error("Error logging out:", error);
    return res.status(500).json({ error: error.message });
  }
});

module.exports = router;
