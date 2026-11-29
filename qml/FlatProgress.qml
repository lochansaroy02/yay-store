// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import org.kde.kirigami as Kirigami

// Standard (non-expressive) M3 linear progress: flat active indicator, gap, track.
Item {
    id: p
    property real value: 0
    property bool indeterminate: false
    implicitHeight: 4
    implicitWidth: 120
    Accessible.role: Accessible.ProgressBar
    property real sweep: 0
    NumberAnimation on sweep {
        from: 0; to: 1; duration: 1400; loops: Animation.Infinite
        running: p.visible && p.indeterminate
    }
    readonly property real gap: 4
    readonly property real activeStart: indeterminate ? Math.max(0, (sweep * 1.4 - 0.4) * width) : 0
    readonly property real activeEnd: indeterminate ? Math.min(width, sweep * 1.4 * width)
                                                    : Math.max(0, Math.min(1, value)) * width
    Rectangle {   // track before (indeterminate only)
        visible: p.indeterminate && p.activeStart > p.gap
        x: 0; width: p.activeStart - p.gap; height: parent.height
        radius: height / 2; color: m3.secondaryContainer
    }
    Rectangle {
        x: p.activeStart; width: Math.max(0, p.activeEnd - p.activeStart); height: parent.height
        radius: height / 2; color: m3.primary
    }
    Rectangle {
        x: Math.min(p.width, p.activeEnd + (p.activeEnd > 0 ? p.gap : 0))
        width: Math.max(0, p.width - x); height: parent.height
        radius: height / 2; color: m3.secondaryContainer
    }
}
