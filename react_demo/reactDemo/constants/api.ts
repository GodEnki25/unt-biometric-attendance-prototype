
// LOCAL DEVELOPMENT (DEFAULT)
import { Platform } from "react-native";

export const API_BASE =
    Platform.OS === "web"
        ? "http://localhost:8000"
        : "http://192.168.50.206:8000";

// IMPORTANT:
// Replace the mobile IP address above with the LAN IPv4
// address of the computer hosting the FastAPI backend.

// REMOTE SERVER DEPLOYMENT
// To use a remotely hosted backend, replace the local
// configuration above with the hosted API endpoint.
//
// export const API_BASE = "https://your-server.example.com";
