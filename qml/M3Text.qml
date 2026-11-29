// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick

// Text in a Material 3 type role. Sizes scale from the user's KDE font
// (body-medium = the system font size), so font scaling keeps working.
Text {
    property string role: "bodyMedium"
    readonly property var spec: ({
        displaySmall: [36, 400], headlineMedium: [28, 400], headlineSmall: [24, 400],
        titleLarge: [22, 400], titleMedium: [16, 500], titleSmall: [14, 500],
        bodyLarge: [16, 400], bodyMedium: [14, 400], bodySmall: [12, 400],
        labelLarge: [14, 500], labelMedium: [12, 500], labelSmall: [11, 500]
    })[role] || [14, 400]
    font.pointSize: Qt.application.font.pointSize * spec[0] / 14
    font.weight: spec[1] >= 500 ? Font.Medium : Font.Normal
    color: m3 ? m3.onSurface : "white"
    elide: Text.ElideRight
}
