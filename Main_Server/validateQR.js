//validateQR.js
const admin = require("firebase-admin");
const axios = require('axios');

const db = admin.database();
const SESSION_EXPIRY_TIME = 5 * 60 * 1000; // 5 minutes expiry time

async function getnameFromDB(userUid) {
  try {
    const userRef = db.ref(`users/${userUid}`);
    const snapshot = await userRef.once("value");

    if (snapshot.exists()) {
      return snapshot.val().name; // Assuming 'name' field exists
    } else {
      return null;
    }
  } catch (error) {
    console.error("Error fetching name:", error);
    return null;
  }
}

async function validateQRCode(sessionId, userUid) {
  if (!sessionId || !userUid) {
    return { success: false, message: "Session ID and User UID are required" };
  }

  const sessionRef = db.ref(`sessions/${sessionId}`);
  const snapshot = await sessionRef.once("value");

  if (snapshot.exists()) {
    return { success: false, message: "Session already exists" };
  }

  const name = await getnameFromDB(userUid);

  if (!name) {
    return { success: false, message: "User not found" };
  }

  const sessionData = {
    session_id: sessionId,
    timestamp: Date.now(),
    isAuthenticated: true,
    user: userUid,
  };

  await sessionRef.set(sessionData);

  // Notify Raspberry Pi to start `record.py` using Axios
  try {
    const response = await axios.post('http://localhost:5000/startRecording', { name });
    console.log("✅ Recording started on Raspberry Pi:", response.data);
  } catch (error) {
    console.error("❌ Error notifying Raspberry Pi:", error);
    return { success: false, message: "Failed to notify Raspberry Pi" };
  }

  return { success: true, message: "Session authenticated successfully", userUid };
}

module.exports = validateQRCode;
