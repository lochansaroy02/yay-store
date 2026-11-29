// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.ScrollablePage {
    id: page
    title: "Explore"
    background: Rectangle { color: m3.surface }
    property var home: ({ popular: [], topRated: [] })

    function refresh() { home = backend.homeData() }
    Component.onCompleted: refresh()
    Connections {
        target: backend
        function onDataChanged() { page.refresh() }
    }

    ColumnLayout {
        spacing: 16

        M3Text { text: "Categories"; role: "titleLarge"; Layout.topMargin: 8 }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: backend.categories()
                delegate: M3Button {
                    required property var modelData
                    variant: "tonal"
                    size: "medium"
                    text: modelData.name
                    iconName: modelData.icon
                    iconMask: false
                    onClicked: applicationWindow().showCategory(modelData.index)
                }
            }
        }

        QQC2.BusyIndicator {
            visible: !backend.ready
            running: visible
            Layout.alignment: Qt.AlignHCenter
        }

        M3Text {
            text: "Popular apps"
            role: "titleLarge"
            visible: page.home.popular.length > 0
            Layout.topMargin: 16
        }
        GridLayout {
            Layout.fillWidth: true
            columns: Math.max(1, Math.min(3, Math.floor(width / 320)))
            columnSpacing: 12
            rowSpacing: 12
            Repeater { model: page.home.popular; delegate: AppCard {} }
        }

        M3Text {
            text: "Top rated"
            role: "titleLarge"
            visible: page.home.topRated.length > 0
            Layout.topMargin: 16
        }
        GridLayout {
            Layout.fillWidth: true
            columns: Math.max(1, Math.min(3, Math.floor(width / 320)))
            columnSpacing: 12
            rowSpacing: 12
            Repeater { model: page.home.topRated; delegate: AppCard {} }
        }
        Item { implicitHeight: 16 }
    }
}
