// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// Navigation drawer item: full-pill active indicator in secondaryContainer.
QQC2.AbstractButton {
    id: item
    property string iconName
    property bool selected: false
    property string badge: ""
    property bool iconMask: true   // tint monochrome icons; false keeps full-colour icons
    implicitHeight: 48
    leftPadding: 16
    rightPadding: 24
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text
    Accessible.role: Accessible.PageTab
    Accessible.checked: selected

    background: Rectangle {
        radius: height / 2
        color: item.selected ? m3.secondaryContainer : "transparent"
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: item.selected ? m3.onSecondaryContainer : m3.onSurface
            opacity: item.down ? 0.10 : (item.hovered || item.visualFocus) ? 0.08 : 0
        }
        Rectangle {
            visible: item.visualFocus
            anchors.fill: parent
            radius: parent.radius
            color: "transparent"
            border.width: 2
            border.color: m3.secondary
        }
    }
    contentItem: RowLayout {
        spacing: 12
        Kirigami.Icon {
            source: item.iconName
            isMask: item.iconMask
            color: item.iconMask ? (item.selected ? m3.onSecondaryContainer : m3.onSurfaceVariant) : "transparent"
            implicitWidth: 22
            implicitHeight: 22
        }
        M3Text {
            Layout.fillWidth: true
            text: item.text
            role: "labelLarge"
            color: item.selected ? m3.onSecondaryContainer : m3.onSurfaceVariant
        }
        M3Text {
            visible: item.badge !== ""
            text: item.badge
            role: "labelLarge"
            color: item.selected ? m3.onSecondaryContainer : m3.onSurfaceVariant
        }
    }
}
