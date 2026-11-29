// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// Generic app list with a connected Apps / All / AUR button group.
Kirigami.ScrollablePage {
    id: page
    property var items: []
    property bool loading: false
    property string mode: "apps"
    property bool showAur: false
    property bool showModes: true
    property bool showTextFilter: false
    property string emptyText: "Nothing here"
    property string emptyIcon: "edit-find"
    property string subtitle: ""
    property bool showInstalledBadge: true
    property string filterText: ""
    property string filterPlaceholder: "Filter installed apps"
    background: Rectangle { color: m3.surface }

    readonly property int appCount: items.filter(a => a.isApp).length
    readonly property int aurCount: items.filter(a => a.repo === "aur").length
    readonly property var shown: {
        const q = filterText.toLowerCase().trim()
        return items.filter(a =>
            (mode === "all" || (mode === "apps" && a.isApp) || (mode === "aur" && a.repo === "aur")) &&
            (q === "" || a.name.toLowerCase().includes(q) || a.displayName.toLowerCase().includes(q)))
    }

    header: QQC2.Control {
        leftPadding: 16
        rightPadding: 16
        topPadding: 8
        bottomPadding: 8
        background: Rectangle { color: m3.surface }
        contentItem: RowLayout {
            spacing: 12
            M3ButtonGroup {
                visible: page.showModes
                model: {
                    const m = [{ key: "apps", label: "Apps " + page.appCount },
                               { key: "all", label: "All " + page.items.length }]
                    if (page.showAur) m.push({ key: "aur", label: "AUR " + page.aurCount })
                    return m
                }
                current: page.mode
                onSelected: key => page.mode = key
            }
            Item { Layout.fillWidth: true }
            M3SearchBar {
                visible: page.showTextFilter
                Layout.preferredWidth: Math.min(360, page.width * 0.4)
                placeholderText: page.filterPlaceholder
                delay: 120
                onSearch: text => page.filterText = text
            }
        }
    }

    ListView {
        id: list
        model: page.loading ? [] : page.shown
        reuseItems: true
        currentIndex: -1
        spacing: 2
        delegate: AppDelegate { showInstalledBadge: page.showInstalledBadge }

        Column {
            anchors.centerIn: parent
            visible: page.loading
            spacing: 12
            QQC2.BusyIndicator { anchors.horizontalCenter: parent.horizontalCenter; running: page.loading }
            M3Text { text: "Searching…"; color: m3.onSurfaceVariant; anchors.horizontalCenter: parent.horizontalCenter }
        }
        ColumnLayout {
            anchors.centerIn: parent
            width: Math.min(parent.width - 64, 420)
            visible: !page.loading && list.count === 0
            spacing: 12
            readonly property bool appsHidden: page.items.length > 0 && page.mode === "apps"
            Kirigami.Icon {
                Layout.alignment: Qt.AlignHCenter
                source: page.emptyIcon
                isMask: true
                color: m3.onSurfaceVariant
                implicitWidth: 48
                implicitHeight: 48
            }
            M3Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: parent.appsHidden ? "No apps found" : page.emptyText
                role: "titleLarge"
            }
            M3Text {
                Layout.fillWidth: true
                visible: parent.appsHidden
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                text: "Matching libraries and tools are hidden."
                color: m3.onSurfaceVariant
            }
            M3Button {
                visible: parent.appsHidden
                Layout.alignment: Qt.AlignHCenter
                variant: "tonal"
                text: "Show all packages"
                onClicked: page.mode = "all"
            }
        }
    }
}
