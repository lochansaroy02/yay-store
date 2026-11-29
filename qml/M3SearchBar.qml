// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// M3 search bar: full-pill container, leading search icon, trailing clear.
// Emits search() after a short typing pause or on Enter.
QQC2.TextField {
    id: f
    signal search(string text)
    property int delay: 350
    implicitHeight: 48
    leftPadding: 48
    rightPadding: text !== "" ? 44 : 16
    color: m3.onSurface
    placeholderTextColor: m3.onSurfaceVariant
    selectionColor: m3.primary
    selectedTextColor: m3.onPrimary
    font.pointSize: Qt.application.font.pointSize * 16 / 14
    verticalAlignment: TextInput.AlignVCenter
    Accessible.name: placeholderText

    background: Rectangle {
        radius: height / 2
        color: m3.surfaceContainerHigh
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: m3.onSurface
            opacity: f.hovered && !f.activeFocus ? 0.08 : 0
        }
        border.width: f.activeFocus ? 2 : 0
        border.color: m3.primary
    }
    Kirigami.Icon {
        x: 16
        anchors.verticalCenter: parent.verticalCenter
        source: "search"
        isMask: true
        color: m3.onSurfaceVariant
        implicitWidth: 20
        implicitHeight: 20
    }
    M3Button {
        visible: f.text !== ""
        anchors.right: parent.right
        anchors.rightMargin: 6
        anchors.verticalCenter: parent.verticalCenter
        variant: "text"
        iconName: "edit-clear"
        QQC2.ToolTip.text: "Clear"
        onClicked: { f.clear(); timer.stop(); f.search(""); f.forceActiveFocus() }
    }
    Timer { id: timer; interval: f.delay; onTriggered: f.search(f.text) }
    onTextEdited: timer.restart()
    onAccepted: { timer.stop(); f.search(f.text) }
    Keys.onEscapePressed: { f.clear(); timer.stop(); f.search("") }
}
