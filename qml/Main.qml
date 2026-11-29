// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import QtQuick.Controls.Material
import org.kde.kirigami as Kirigami

Kirigami.ApplicationWindow {
    id: root
    // Qt's Material 3 controls + Kirigami, driven by the scheme generated
    // from the KDE accent colour (m3.*). Updates live with the accent.
    Material.theme: m3.dark ? Material.Dark : Material.Light
    Material.accent: m3.primary
    Material.primary: m3.primary
    Material.background: m3.surface
    Material.foreground: m3.onSurface
    color: m3.surface
    title: "Yay Store"
    width: Kirigami.Units.gridUnit * 64
    height: Kirigami.Units.gridUnit * 44
    minimumWidth: Kirigami.Units.gridUnit * 30
    minimumHeight: Kirigami.Units.gridUnit * 25

    property string view: "home"
    property var updates: []
    property bool updatesLoading: true
    property string lastSearch: ""
    property int currentCategory: -1
    property var currentListPage: null

    pageStack.initialPage: Qt.resolvedUrl("HomePage.qml")
    pageStack.globalToolBar.style: Kirigami.ApplicationHeaderStyle.ToolBar
    pageStack.globalToolBar.showNavigationButtons: Kirigami.ApplicationHeaderStyle.ShowBackButton

    // ------------------------------------------------------------ navigation
    function navigate(name, url, props) {
        view = name
        pageStack.layers.clear()
        pageStack.clear()
        const p = pageStack.push(Qt.resolvedUrl(url), props || {})
        currentListPage = (name === "home" || name === "updates") ? null : p
        return p
    }
    function showHome() { searchField.text = ""; navigate("home", "HomePage.qml") }
    function showInstalled() {
        navigate("installed", "ListPage.qml", {
            title: "Installed", items: backend.installedApps(), showAur: true, showTextFilter: true, showInstalledBadge: false,
            emptyText: "No installed apps", emptyIcon: "drive-harddisk" })
    }
    function showUpdates() { navigate("updates", "UpdatesPage.qml") }
    function showTui() {
        navigate("tui", "ListPage.qml", {
            title: "TUI", items: backend.tuiApps(), showModes: false, showTextFilter: true, filterPlaceholder: "Filter terminal apps",
            emptyText: "No terminal apps found", emptyIcon: "utilities-terminal" })
    }
    function showCategory(i) {
        const cat = backend.categories()[i]
        currentCategory = i
        navigate("category", "ListPage.qml", { title: cat.name, items: backend.categoryApps(i) })
    }
    function doSearch(text) {
        const t = text.trim()
        if (t.length < 2) {
            if (view === "search") showHome()
            return
        }
        lastSearch = t
        if (view !== "search")
            navigate("search", "ListPage.qml", { emptyText: "No results", emptyIcon: "edit-find" })
        pageStack.layers.clear()
        currentListPage.title = "Results for “" + t + "”"
        currentListPage.loading = true
        backend.search(t)
    }
    function showDetails(app) {
        pageStack.layers.push(Qt.resolvedUrl("AppPage.qml"), { app: app })
    }
    function refreshUpdates() { updatesLoading = true; backend.loadUpdates() }

    // ------------------------------------------------------------ actions
    function requestAction(kind, app) {
        if (backend.busy) {
            showPassiveNotification("Please wait for the current task to finish")
            return
        }
        opDialog.start(kind, app)
        backend.runOperation(kind, app ? app.name : "", app ? app.repo : "")
    }

    Connections {
        target: backend
        function onSearchFinished(term, list) {
            if (root.view === "search" && term === root.lastSearch && root.currentListPage) {
                root.currentListPage.items = list
                root.currentListPage.loading = false
            }
        }
        function onUpdatesLoaded(list) {
            root.updates = list
            root.updatesLoading = false
        }
        function onDataChanged() {
            if (!root.currentListPage) return
            if (root.view === "installed") root.currentListPage.items = backend.installedApps()
            else if (root.view === "category") root.currentListPage.items = backend.categoryApps(root.currentCategory)
            else if (root.view === "tui") root.currentListPage.items = backend.tuiApps()
            else if (root.view === "search") backend.search(root.lastSearch)
        }
        function onOpOutput(text) { opDialog.append(text) }
        function onOpState(state) { opDialog.update(state) }
        function onOpPrompt(prompt) { opDialog.prompt = prompt }
        function onOpFinished(code, declined) {
            opDialog.finish(code, declined)
            root.updatesLoading = true
            showPassiveNotification(opDialog.title + (code === 0 ? ": done" : declined ? ": cancelled" : ": failed"))
        }
    }

    // ------------------------------------------------------------ navigation drawer
    globalDrawer: Kirigami.GlobalDrawer {
        id: drawer
        modal: !root.wideScreen
        handleVisible: modal
        width: 18 * Kirigami.Units.gridUnit
        actions: []
        background: Rectangle { color: m3.surfaceContainerLow }

        header: QQC2.Control {
            leftPadding: 12
            rightPadding: 12
            topPadding: 12
            bottomPadding: 8
            background: Item {}
            contentItem: M3SearchBar {
                id: searchField
                placeholderText: "Search apps"
                onSearch: text => root.doSearch(text)
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 12
            Layout.rightMargin: 12
            spacing: 0
            M3NavItem {
                Layout.fillWidth: true
                text: "Explore"
                iconName: "go-home"
                selected: root.view === "home"
                onClicked: root.showHome()
            }
            M3NavItem {
                Layout.fillWidth: true
                text: "Installed"
                iconName: "view-list-details"
                selected: root.view === "installed"
                onClicked: root.showInstalled()
            }
            M3NavItem {
                Layout.fillWidth: true
                text: "Updates"
                iconName: root.updates.length > 0 ? "update-high" : "update-none"
                badge: root.updatesLoading ? "" : String(root.updates.length)
                selected: root.view === "updates"
                onClicked: root.showUpdates()
            }
            M3NavItem {
                Layout.fillWidth: true
                text: "TUI"
                iconName: "utilities-terminal-symbolic"
                selected: root.view === "tui"
                onClicked: root.showTui()
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.topMargin: 8
                Layout.bottomMargin: 8
                Layout.leftMargin: 16
                Layout.rightMargin: 16
                implicitHeight: 1
                color: m3.outlineVariant
            }
            M3Text {
                text: "Categories"
                role: "titleSmall"
                color: m3.onSurfaceVariant
                Layout.leftMargin: 16
                Layout.topMargin: 4
                Layout.bottomMargin: 8
            }
            Repeater {
                model: backend.categories()
                delegate: M3NavItem {
                    required property var modelData
                    Layout.fillWidth: true
                    text: modelData.name
                    iconName: modelData.icon
                    iconMask: false
                    selected: root.view === "category" && root.currentCategory === modelData.index
                    onClicked: root.showCategory(modelData.index)
                }
            }
        }
    }

    // ------------------------------------------------------------ dialogs
    OperationDialog { id: opDialog }
}
