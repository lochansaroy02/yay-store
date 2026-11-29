// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// Material 3 common button: filled / tonal / outlined / text / error.
// `expressive` adds the M3 Expressive press morph (pill -> squarer while
// pressed); keep it for the one primary action of a region.
QQC2.AbstractButton {
    id: b
    property string variant: "filled"
    property string size: "small"          // small 32 · medium 40 · large 56
    property string iconName: ""
    property bool iconMask: true      // false keeps a full-colour app/category icon
    property bool expressive: false
    readonly property bool motion: Kirigami.Units.longDuration > 0
    readonly property int h: size === "large" ? 56 : size === "medium" ? 40 : 32
    readonly property bool hasFill: variant === "filled" || variant === "tonal" || variant === "error"
    readonly property color container: variant === "filled" ? m3.primary
                                     : variant === "tonal" ? m3.secondaryContainer
                                     : variant === "error" ? m3.errorContainer : "transparent"
    readonly property color content: !enabled ? Qt.alpha(m3.onSurface, 0.38)
                                   : variant === "filled" ? m3.onPrimary
                                   : variant === "tonal" ? m3.onSecondaryContainer
                                   : variant === "error" ? m3.onErrorContainer : m3.primary

    implicitHeight: h
    leftPadding: (text === "" ? 0 : size === "large" ? 28 : size === "medium" ? 24 : 16) - (iconName !== "" && text !== "" ? 4 : 0)
    rightPadding: text === "" ? 0 : size === "large" ? 28 : size === "medium" ? 24 : 16
    implicitWidth: Math.max(h, implicitContentWidth + leftPadding + rightPadding)
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text
    QQC2.ToolTip.visible: text === "" && hovered && QQC2.ToolTip.text !== ""
    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay

    contentItem: Item {
        implicitWidth: row.implicitWidth
        implicitHeight: row.implicitHeight
        RowLayout {
            id: row
            anchors.centerIn: parent
            spacing: 8
            Kirigami.Icon {
                visible: b.iconName !== ""
                source: b.iconName
                isMask: b.iconMask
                color: b.iconMask ? b.content : "transparent"
                implicitWidth: b.size === "large" ? 24 : 18
                implicitHeight: implicitWidth
            }
            M3Text {
                visible: b.text !== ""
                text: b.text
                role: b.size === "large" ? "titleMedium" : "labelLarge"
                color: b.content
            }
        }
    }

    background: Rectangle {
        id: bg
        readonly property real full: height / 2
        radius: b.expressive && b.down ? (b.size === "large" ? 16 : 12) : full
        Behavior on radius {
            enabled: b.motion
            SpringAnimation { spring: 6; damping: 0.38; epsilon: 0.2 }
        }
        color: !b.enabled ? (b.hasFill ? Qt.alpha(m3.onSurface, 0.12) : "transparent") : b.container
        border.width: b.variant === "outlined" ? 1 : 0
        border.color: b.enabled ? m3.outline : Qt.alpha(m3.onSurface, 0.12)

        Rectangle {   // state layer
            anchors.fill: parent
            radius: parent.radius
            color: b.content
            opacity: !b.enabled ? 0 : b.down ? 0.10 : (b.hovered || b.visualFocus) ? 0.08 : 0
            Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
        Rectangle {   // focus indicator
            visible: b.visualFocus
            anchors.fill: parent
            anchors.margins: -3
            radius: parent.radius + 3
            color: "transparent"
            border.width: 2
            border.color: m3.secondary
        }
    }
}
