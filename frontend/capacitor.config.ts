import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "com.relationalintelligence.app",
  appName: "Relational Intelligence",
  webDir: "dist",
  server: {
    androidScheme: "http",
  },
  android: {
    // Local Android testing may point to an HTTP backend on the developer machine.
    // Use HTTPS in shared/production environments.
    allowMixedContent: true,
  },
};

export default config;
