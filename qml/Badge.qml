// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick

// Small tonal tag for metadata (source repo, installed, out of date).
Rectangle {
    id: root
    property alias text: label.text
    property color container: m3.secondaryContainer
    property color content: m3.onSecondaryContainer
    radius: 6
    color: container
    implicitWidth: label.implicitWidth + 12
    implicitHeight: label.implicitHeight + 4
    M3Text {
        id: label
        anchors.centerIn: parent
        role: "labelSmall"
        color: root.content
    }
}
