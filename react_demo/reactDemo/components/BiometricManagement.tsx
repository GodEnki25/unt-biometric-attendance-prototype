import React, { useEffect, useState } from "react";
import { Platform, Pressable, StyleSheet, Text, TextInput, View } from "react-native";

import { API_BASE } from "../constants/api";
import { Colors } from "../constants/theme";

type Status = {
    count: number;
    deadline: string;
    due: boolean;
    state: "active" | "pending" | "done";
};

const confirmation = "DELETE STUDENT BIOMETRICS";
const endpoint = `${API_BASE}/admin/biometrics`;

function token() {
    return Platform.OS === "web" ? sessionStorage.getItem("access_token") : null;
}

export default function BiometricManagement() {
    const [status, setStatus] = useState<Status | null>(null);
    const [confirming, setConfirming] = useState(false);
    const [code, setCode] = useState("");
    const [busy, setBusy] = useState(false);
    const [message, setMessage] = useState("");

    useEffect(() => {
        const accessToken = token();
        if (!accessToken) return;
        let mounted = true;
        async function refresh() {
            try {
                const response = await fetch(endpoint, {
                    headers: { Authorization: `Bearer ${accessToken}` },
                });
                if (mounted && response.ok) {
                    const next: Status = await response.json();
                    if (mounted) setStatus(next);
                } else if (mounted && (response.status === 401 || response.status === 403)) {
                    setStatus(null);
                }
            } catch {
                // A later refresh can recover from a transient connection error.
            }
        }
        void refresh();
        const interval = setInterval(() => void refresh(), 15000);
        return () => {
            mounted = false;
            clearInterval(interval);
        };
    }, []);

    async function remove() {
        const accessToken = token();
        if (!accessToken || busy || !confirming || !/^\d{6}$/.test(code)) return;
        setBusy(true);
        setMessage("");
        try {
            const response = await fetch(`${endpoint}/delete`, {
                method: "POST",
                headers: {
                    Authorization: `Bearer ${accessToken}`,
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ confirm: confirmation, code }),
            });
            if (response.ok) {
                setStatus(previous => previous && { ...previous, count: 0, state: "done" });
                setConfirming(false);
                setMessage("Student biometrics deleted.");
            } else {
                setMessage(response.status === 429
                    ? "Too many attempts. Wait and try again with a fresh code."
                    : response.status === 403
                        ? "Authorization or authenticator code was rejected."
                        : "Deletion could not be completed. Check the server status before retrying.");
            }
        } catch {
            setMessage("The result could not be confirmed. Check the status before retrying.");
        } finally {
            setBusy(false);
            setCode("");
        }
    }

    if (!status) return null;

    return (
        <View style={styles.card}>
            <Text style={styles.title}>Biometric Data Management</Text>
            <Text style={styles.text}>Student profiles enrolled: {status.count}</Text>
            <Text style={styles.text}>Deletion deadline: {status.deadline}</Text>
            {status.state === "done" ? (
                <Text style={styles.text}>Deletion completed for this period.</Text>
            ) : status.due && (
                <>
                    <Text style={styles.warning} accessibilityLiveRegion="polite">
                        {status.state === "pending"
                            ? "Deletion is pending recovery."
                            : "Student biometric deletion is due."}
                    </Text>
                    {!confirming ? (
                        <Pressable accessibilityRole="button" onPress={() => setConfirming(true)}>
                            <Text style={styles.warning}>Delete Student Biometrics</Text>
                        </Pressable>
                    ) : (
                        <>
                            <Text style={styles.warning}>
                                This permanently deletes enrolled student templates for this period.
                                Students will need to enroll again when the next period opens.
                            </Text>
                            <TextInput
                                accessibilityLabel="Six-digit authenticator code"
                                autoComplete="off"
                                keyboardType="number-pad"
                                maxLength={6}
                                secureTextEntry
                                style={styles.input}
                                value={code}
                                onChangeText={setCode}
                            />
                            <Pressable accessibilityRole="button" disabled={busy || code.length !== 6}
                                onPress={() => void remove()}>
                                <Text style={styles.warning}>Confirm permanent deletion</Text>
                            </Pressable>
                            <Pressable accessibilityRole="button" disabled={busy}
                                onPress={() => { setConfirming(false); setCode(""); }}>
                                <Text style={styles.text}>Cancel</Text>
                            </Pressable>
                        </>
                    )}
                </>
            )}
            {!!message && <Text style={styles.text} accessibilityLiveRegion="polite">{message}</Text>}
        </View>
    );
}

const styles = StyleSheet.create({
    card: {
        backgroundColor: Colors.surface,
        borderColor: Colors.tableBorder,
        borderWidth: 1,
        borderRadius: 12,
        padding: 16,
        gap: 8,
    },
    title: { color: Colors.textPrimary, fontSize: 18, fontWeight: "700" },
    text: { color: Colors.textSecondary },
    warning: { color: Colors.danger, fontWeight: "600" },
    input: { color: Colors.textPrimary, borderColor: Colors.border, borderWidth: 1, padding: 8 },
});