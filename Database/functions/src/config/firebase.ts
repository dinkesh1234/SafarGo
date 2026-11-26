import * as admin from "firebase-admin";

if (admin.apps.length === 0) {
  admin.initializeApp();
}

export const db = admin.firestore();
export const auth = admin.auth();

// Set Firestore settings for optimal performance
db.settings({
  ignoreUndefinedProperties: true,
});

export const getEnvironmentConfig = () => {
  return {
    environment: process.env.ENVIRONMENT || "development",
    projectId: process.env.FIREBASE_PROJECT_ID || process.env.GCLOUD_PROJECT || "safargo-dev",
    bootstrapSecret: process.env.ADMIN_BOOTSTRAP_SECRET || "",
  };
};

