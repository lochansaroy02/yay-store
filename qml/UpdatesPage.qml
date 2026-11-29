// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.ScrollablePage {
    id: page
    title: "Updates"
    background: Rectangle { color: m3.surface }
    property var updates: applicationWindow().updates
    property bool loading: applicationWindow().updatesLoading
    readonly property int aurCount: updates.filter(u => u.fromAur).length

    header: QQC2.Control {
        leftPadding: 16
        rightPadding: 16
        topPadding: 12
        bottomPadding: 12
        background: Rectangle { color: m3.surface }
        contentItem: RowLayout {
            spacing: 16
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                M3Text {
                    Layout.fillWidth: true
                    role: "headlineSmall"
                    text: page.loading ? "Checking for updates…"
                        : page.updates.length > 0
                          ? page.updates.length + (page.updates.length === 1 ? " update available" : " updates available")
                          : "Your system is up to date"
                }
                M3Text {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    color: m3.onSurfaceVariant
                    text: page.loading ? "Looking at the repositories and the AUR."
                        : page.updates.length > 0
                          ? (page.aurCount > 0 ? "Includes " + page.aurCount + " from the AUR. " : "")
                            + "Arch updates everything together to keep your system consistent."
                          : "“Sync and update” also downloads the latest package lists."
                }
            }
            M3Button {
                variant: "text"
                iconName: "view-refresh"
                enabled: !page.loading
                QQC2.ToolTip.text: "Check again"
                onClicked: applicationWindow().refreshUpdates()
            }
            M3Button {
                variant: "filled"
                size: "medium"
                iconName: "download"
                text: page.updates.length > 0 ? "Update all" : "Sync and update"
                enabled: !backend.busy && !page.loading
                onClicked: applicationWindow().requestAction("upgrade", null)
            }
        }
    }

    ListView {
        id: list
        model: page.loading ? [] : page.updates
        reuseItems: true
        currentIndex: -1
        spacing: 2
        delegate: AppDelegate {
            showAction: false
            meta: modelData.old + "  →  " + modelData.new
        }
        Column {
            anchors.centerIn: parent
            visible: page.loading
            spacing: 16
            WavyProgress { width: 240; indeterminate: true; anchors.horizontalCenter: parent.horizontalCenter }
            M3Text { text: "Checking for updates…"; color: m3.onSurfaceVariant; anchors.horizontalCenter: parent.horizontalCenter }
        }
        M3Text {
            anchors.centerIn: parent
            visible: !page.loading && list.count === 0
            text: "Everything is up to date"
            role: "titleLarge"
            color: m3.onSurfaceVariant
        }
    }
}
