// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.components as KAC

// App icon: AppStream image / theme icon, or a coloured initials avatar.
Item {
    id: root
    property string source
    property string name
    property bool isApp: true
    property int size: Kirigami.Units.iconSizes.large
    implicitWidth: size
    implicitHeight: size

    Kirigami.Icon {
        anchors.fill: parent
        visible: root.source !== "" || !root.isApp
        source: root.source !== "" ? root.source : "package-x-generic"
        fallback: "package-x-generic"
    }
    KAC.Avatar {
        anchors.fill: parent
        visible: root.source === "" && root.isApp
        name: root.name
    }
}
