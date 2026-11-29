// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// M3 list item: leading app icon, headline, supporting text, metadata line,
// trailing action. Rows are quiet (no card per row); hover/press use a state layer.
QQC2.ItemDelegate {
    id: del
    required property var modelData
    property bool showAction: true
    property bool showInstalledBadge: true
    property string meta: ""
    readonly property var app: modelData

    width: ListView.view ? ListView.view.width : implicitWidth
    topPadding: 12
    bottomPadding: 12
    leftPadding: 16
    rightPadding: 16
    hoverEnabled: true
    Accessible.name: app.displayName
    onClicked: applicationWindow().showDetails(app)

    background: Rectangle {
        radius: 16
        color: m3.onSurface
        opacity: del.down ? 0.10 : (del.hovered || del.visualFocus) ? 0.08 : 0
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }

    contentItem: RowLayout {
        spacing: 16

        AppIcon {
            source: del.app.icon
            name: del.app.displayName
            isApp: del.app.isApp
            size: 48
            Layout.alignment: Qt.AlignVCenter
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            RowLayout {
                spacing: 8
                M3Text {
                    text: del.app.displayName
                    role: "titleMedium"
                    Layout.maximumWidth: del.width * 0.5
                }
                SourceBadge { repo: del.app.repo }
                Badge {
                    visible: del.app.installed && del.showAction && del.showInstalledBadge
                    text: "Installed"
                    container: m3.primaryContainer
                    content: m3.onPrimaryContainer
                }
                Badge {
                    visible: del.app.outOfDate
                    text: "Out of date"
                    container: m3.errorContainer
                    content: m3.onErrorContainer
                }
                Item { Layout.fillWidth: true }
            }
            M3Text {
                Layout.fillWidth: true
                visible: text !== ""
                text: del.app.summary
                role: "bodyMedium"
                color: m3.onSurfaceVariant
                wrapMode: Text.Wrap
                maximumLineCount: 2
            }
            RowLayout {
                spacing: 12
                RatingStars {
                    rating: del.app.rating
                    count: del.app.ratingCount
                    votes: del.app.votes
                }
                M3Text {
                    Layout.fillWidth: true
                    text: del.app.name + " · " + (del.meta !== "" ? del.meta : del.app.version)
                    role: "bodySmall"
                    color: m3.onSurfaceVariant
                }
            }
        }

        M3Button {
            visible: del.showAction && !del.app.installed
            enabled: !backend.busy
            variant: "tonal"
            text: "Install"
            iconName: "download"
            Layout.alignment: Qt.AlignVCenter
            onClicked: applicationWindow().requestAction("install", del.app)
        }
        M3Button {
            visible: del.showAction && del.app.installed
            enabled: !backend.busy
            variant: "outlined"
            text: "Remove"
            iconName: "edit-delete-remove"
            Layout.alignment: Qt.AlignVCenter
            onClicked: applicationWindow().requestAction("remove", del.app)
        }
    }
}
