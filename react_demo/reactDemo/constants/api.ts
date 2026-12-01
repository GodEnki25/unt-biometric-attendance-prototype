//export const API_BASE = "https://rasey.tail26a817.ts.net";

import { Platform } from "react-native";

export const API_BASE =
  Platform.OS === "web"
    ? "http://127.0.0.1:8000"
    : "http://192.168.68.73:8000";