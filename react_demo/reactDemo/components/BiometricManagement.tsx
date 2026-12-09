
import React, { useEffect, useState } from "react";
import {
    Modal,
    Platform,
    Pressable,
    ScrollView,
    StyleSheet,
    Text,
    TextInput,
    TouchableOpacity,
    View,
    DimensionValue,
} from "react-native";

import { Ionicons } from "@expo/vector-icons";
import { API_BASE } from "../constants/api";
import { Colors, Spacing, Radius } from "../constants/theme";

type Status = {
    count: number;
    deadline: string;
    due: boolean;
    state: "active" | "pending" | "done";
};

type Props = {
    cardWidth?: DimensionValue;
};

const confirmation = "DELETE STUDENT BIOMETRICS";
const endpoint = `${API_BASE}/admin/biometrics`;

function token() {
    return Platform.OS === "web"
        ? sessionStorage.getItem("access_token")
        : null;
}

export default function BiometricManagement({
    cardWidth = "100%",
}: Props) {
    const [status, setStatus] = useState<Status | null>(null);
    const [visible, setVisible] = useState(false);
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
                    headers: {
                        Authorization: `Bearer ${accessToken}`,
                    },
                });

                if (mounted && response.ok) {
                    const next: Status = await response.json();

                    if (mounted) setStatus(next);
                } else if (
                    mounted &&
                    (response.status === 401 ||
                        response.status === 403)
                ) {
                    setStatus(null);
                    setVisible(false);
                    setConfirming(false);
                    setCode("");
                }
            } catch {
                // A later refresh can recover from a connection error.
            }
        }

        void refresh();

        const interval = setInterval(
            () => void refresh(),
            15000
        );

        return () => {
            mounted = false;
            clearInterval(interval);
        };
    }, []);

    async function remove() {
        const accessToken = token();

        if (
            !accessToken ||
            busy ||
            !confirming ||
            !status ||
            !status.due ||
            status.state === "done" ||
            !/^\d{6}$/.test(code)
        ) {
            return;
        }

        setBusy(true);
        setMessage("");

        try {
            const response = await fetch(`${endpoint}/delete`, {
                method: "POST",
                headers: {
                    Authorization: `Bearer ${accessToken}`,
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    confirm: confirmation,
                    code,
                }),
            });

            if (response.ok) {
                setStatus(
                    previous =>
                        previous && {
                            ...previous,
                            count: 0,
                            state: "done",
                        }
                );

                setConfirming(false);
                setMessage("Student biometrics deleted.");
            } else {
                setMessage(
                    response.status === 429
                        ? "Too many attempts. Wait and try again with a fresh code."
                        : response.status === 403
                        ? "Authorization or authenticator code was rejected."
                        : "Deletion could not be completed. Check the server status before retrying."
                );
            }
        } catch {
            setMessage(
                "The result could not be confirmed. Check the status before retrying."
            );
        } finally {
            setBusy(false);
            setCode("");
        }
    }

    function closeModal() {
        if (busy) return;

        setVisible(false);
        setConfirming(false);
        setCode("");
        setMessage("");
    }

    function formatDeadline(deadline: string) {
        const date = new Date(deadline);

        if (Number.isNaN(date.getTime())) {
            return deadline;
        }

        return date.toLocaleString("en-US", {
            timeZone: "America/Chicago",
            month: "long",
            day: "numeric",
            year: "numeric",
            hour: "numeric",
            minute: "2-digit",
            timeZoneName: "short",
        });
    }

    if (!status) return null;

    const completed = status.state === "done";
    const pending = status.state === "pending";
    const deletionDue = status.due && !completed;

    const statusLabel = completed
        ? "Deletion Completed"
        : pending
        ? "Deletion Pending Recovery"
        : deletionDue
        ? "Deletion Due"
        : "Retention Period Active";

    const statusColor = completed
        ? Colors.success
        : pending || deletionDue
        ? Colors.warning
        : Colors.success;

    const statusBackground = pending || deletionDue
        ? Colors.warningSoft
        : Colors.successSoft;

    return (
        <>
            {/* DASHBOARD CARD */}

            <View style={[styles.toolCard, { width: cardWidth }]}>
                <View style={styles.toolContent}>
                    <View style={styles.toolIcon}>
                        <Ionicons
                            name="finger-print-outline"
                            size={38}
                            color={Colors.primary}
                        />
                    </View>

                    <View style={styles.toolTextArea}>
                        <Text style={styles.toolTitle}>
                            Biometric Data Management
                        </Text>

                        <Text style={styles.toolDescription}>
                            Manage encrypted biometric profiles,
                            retention policies, and secure deletion.
                        </Text>
                    </View>
                </View>

                <TouchableOpacity
                    style={styles.toolButton}
                    accessibilityRole="button"
                    onPress={() => {
                        setMessage("");
                        setVisible(true);
                    }}
                >
                    <Text style={styles.toolButtonText}>
                        Manage Biometrics
                    </Text>

                    <Ionicons
                        name="arrow-forward"
                        size={21}
                        color={Colors.primary}
                    />
                </TouchableOpacity>
            </View>

            {/* BIOMETRIC MANAGEMENT MODAL */}

            <Modal
                visible={visible}
                transparent
                animationType="fade"
                onRequestClose={closeModal}
            >
                <View style={styles.modalOverlay}>
                    <View style={styles.modalCard}>

                        {/* MODAL HEADER */}

                        <View style={styles.modalHeader}>
                            <View style={styles.modalIcon}>
                                <Ionicons
                                    name="shield-checkmark-outline"
                                    size={30}
                                    color={Colors.primary}
                                />
                            </View>

                            <View style={styles.modalHeading}>
                                <Text style={styles.modalTitle}>
                                    Biometric Data Management
                                </Text>

                                <Text style={styles.modalSubtitle}>
                                    Root administrator access
                                </Text>
                            </View>

                            <TouchableOpacity
                                accessibilityRole="button"
                                accessibilityLabel="Close biometric management"
                                disabled={busy}
                                onPress={closeModal}
                                style={styles.closeButton}
                            >
                                <Ionicons
                                    name="close-outline"
                                    size={28}
                                    color={Colors.textSecondary}
                                />
                            </TouchableOpacity>
                        </View>

                        <ScrollView
                            style={styles.modalScroll}
                            contentContainerStyle={styles.modalContent}
                            keyboardShouldPersistTaps="handled"
                        >

                            {/* RETENTION STATUS */}

                            <View
                                style={[
                                    styles.statusBanner,
                                    {
                                        backgroundColor:
                                            statusBackground,
                                    },
                                ]}
                            >
                                <Ionicons
                                    name={
                                        pending || deletionDue
                                            ? "alert-circle-outline"
                                            : "checkmark-circle-outline"
                                    }
                                    size={23}
                                    color={statusColor}
                                />

                                <Text
                                    style={[
                                        styles.statusText,
                                        { color: statusColor },
                                    ]}
                                >
                                    {statusLabel}
                                </Text>
                            </View>

                            {/* BIOMETRIC OVERVIEW */}

                            <Text style={styles.sectionTitle}>
                                Biometric Overview
                            </Text>

                            <View style={styles.infoCard}>
                                <View style={styles.infoRow}>
                                    <View style={styles.infoIcon}>
                                        <Ionicons
                                            name="people-outline"
                                            size={25}
                                            color={Colors.primary}
                                        />
                                    </View>

                                    <View style={styles.infoText}>
                                        <Text style={styles.infoLabel}>
                                            Enrolled Student Profiles
                                        </Text>

                                        <Text style={styles.profileCount}>
                                            {status.count}
                                        </Text>
                                    </View>
                                </View>

                                <View style={styles.divider} />

                                <View style={styles.infoRow}>
                                    <View style={styles.infoIcon}>
                                        <Ionicons
                                            name="calendar-outline"
                                            size={25}
                                            color={Colors.primary}
                                        />
                                    </View>

                                    <View style={styles.infoText}>
                                        <Text style={styles.infoLabel}>
                                            Retention Deadline
                                        </Text>

                                        <Text style={styles.infoValue}>
                                            {formatDeadline(status.deadline)}
                                        </Text>
                                    </View>
                                </View>
                            </View>

                            {/* SECURITY INFORMATION */}

                            <View style={styles.securityCard}>
                                <Ionicons
                                    name="lock-closed-outline"
                                    size={23}
                                    color={Colors.primary}
                                />

                                <View style={styles.infoText}>
                                    <Text style={styles.securityTitle}>
                                        Protected Biometric Data
                                    </Text>

                                    <Text style={styles.bodyText}>
                                        Biometric templates are encrypted.
                                        Permanent deletion requires root
                                        administrator authorization and a
                                        valid authenticator code.
                                    </Text>
                                </View>
                            </View>

                            {/* DELETION CONTROLS */}

                            <Text style={styles.sectionTitle}>
                                Data Retention and Deletion
                            </Text>

                            <View style={styles.deletionCard}>
                                <Text style={styles.deletionTitle}>
                                    Delete Student Biometrics
                                </Text>

                                <Text style={styles.bodyText}>
                                    Permanently remove enrolled student
                                    biometric templates for this retention
                                    period.
                                </Text>

                                {completed ? (
                                    <View style={styles.completedBox}>
                                        <Ionicons
                                            name="checkmark-circle-outline"
                                            size={22}
                                            color={Colors.success}
                                        />

                                        <Text style={styles.completedText}>
                                            Deletion completed for this period.
                                        </Text>
                                    </View>
                                ) : !deletionDue ? (
                                    <>
                                        <Text style={styles.helperText}>
                                            Deletion becomes available when
                                            the retention deadline is reached.
                                        </Text>

                                        <Pressable
                                            disabled
                                            style={[
                                                styles.actionButton,
                                                styles.disabledButton,
                                            ]}
                                        >
                                            <Ionicons
                                                name="lock-closed-outline"
                                                size={19}
                                                color={Colors.disabled}
                                            />

                                            <Text style={styles.disabledText}>
                                                Deletion Not Yet Available
                                            </Text>
                                        </Pressable>
                                    </>
                                ) : !confirming ? (
                                    <>
                                        <Text style={styles.warningText}>
                                            {pending
                                                ? "Deletion is pending recovery."
                                                : "The retention deadline has been reached."}
                                        </Text>

                                        <Pressable
                                            accessibilityRole="button"
                                            style={styles.dangerButton}
                                            onPress={() => {
                                                setMessage("");
                                                setConfirming(true);
                                            }}
                                        >
                                            <Ionicons
                                                name="trash-outline"
                                                size={20}
                                                color={Colors.surface}
                                            />

                                            <Text style={styles.dangerButtonText}>
                                                Delete Student Biometrics
                                            </Text>
                                        </Pressable>
                                    </>
                                ) : (
                                    <>
                                        <View style={styles.warningBox}>
                                            <Ionicons
                                                name="warning-outline"
                                                size={24}
                                                color={Colors.danger}
                                            />

                                            <Text style={styles.warningBoxText}>
                                                This action permanently deletes
                                                enrolled student templates.
                                                Students must enroll again when
                                                the next retention period opens.
                                            </Text>
                                        </View>

                                        <Text style={styles.inputLabel}>
                                            Authenticator Code
                                        </Text>

                                        <Text style={styles.helperText}>
                                            Enter the current six-digit code
                                            from your authenticator app.
                                        </Text>

                                        <TextInput
                                            accessibilityLabel="Six-digit authenticator code"
                                            autoComplete="off"
                                            keyboardType="number-pad"
                                            maxLength={6}
                                            secureTextEntry
                                            editable={!busy}
                                            placeholder="000000"
                                            placeholderTextColor={Colors.disabled}
                                            style={styles.input}
                                            value={code}
                                            onChangeText={value =>
                                                setCode(
                                                    value.replace(/\D/g, "")
                                                )
                                            }
                                        />

                                        <Pressable
                                            accessibilityRole="button"
                                            disabled={
                                                busy ||
                                                !/^\d{6}$/.test(code)
                                            }
                                            style={[
                                                styles.dangerButton,
                                                (busy ||
                                                    !/^\d{6}$/.test(code)) &&
                                                    styles.disabledButton,
                                            ]}
                                            onPress={() => void remove()}
                                        >
                                            <Text
                                                style={
                                                    busy ||
                                                    !/^\d{6}$/.test(code)
                                                        ? styles.disabledText
                                                        : styles.dangerButtonText
                                                }
                                            >
                                                {busy
                                                    ? "Processing..."
                                                    : "Confirm Permanent Deletion"}
                                            </Text>
                                        </Pressable>

                                        <TouchableOpacity
                                            disabled={busy}
                                            style={styles.cancelButton}
                                            onPress={() => {
                                                setConfirming(false);
                                                setCode("");
                                                setMessage("");
                                            }}
                                        >
                                            <Text style={styles.cancelText}>
                                                Cancel
                                            </Text>
                                        </TouchableOpacity>
                                    </>
                                )}

                                {!!message && (
                                    <Text
                                        accessibilityLiveRegion="polite"
                                        style={[
                                            styles.message,
                                            {
                                                color: completed
                                                    ? Colors.success
                                                    : Colors.danger,
                                            },
                                        ]}
                                    >
                                        {message}
                                    </Text>
                                )}
                            </View>
                        </ScrollView>

                        {/* MODAL FOOTER */}

                        <View style={styles.modalFooter}>
                            <TouchableOpacity
                                disabled={busy}
                                style={styles.primaryButton}
                                onPress={closeModal}
                            >
                                <Text style={styles.primaryButtonText}>
                                    Done
                                </Text>
                            </TouchableOpacity>
                        </View>
                    </View>
                </View>
            </Modal>
        </>
    );
}

