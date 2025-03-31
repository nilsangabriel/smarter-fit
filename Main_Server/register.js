const admin = require('firebase-admin');
const db = admin.database();

async function registerUser(req, res) {
  const { email, password, name } = req.body;

  try {
    // Create a new user in Firebase Authentication
    const userRecord = await admin.auth().createUser({
      email: email,
      password: password,
      displayName: name,
    });

    // Once the user is created, store user data in Firebase Realtime Database
    await db.ref('users/' + userRecord.uid).set({
      email: userRecord.email,
      name: userRecord.displayName,
      uid: userRecord.uid,
      createdAt: new Date().toISOString(),
    });

    res.status(201).json({
      success: true,
      message: 'User created and data stored in database!',
      user: userRecord
    });
  } catch (error) {
    console.error('Error registering user:', error);
    res.status(500).json({
      success: false,
      message: 'Internal server error',
      error: error.message
    });
  }
}

module.exports = registerUser;
