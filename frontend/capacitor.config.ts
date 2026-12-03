import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "com.mealstracker.app",
  appName: "Meals Tracker",
  webDir: "dist",
  ios: {
    contentInset: "automatic",
    preferredContentMode: "mobile",
  },
  server: {
    // For local iOS device testing, set `url` to your HTTPS tunnel or LAN IP,
    // or bundle static assets and point VITE_API_BASE_URL to your backend.
    androidScheme: "https",
  },
};

export default config;
