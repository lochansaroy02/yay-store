// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import org.kde.kirigami as Kirigami

// M3 Expressive linear wavy progress indicator: wavy active indicator, gap,
// flat track and stop dot. The wave travels while work is happening and
// flattens when complete. Indeterminate mode sweeps a wavy segment.
Item {
    id: p
    property real value: 0
    property bool indeterminate: false
    property bool running: true
    property real phase: 0
    readonly property bool motion: Kirigami.Units.longDuration > 0
    implicitHeight: 14
    implicitWidth: 200
    Accessible.role: Accessible.ProgressBar
    Accessible.name: indeterminate ? "In progress" : Math.round(value * 100) + "%"

    NumberAnimation on phase {
        from: 0; to: 1; duration: 1100
        loops: Animation.Infinite
        running: p.motion && p.visible && p.running
    }
    property real sweep: 0
    NumberAnimation on sweep {
        from: 0; to: 1; duration: 1600
        loops: Animation.Infinite
        easing.type: Easing.InOutCubic
        running: p.visible && p.indeterminate && p.running
    }
    onValueChanged: canvas.requestPaint()
    onPhaseChanged: canvas.requestPaint()
    onSweepChanged: canvas.requestPaint()
    onIndeterminateChanged: canvas.requestPaint()
    onRunningChanged: canvas.requestPaint()
    Connections { target: m3; function onChanged() { canvas.requestPaint() } }

    Canvas {
        id: canvas
        anchors.fill: parent
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            const w = width, mid = height / 2, sw = 4, gap = 4, wl = 24
            const amp = p.running ? 3 : 0
            ctx.lineCap = "round"
            ctx.lineWidth = sw
            function wave(x0, x1, a) {
                if (x1 <= x0) return
                ctx.beginPath()
                for (let x = x0; x <= x1; x += 1) {
                    const y = mid + a * Math.sin((x / wl - p.phase) * 2 * Math.PI)
                    if (x === x0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
                }
                ctx.strokeStyle = m3.primary
                ctx.stroke()
            }
            function track(x0, x1) {
                if (x1 <= x0) return
                ctx.beginPath(); ctx.moveTo(x0, mid); ctx.lineTo(x1, mid)
                ctx.strokeStyle = m3.secondaryContainer
                ctx.stroke()
            }
            const s = sw / 2
            if (p.indeterminate) {
                const seg = w * 0.4
                const start = -seg + p.sweep * (w + seg)
                const a0 = Math.max(s, start), a1 = Math.min(w - s, start + seg)
                track(s, a0 - gap)
                wave(a0, a1, amp)
                track(a1 + gap, w - s)
                return
            }
            const v = Math.max(0, Math.min(1, p.value))
            const end = s + v * (w - 2 * s)
            const a = v >= 1 ? 0 : amp * Math.min(1, (end - s) / wl)   // ramp in, flatten at 100%
            wave(s, end, a)
            track(end + gap + s, w - s)
            if (v < 1) {   // stop indicator
                ctx.beginPath(); ctx.arc(w - s, mid, 2, 0, 2 * Math.PI)
                ctx.fillStyle = m3.primary; ctx.fill()
            }
        }
    }
}
