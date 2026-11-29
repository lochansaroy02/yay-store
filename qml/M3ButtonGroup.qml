// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// M3 Expressive connected button group (single select). Inner corners are
// small; the selected segment springs to a full pill and gets a check mark.
Row {
    id: g
    property var model: []        // [{ key, label }]
    property string current: ""
    signal selected(string key)
    readonly property bool motion: Kirigami.Units.longDuration > 0
    spacing: 2

    Repeater {
        model: g.model
        delegate: QQC2.AbstractButton {
            id: seg
            required property var modelData
            required property int index
            readonly property bool sel: modelData.key === g.current
            readonly property bool first: index === 0
            readonly property bool last: index === g.model.length - 1
            readonly property real full: height / 2
            readonly property real inner: down ? 4 : 8
            readonly property color fg: sel ? m3.onPrimary : m3.onSurfaceVariant

            implicitHeight: 40
            implicitWidth: label.implicitWidth + (sel ? 18 + 8 : 0) + 32
            Behavior on implicitWidth { enabled: g.motion; SpringAnimation { spring: 5; damping: 0.4; epsilon: 0.3 } }
            hoverEnabled: true
            focusPolicy: Qt.StrongFocus
            Accessible.role: Accessible.RadioButton
            Accessible.checked: sel
            Accessible.name: modelData.label
            onClicked: g.selected(modelData.key)

            background: Rectangle {
                topLeftRadius: seg.sel || seg.first ? seg.full : seg.inner
                bottomLeftRadius: seg.sel || seg.first ? seg.full : seg.inner
                topRightRadius: seg.sel || seg.last ? seg.full : seg.inner
                bottomRightRadius: seg.sel || seg.last ? seg.full : seg.inner
                Behavior on topLeftRadius { enabled: g.motion; SpringAnimation { spring: 5; damping: 0.35; epsilon: 0.2 } }
                Behavior on bottomLeftRadius { enabled: g.motion; SpringAnimation { spring: 5; damping: 0.35; epsilon: 0.2 } }
                Behavior on topRightRadius { enabled: g.motion; SpringAnimation { spring: 5; damping: 0.35; epsilon: 0.2 } }
                Behavior on bottomRightRadius { enabled: g.motion; SpringAnimation { spring: 5; damping: 0.35; epsilon: 0.2 } }
                color: seg.sel ? m3.primary : m3.surfaceContainerHigh
                Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
                Rectangle {   // state layer
                    anchors.fill: parent
                    topLeftRadius: parent.topLeftRadius
                    bottomLeftRadius: parent.bottomLeftRadius
                    topRightRadius: parent.topRightRadius
                    bottomRightRadius: parent.bottomRightRadius
                    color: seg.fg
                    opacity: seg.down ? 0.10 : (seg.hovered || seg.visualFocus) ? 0.08 : 0
                }
                Rectangle {
                    visible: seg.visualFocus
                    anchors.fill: parent
                    anchors.margins: -3
                    radius: height / 2
                    color: "transparent"
                    border.width: 2
                    border.color: m3.secondary
                }
            }
            contentItem: Item {
                RowLayout {
                    anchors.centerIn: parent
                    spacing: 8
                    Kirigami.Icon {
                        visible: seg.sel
                        source: "checkmark"
                        isMask: true
                        color: seg.fg
                        implicitWidth: 18
                        implicitHeight: 18
                    }
                    M3Text {
                        id: label
                        text: seg.modelData.label
                        role: "labelLarge"
                        color: seg.fg
                    }
                }
            }
        }
    }
}
