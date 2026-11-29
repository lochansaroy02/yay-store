// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts

Row {
    id: root
    property real rating: 0
    property int count: 0
    property int votes: -1
    property bool large: false
    property bool compact: false
    spacing: 6
    visible: count > 0 || votes >= 0
    Accessible.name: count > 0 ? rating.toFixed(1) + " stars from " + count + " ratings" : votes + " AUR votes"

    Item {
        visible: root.count > 0
        width: empty.implicitWidth
        height: empty.implicitHeight
        anchors.verticalCenter: parent.verticalCenter
        M3Text { id: empty; text: "★★★★★"; role: root.large ? "titleMedium" : "bodySmall"; color: m3.outlineVariant }
        Item {
            width: parent.width * Math.max(0, Math.min(1, root.rating / 5))
            height: parent.height
            clip: true
            M3Text { text: "★★★★★"; role: root.large ? "titleMedium" : "bodySmall"; color: m3.primary }
        }
    }
    M3Text {
        anchors.verticalCenter: parent.verticalCenter
        role: root.large ? "bodyLarge" : "bodySmall"
        color: m3.onSurfaceVariant
        text: root.count > 0
              ? (root.compact ? root.rating.toFixed(1) + " (" + backend.humanCount(root.count) + ")"
                 : root.rating.toFixed(1) + " · " + backend.humanCount(root.count) + (root.count === 1 ? " rating" : " ratings"))
              : "▲ " + backend.humanCount(Math.max(root.votes, 0)) + (root.compact ? " votes" : " AUR votes")
    }
}