const styles = StyleSheet.create({

    // DASHBOARD CARD

    toolCard: {
        minHeight: 205,
        backgroundColor: Colors.surface,
        borderWidth: 1,
        borderColor: Colors.tableBorder,
        borderRadius: Radius.md,
        padding: 22,
        justifyContent: "space-between",
    },

    toolContent: {
        flexDirection: "row",
        alignItems: "flex-start",
        gap: 18,
    },

    toolIcon: {
        width: 68,
        height: 68,
        borderRadius: Radius.md,
        backgroundColor: Colors.featureIconBackground,
        alignItems: "center",
        justifyContent: "center",
    },

    toolTextArea: {
        flex: 1,
        minWidth: 0,
    },

    toolTitle: {
        color: Colors.textPrimary,
        fontSize: 18,
        fontWeight: "800",
        marginTop: 4,
    },

    toolDescription: {
        color: Colors.textSecondary,
        fontSize: 15,
        lineHeight: 21,
        marginTop: 5,
    },

    toolButton: {
        minHeight: 46,
        backgroundColor: Colors.surface,
        borderWidth: 1.5,
        borderColor: Colors.primary,
        borderRadius: Radius.sm,
        flexDirection: "row",
        alignItems: "center",
        justifyContent: "space-between",
        paddingHorizontal: 17,
        marginTop: 20,
    },

    toolButtonText: {
        color: Colors.primary,
        fontSize: 14,
        fontWeight: "800",
    },

    // MODAL

    modalOverlay: {
        flex: 1,
        backgroundColor: "rgba(0, 0, 0, 0.45)",
        alignItems: "center",
        justifyContent: "center",
        padding: Spacing.lg,
    },

    modalCard: {
        width: "100%",
        maxWidth: 660,
        maxHeight: "90%",
        backgroundColor: Colors.surface,
        borderRadius: Radius.lg,
        borderWidth: 1,
        borderColor: Colors.tableBorder,
        overflow: "hidden",
    },

    modalHeader: {
        flexDirection: "row",
        alignItems: "center",
        padding: Spacing.lg,
        gap: Spacing.md,
        borderBottomWidth: 1,
        borderBottomColor: Colors.borderLight,
    },

    modalIcon: {
        width: 56,
        height: 56,
        borderRadius: Radius.md,
        backgroundColor: Colors.featureIconBackground,
        alignItems: "center",
        justifyContent: "center",
    },

    modalHeading: {
        flex: 1,
    },

    modalTitle: {
        color: Colors.textPrimary,
        fontSize: 23,
        fontWeight: "800",
    },

    modalSubtitle: {
        color: Colors.textSecondary,
        fontSize: 14,
        marginTop: Spacing.xs,
    },

    closeButton: {
        padding: Spacing.xs,
    },

    modalScroll: {
        flexGrow: 0,
        flexShrink: 1,
    },

    modalContent: {
        padding: Spacing.lg,
        gap: Spacing.md,
    },

    statusBanner: {
        flexDirection: "row",
        alignItems: "center",
        gap: Spacing.sm,
        padding: Spacing.md,
        borderRadius: Radius.md,
    },

    statusText: {
        fontSize: 15,
        fontWeight: "700",
        flex: 1,
    },

    sectionTitle: {
        fontSize: 18,
        fontWeight: "800",
        color: Colors.textPrimary,
        marginTop: Spacing.xs,
    },

    infoCard: {
        borderWidth: 1,
        borderColor: Colors.tableBorder,
        borderRadius: Radius.md,
        padding: Spacing.md,
        gap: Spacing.md,
    },

    infoRow: {
        flexDirection: "row",
        alignItems: "center",
        gap: Spacing.md,
    },

    infoIcon: {
        width: 48,
        height: 48,
        borderRadius: Radius.md,
        backgroundColor: Colors.featureIconBackground,
        alignItems: "center",
        justifyContent: "center",
    },

    infoText: {
        flex: 1,
        minWidth: 0,
    },

    infoLabel: {
        color: Colors.textSecondary,
        fontSize: 14,
        fontWeight: "500",
    },

    profileCount: {
        color: Colors.textPrimary,
        fontSize: 28,
        fontWeight: "800",
        marginTop: Spacing.xs,
    },

    infoValue: {
        color: Colors.textPrimary,
        fontSize: 17,
        fontWeight: "700",
        marginTop: Spacing.xs,
    },

    divider: {
        height: 1,
        backgroundColor: Colors.borderLight,
    },

    securityCard: {
        flexDirection: "row",
        alignItems: "flex-start",
        gap: Spacing.sm,
        backgroundColor: Colors.background,
        borderRadius: Radius.md,
        padding: Spacing.md,
    },

    securityTitle: {
        color: Colors.textPrimary,
        fontSize: 15,
        fontWeight: "700",
        marginBottom: Spacing.xs,
    },

    bodyText: {
        color: Colors.textSecondary,
        fontSize: 14,
        lineHeight: 21,
    },

    // DELETION

    deletionCard: {
        borderWidth: 1,
        borderColor: Colors.tableBorder,
        borderRadius: Radius.md,
        padding: Spacing.md,
        gap: Spacing.sm,
    },

    deletionTitle: {
        color: Colors.danger,
        fontSize: 16,
        fontWeight: "800",
    },

    helperText: {
        color: Colors.textSecondary,
        fontSize: 13,
        lineHeight: 19,
    },

    warningText: {
        color: Colors.warning,
        fontSize: 14,
        fontWeight: "600",
    },

    warningBox: {
        flexDirection: "row",
        alignItems: "flex-start",
        gap: Spacing.sm,
        backgroundColor: Colors.dangerSoft,
        borderRadius: Radius.md,
        padding: Spacing.md,
    },

    warningBoxText: {
        flex: 1,
        color: Colors.danger,
        fontSize: 14,
        lineHeight: 21,
        fontWeight: "500",
    },

    inputLabel: {
        color: Colors.textPrimary,
        fontSize: 14,
        fontWeight: "700",
        marginTop: Spacing.sm,
    },

    input: {
        minHeight: 52,
        borderWidth: 1,
        borderColor: Colors.border,
        borderRadius: Radius.md,
        backgroundColor: Colors.surface,
        color: Colors.textPrimary,
        fontSize: 24,
        fontWeight: "700",
        letterSpacing: 8,
        textAlign: "center",
        padding: Spacing.sm,
    },

    actionButton: {
        minHeight: 46,
        flexDirection: "row",
        alignItems: "center",
        justifyContent: "center",
        borderRadius: Radius.sm,
        gap: Spacing.sm,
        paddingHorizontal: Spacing.md,
    },

    dangerButton: {
        minHeight: 46,
        flexDirection: "row",
        alignItems: "center",
        justifyContent: "center",
        borderRadius: Radius.sm,
        backgroundColor: Colors.danger,
        gap: Spacing.sm,
        paddingHorizontal: Spacing.md,
        marginTop: Spacing.sm,
    },

    dangerButtonText: {
        color: Colors.surface,
        fontSize: 14,
        fontWeight: "800",
        textAlign: "center",
    },

    disabledButton: {
        backgroundColor: Colors.disabledSurface,
    },

    disabledText: {
        color: Colors.disabled,
        fontSize: 14,
        fontWeight: "700",
        textAlign: "center",
    },

    cancelButton: {
        minHeight: 42,
        alignItems: "center",
        justifyContent: "center",
        borderWidth: 1,
        borderColor: Colors.border,
        borderRadius: Radius.sm,
    },

    cancelText: {
        color: Colors.textSecondary,
        fontSize: 14,
        fontWeight: "700",
    },

    completedBox: {
        flexDirection: "row",
        alignItems: "center",
        gap: Spacing.sm,
        padding: Spacing.md,
        backgroundColor: Colors.successSoft,
        borderRadius: Radius.md,
    },

    completedText: {
        flex: 1,
        color: Colors.success,
        fontSize: 14,
        fontWeight: "700",
    },

    message: {
        fontSize: 14,
        lineHeight: 20,
        fontWeight: "600",
        marginTop: Spacing.sm,
    },

    // MODAL FOOTER

    modalFooter: {
        borderTopWidth: 1,
        borderTopColor: Colors.borderLight,
        padding: Spacing.md,
        flexDirection: "row",
        justifyContent: "flex-end",
    },

    primaryButton: {
        minHeight: 44,
        minWidth: 110,
        backgroundColor: Colors.primary,
        borderRadius: Radius.sm,
        alignItems: "center",
        justifyContent: "center",
        paddingHorizontal: Spacing.lg,
    },

    primaryButtonText: {
        color: Colors.surface,
        fontSize: 14,
        fontWeight: "800",
    },
});
