// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// M3 filled card for the home grids.
QQC2.AbstractButton {
    id: card
    required property var modelData
    readonly property var app: modelData
    Layout.fillWidth: true
    implicitHeight: 112   // uniform cards keep grid rows aligned
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: app.displayName
    onClicked: applicationWindow().showDetails(app)

    background: Rectangle {
        radius: 12
        color: m3.surfaceContainerHighest
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: m3.onSurface
            opacity: card.down ? 0.10 : (card.hovered || card.visualFocus) ? 0.08 : 0
            Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
        Rectangle {
            visible: card.visualFocus
            anchors.fill: parent
            anchors.margins: -3
            radius: 15
            color: "transparent"
            border.width: 2
            border.color: m3.secondary
        }
    }

    contentItem: Item {
        RowLayout {
            id: row
            anchors.fill: parent
            anchors.margins: 16
            spacing: 16
            AppIcon {
                source: card.app.icon
                name: card.app.displayName
                isApp: card.app.isApp
                size: 56
                Layout.alignment: Qt.AlignVCenter
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignVCenter
                spacing: 2
                RowLayout {
                    Layout.fillWidth: true
                    M3Text {
                        Layout.fillWidth: true
                        text: card.app.displayName
                        role: "titleMedium"
                    }
                    Kirigami.Icon {
                        visible: card.app.installed
                        source: "checkmark"
                        isMask: true
                        color: m3.primary
                        implicitWidth: 16
                        implicitHeight: 16
                        Accessible.name: "Installed"
                    }
                }
                M3Text {
                    Layout.fillWidth: true
                    text: card.app.summary
                    role: "bodyMedium"
                    color: m3.onSurfaceVariant
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                }
                RatingStars {
                    compact: true
                    rating: card.app.rating
                    count: card.app.ratingCount
                    votes: card.app.votes
                }
            }
        }
    }
}
