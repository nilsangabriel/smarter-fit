const admin = require('firebase-admin');
const db = admin.database();

async function findUser(req, res) {
  const { uid } = req.params;

  if (!uid) {
    return res.status(400).json({
      success: false,
      message: 'User UID is required',
    });
  }

  try {
    // Fetch user data
    const userSnapshot = await db.ref(`users/${uid}`).once('value');
    const userData = userSnapshot.val();

    if (!userData) {
      return res.status(404).json({
        success: false,
        message: 'User not found',
      });
    }

    // Fetch user's predictions
    const predictionsSnapshot = await db.ref(`predictions/${uid}`).once('value');
    const predictions = predictionsSnapshot.val();

    // Convert predictions object to an array
    const predictionsArray = predictions
      ? Object.entries(predictions).map(([key, value]) => ({ id: key, ...value }))
      : [];

    res.status(200).json({
      success: true,
      user: userData,
      predictions: predictionsArray,
    });
  } catch (error) {
    console.error('Error fetching user and predictions:', error);
    res.status(500).json({
      success: false,
      message: 'Internal server error',
      error: error.message,
    });
  }
}

module.exports = findUser;
