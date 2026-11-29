// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// App details. One expressive primary action (Install / Open); supporting
// actions step down in emphasis (outlined Remove, text Website).
Kirigami.ScrollablePage {
    id: page
    required property var app
    property bool installed: app.installed
    property string launchable: app.launchable
    property var info: []
    property bool infoLoading: true
    title: app.displayName
    background: Rectangle { color: m3.surface }

    Component.onCompleted: backend.loadInfo(app.name)
    Connections {
        target: backend
        function onInfoLoaded(name, rows) {
            if (name === page.app.name) { page.info = rows; page.infoLoading = false }
        }
        function onDataChanged() {
            page.installed = backend.isInstalled(page.app.name)
            page.launchable = backend.launchableFor(page.app.name)
        }
    }
    function act(kind) {
        applicationWindow().requestAction(kind, Object.assign({}, page.app, { installed: page.installed }))
    }

    ColumnLayout {
        spacing: 24

        // Header
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 8
            spacing: 24
            AppIcon {
                source: page.app.icon
                name: page.app.displayName
                isApp: page.app.isApp
                size: 112
                Layout.alignment: Qt.AlignTop
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                M3Text {
                    Layout.fillWidth: true
                    text: page.app.displayName
                    role: "headlineMedium"
                    wrapMode: Text.Wrap
                }
                M3Text {
                    text: page.app.developer !== "" ? page.app.developer : page.app.name
                    role: "bodyLarge"
                    color: m3.primary
                }
                RatingStars {
                    large: true
                    rating: page.app.rating
                    count: page.app.ratingCount
                    votes: page.app.votes
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    SourceBadge { repo: page.app.repo }
                    Badge { text: page.app.version; visible: text !== "" }
                    Badge {
                        text: "Installed"
                        visible: page.installed
                        container: m3.primaryContainer
                        content: m3.onPrimaryContainer
                    }
                    Badge { text: page.app.license; visible: text !== "" }
                }
                RowLayout {
                    Layout.topMargin: 12
                    spacing: 12
                    M3Button {   // the one expressive primary action
                        visible: !page.installed || page.launchable !== ""
                        expressive: true
                        size: "large"
                        variant: "filled"
                        enabled: page.installed || !backend.busy
                        iconName: page.installed ? "media-playback-start" : "download"
                        text: page.installed ? "Open" : "Install"
                        onClicked: page.installed ? backend.launch(page.launchable) : page.act("install")
                    }
                    M3Button {
                        visible: page.installed
                        size: page.launchable !== "" ? "medium" : "large"
                        variant: "outlined"
                        enabled: !backend.busy
                        iconName: "edit-delete-remove"
                        text: "Remove"
                        onClicked: page.act("remove")
                    }
                    M3Button {
                        visible: page.app.homepage !== ""
                        size: "medium"
                        variant: "text"
                        iconName: "internet-services"
                        text: "Website"
                        onClicked: Qt.openUrlExternally(page.app.homepage)
                    }
                }
            }
        }

        // AUR notice
        Rectangle {
            Layout.fillWidth: true
            visible: page.app.repo === "aur"
            radius: 12
            color: m3.tertiaryContainer
            implicitHeight: noticeRow.implicitHeight + 32
            RowLayout {
                id: noticeRow
                anchors.fill: parent
                anchors.margins: 16
                spacing: 12
                Kirigami.Icon {
                    source: "dialog-warning"
                    isMask: true
                    color: m3.onTertiaryContainer
                    implicitWidth: 24
                    implicitHeight: 24
                }
                M3Text {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    color: m3.onTertiaryContainer
                    text: "Community package from the AUR. It isn't reviewed by Arch and is built from source on your computer — only install AUR packages you trust."
                }
            }
        }

        // Screenshots
        ListView {
            id: shots
            visible: page.app.screenshots.length > 0
            Layout.fillWidth: true
            Layout.preferredHeight: 300
            orientation: ListView.Horizontal
            spacing: 12
            clip: true
            model: page.app.screenshots
            boundsBehavior: Flickable.StopAtBounds
            QQC2.ScrollBar.horizontal: QQC2.ScrollBar {}
            delegate: Item {
                required property string modelData
                height: shots.height - 12
                width: img.status === Image.Ready && img.implicitHeight > 0
                       ? Math.min(shots.width, height * img.implicitWidth / img.implicitHeight)
                       : height * 16 / 10
                Rectangle {
                    anchors.fill: parent
                    radius: 16
                    color: m3.surfaceContainerHigh
                    visible: img.status !== Image.Ready
                    QQC2.BusyIndicator { anchors.centerIn: parent; running: img.status === Image.Loading }
                }
                Image {
                    id: img
                    anchors.fill: parent
                    source: modelData
                    asynchronous: true
                    fillMode: Image.PreserveAspectFit
                    sourceSize.height: 720
                    visible: false
                }
                Rectangle { id: mask; anchors.fill: parent; radius: 16; visible: false; layer.enabled: true }
                MultiEffect {
                    anchors.fill: parent
                    source: img
                    visible: img.status === Image.Ready
                    maskEnabled: true
                    maskSource: mask
                    maskThresholdMin: 0.5
                    maskSpreadAtMin: 1.0
                }
                TapHandler { onTapped: Qt.openUrlExternally(modelData) }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
            }
        }

        // About
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 8
            M3Text { text: "About this app"; role: "titleLarge" }
            M3Text {
                Layout.fillWidth: true
                Layout.maximumWidth: 760
                text: page.app.description !== "" ? page.app.description : "No description available."
                role: "bodyLarge"
                color: m3.onSurfaceVariant
                wrapMode: Text.Wrap
                textFormat: Text.PlainText
                elide: Text.ElideNone
                lineHeight: 1.2
            }
        }

        // Information
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 8
            M3Text { text: "Information"; role: "titleLarge" }
            QQC2.BusyIndicator { visible: page.infoLoading; running: visible }
            GridLayout {
                visible: !page.infoLoading
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 32
                rowSpacing: 10
                Repeater {
                    model: page.info
                    delegate: M3Text {
                        required property var modelData
                        required property int index
                        text: modelData.key
                        role: "labelLarge"
                        color: m3.onSurfaceVariant
                        Layout.row: index
                        Layout.column: 0
                        Layout.alignment: Qt.AlignTop
                    }
                }
                Repeater {
                    model: page.info
                    delegate: M3Text {
                        required property var modelData
                        required property int index
                        text: modelData.value
                        role: "bodyMedium"
                        wrapMode: Text.Wrap
                        elide: Text.ElideNone
                        textFormat: Text.PlainText
                        Layout.fillWidth: true
                        Layout.maximumWidth: 640
                        Layout.row: index
                        Layout.column: 1
                    }
                }
            }
        }
        Item { implicitHeight: 16 }
    }
}
