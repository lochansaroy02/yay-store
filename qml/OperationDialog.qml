// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 lochansaroy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// Material 3 progress dialog for install / remove / upgrade. The wavy
// expressive indicator is reserved for this one important progress state;
// per-package progress uses the calm flat indicator.
Kirigami.Dialog {
    id: dlg

    property var app: null
    property string kind: ""
    property var st: ({})
    property var prompt: ({})
    readonly property bool hasPrompt: prompt !== null && prompt.kind !== undefined
    property bool running: false
    property int exitCode: 0
    property bool declined: false
    property real startedAt: 0
    property real finishedAt: 0
    property real now: 0
    property bool showLog: false

    readonly property real overall: st.overall !== undefined ? st.overall : 0
    readonly property bool busyIndeterminate: running && !hasPrompt
                                              && (st.indeterminate === undefined || st.indeterminate)
    readonly property string phase: st.phase || "preparing"

    title: kind === "install" ? "Installing " + (app ? app.displayName : "")
         : kind === "remove" ? "Removing " + (app ? app.displayName : "")
         : "Updating system"
    preferredWidth: 44 * Kirigami.Units.gridUnit
    padding: 24
    topPadding: 16
    bottomPadding: 8
    standardButtons: Kirigami.Dialog.NoButton
    closePolicy: running ? QQC2.Popup.NoAutoClose : QQC2.Popup.CloseOnEscape

    background: Rectangle {
        radius: 28
        color: m3.surfaceContainerHigh
    }

    function start(k, a) {
        kind = k; app = a; st = ({}); prompt = ({})
        pkgModel.clear(); log.text = ""
        running = true; exitCode = 0; declined = false
        startedAt = Date.now(); now = startedAt; finishedAt = 0; showLog = false
        open()
    }
    function update(s) {
        st = s
        syncPackages(s.packages || [])
    }
    function syncPackages(list) {
        for (let i = 0; i < list.length; i++) {
            if (i < pkgModel.count) pkgModel.set(i, list[i])
            else pkgModel.append(list[i])
        }
        while (pkgModel.count > list.length)
            pkgModel.remove(pkgModel.count - 1)
        for (let i = 0; i < list.length; i++) {
            if (isActive(list[i].status)) {
                pkgList.positionViewAtIndex(i, ListView.Contain)
                break
            }
        }
    }
    function append(t) {
        log.insert(log.length, t)
        if (log.length > 400000) log.remove(0, 100000)
    }
    function finish(code, wasDeclined) {
        running = false; exitCode = code; declined = wasDeclined
        prompt = ({}); finishedAt = Date.now()
    }
    function fmtTime(ms) {
        const s = Math.max(0, Math.floor(ms / 1000))
        const m = Math.floor(s / 60), h = Math.floor(m / 60)
        const pad = n => (n < 10 ? "0" : "") + n
        return h > 0 ? h + ":" + pad(m % 60) + ":" + pad(s % 60) : m + ":" + pad(s % 60)
    }
    function statusText(s) {
        return ({ pending: "Waiting", downloading: "Downloading", downloaded: "Downloaded",
                  installing: "Installing", installed: "Installed", removing: "Removing",
                  removed: "Removed", building: "Building", built: "Built" })[s] || s
    }
    function isActive(s) { return ["downloading", "installing", "removing", "building"].indexOf(s) >= 0 }
    function isDone(s) { return ["downloaded", "installed", "removed", "built"].indexOf(s) >= 0 }

    Timer {
        interval: 1000
        repeat: true
        running: dlg.running
        onTriggered: dlg.now = Date.now()
    }

    header: QQC2.Control {
        leftPadding: 24
        rightPadding: 24
        topPadding: 24
        bottomPadding: 0
        background: Item {}
        contentItem: RowLayout {
            spacing: 16
            AppIcon {
                source: dlg.app ? dlg.app.icon : "system-software-update"
                name: dlg.app ? dlg.app.displayName : "System"
                isApp: dlg.app ? dlg.app.isApp : true
                size: 40
            }
            M3Text {
                Layout.fillWidth: true
                role: "headlineSmall"
                text: dlg.title
            }
        }
    }

    footer: QQC2.Control {
        leftPadding: 24
        rightPadding: 24
        topPadding: 8
        bottomPadding: 24
        background: Item {}
        contentItem: RowLayout {
            spacing: 8
            Item { Layout.fillWidth: true }
            M3Button {
                variant: "text"
                text: dlg.showLog ? "Hide details" : "Show details"
                onClicked: dlg.showLog = !dlg.showLog
            }
            M3Button {
                visible: dlg.running
                variant: "text"
                text: "Cancel"
                onClicked: backend.cancelOperation()
            }
            M3Button {
                visible: !dlg.running
                variant: "filled"
                text: "Close"
                onClicked: dlg.close()
            }
        }
    }

    component Stat: ColumnLayout {
        property string label
        property string value
        spacing: 2
        Layout.fillWidth: true
        M3Text { text: parent.label; role: "labelMedium"; color: m3.onSurfaceVariant }
        M3Text { text: parent.value; role: "titleSmall"; Layout.fillWidth: true }
    }

    ColumnLayout {
        spacing: 16

        // ------------------------------------------------------ status
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                M3Text {
                    Layout.fillWidth: true
                    role: "titleMedium"
                    text: !dlg.running
                          ? (dlg.exitCode === 0 ? "Finished" : dlg.declined ? "Cancelled" : "Something went wrong")
                          : dlg.hasPrompt ? "Your answer is needed" : (dlg.st.phaseText || "Preparing…")
                    color: !dlg.running && dlg.exitCode !== 0 && !dlg.declined ? m3.error : m3.onSurface
                }
                M3Text {
                    Layout.fillWidth: true
                    color: m3.onSurfaceVariant
                    text: !dlg.running
                          ? (dlg.exitCode === 0 ? "Completed in " + dlg.fmtTime(dlg.finishedAt - dlg.startedAt)
                             : dlg.declined ? "Nothing was changed."
                             : "Exit code " + dlg.exitCode + " — open “Show details” for the full log.")
                          : dlg.st.step && dlg.phase === "download"
                            ? dlg.st.step.split("/")[0] + " of " + dlg.st.step.split("/")[1] + " packages downloaded"
                          : dlg.st.step ? "Step " + dlg.st.step : (dlg.app ? dlg.app.name : "All packages")
                }
            }
            M3Text {
                visible: !dlg.busyIndeterminate
                role: "displaySmall"
                text: Math.round(dlg.overall * 100) + "%"
                color: m3.primary
            }
        }

        WavyProgress {
            Layout.fillWidth: true
            value: dlg.overall
            indeterminate: dlg.busyIndeterminate
            running: dlg.running && !dlg.hasPrompt
        }

        // ------------------------------------------------------ stats
        GridLayout {
            Layout.fillWidth: true
            columns: 4
            columnSpacing: 24
            Stat { label: "Speed"; value: dlg.running && dlg.st.speed ? dlg.st.speed : "—" }
            Stat {
                label: "Downloaded"
                value: (dlg.st.downloaded || "—") + (dlg.st.totalDownload ? " of " + dlg.st.totalDownload : "")
            }
            Stat { label: "Elapsed"; value: dlg.fmtTime((dlg.running ? dlg.now : dlg.finishedAt) - dlg.startedAt) }
            Stat {
                label: "Remaining"
                value: dlg.running && dlg.phase === "download" && dlg.st.eta && dlg.st.eta !== "--:--" ? dlg.st.eta : "—"
            }
        }

        // ------------------------------------------------------ current item
        RowLayout {
            Layout.fillWidth: true
            visible: dlg.running && !dlg.hasPrompt && (dlg.st.current || "") !== ""
            spacing: 12
            M3Text {
                Layout.fillWidth: true
                textFormat: Text.StyledText
                color: m3.onSurfaceVariant
                text: "<b>" + (dlg.st.current || "") + "</b>"
                      + (dlg.st.currentDetail ? "  ·  " + dlg.st.currentDetail : "")
            }
            FlatProgress {
                Layout.preferredWidth: 8 * Kirigami.Units.gridUnit
                value: Math.max(0, dlg.st.currentPct || 0) / 100
                indeterminate: dlg.st.currentPct === undefined || dlg.st.currentPct < 0
            }
            M3Text {
                Layout.preferredWidth: 3 * Kirigami.Units.gridUnit
                horizontalAlignment: Text.AlignRight
                role: "labelMedium"
                color: m3.onSurfaceVariant
                text: dlg.st.currentPct >= 0 ? dlg.st.currentPct + "%" : ""
            }
        }

        // ------------------------------------------------------ question
        Rectangle {
            Layout.fillWidth: true
            visible: dlg.hasPrompt
            implicitHeight: promptCol.implicitHeight + 32
            radius: 16
            color: m3.primaryContainer
            ColumnLayout {
                id: promptCol
                anchors.fill: parent
                anchors.margins: 16
                spacing: 4
                M3Text {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    role: "titleMedium"
                    color: m3.onPrimaryContainer
                    text: dlg.hasPrompt ? dlg.prompt.question : ""
                }
                M3Text {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    visible: text !== ""
                    color: m3.onPrimaryContainer
                    text: {
                        const parts = []
                        if (pkgModel.count > 0) parts.push(pkgModel.count + (pkgModel.count === 1 ? " package" : " packages"))
                        if (dlg.st.totalDownload) parts.push("Download " + dlg.st.totalDownload)
                        if (dlg.st.installSize) parts.push("Installed size " + dlg.st.installSize)
                        if (dlg.st.removeSize) parts.push("Frees " + dlg.st.removeSize)
                        return parts.join("  ·  ")
                    }
                }
                Flow {
                    Layout.fillWidth: true
                    Layout.topMargin: 12
                    spacing: 8
                    Repeater {
                        model: dlg.hasPrompt ? dlg.prompt.options : []
                        delegate: M3Button {
                            required property var modelData
                            readonly property bool isDefault: modelData.value === dlg.prompt.default
                            variant: isDefault ? "filled" : "outlined"
                            size: "medium"
                            text: modelData.label
                            iconName: dlg.prompt.kind === "yesno" && isDefault ? "dialog-ok-apply" : ""
                            focus: isDefault
                            onClicked: backend.answerPrompt(modelData.value)
                        }
                    }
                }
            }
        }

        // ------------------------------------------------------ AUR notice
        M3Text {
            Layout.fillWidth: true
            visible: dlg.running && dlg.app !== null && dlg.app.repo === "aur"
            wrapMode: Text.Wrap
            role: "bodySmall"
            color: m3.tertiary
            text: "AUR package — built from source on your computer. Only install AUR packages you trust."
        }

        // ------------------------------------------------------ packages
        RowLayout {
            Layout.fillWidth: true
            visible: pkgModel.count > 0
            M3Text { text: "Packages (" + pkgModel.count + ")"; role: "titleSmall" }
            Item { Layout.fillWidth: true }
            M3Text {
                role: "labelMedium"
                color: m3.onSurfaceVariant
                text: {
                    let done = 0
                    for (let i = 0; i < pkgModel.count; i++)
                        if (dlg.isDone(pkgModel.get(i).status)) done++
                    return done + " of " + pkgModel.count + " done"
                }
            }
        }
        ListView {
            id: pkgList
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(count, 5) * 36
            visible: count > 0
            clip: true
            model: ListModel { id: pkgModel }
            QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
            delegate: RowLayout {
                required property string name
                required property string version
                required property string kind
                required property string status
                required property int progress
                width: pkgList.width - 12
                height: 36
                spacing: 12
                Item {   // ○ waiting · spinner working · ✓ done
                    implicitWidth: 18
                    implicitHeight: 18
                    Rectangle {
                        anchors.centerIn: parent
                        visible: status === "pending"
                        width: 10; height: 10; radius: 5
                        color: "transparent"
                        border.width: 2
                        border.color: m3.outline
                    }
                    QQC2.BusyIndicator {
                        anchors.fill: parent
                        visible: dlg.isActive(status)
                        running: visible
                        padding: 0
                    }
                    M3Text {
                        anchors.centerIn: parent
                        visible: dlg.isDone(status)
                        text: "✓"
                        role: "titleSmall"
                        color: m3.primary
                    }
                }
                M3Text {
                    text: name
                    role: dlg.isActive(status) ? "titleSmall" : "bodyMedium"
                    color: status === "pending" ? m3.onSurfaceVariant : m3.onSurface
                    Layout.maximumWidth: pkgList.width * 0.45
                }
                M3Text {
                    text: version
                    role: "bodySmall"
                    color: m3.onSurfaceVariant
                    Layout.fillWidth: true
                }
                SourceBadge { visible: kind === "aur"; repo: "aur" }
                FlatProgress {
                    visible: dlg.isActive(status)
                    Layout.preferredWidth: 6 * Kirigami.Units.gridUnit
                    value: Math.max(0, progress) / 100
                    indeterminate: progress < 0
                }
                M3Text {
                    Layout.preferredWidth: 5 * Kirigami.Units.gridUnit
                    horizontalAlignment: Text.AlignRight
                    role: "labelMedium"
                    color: m3.onSurfaceVariant
                    text: dlg.isActive(status) && progress >= 0 ? progress + "%" : dlg.statusText(status)
                }
            }
        }

        // ------------------------------------------------------ raw log
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 12 * Kirigami.Units.gridUnit
            visible: dlg.showLog
            radius: 12
            color: m3.surfaceContainerLowest
            QQC2.ScrollView {
                anchors.fill: parent
                anchors.margins: 8
                QQC2.TextArea {
                    id: log
                    readOnly: true
                    wrapMode: TextEdit.WrapAnywhere
                    textFormat: TextEdit.PlainText
                    font.family: "monospace"
                    font.pointSize: Qt.application.font.pointSize * 0.85
                    color: m3.onSurfaceVariant
                    background: Item {}
                    onTextChanged: cursorPosition = length
                }
            }
        }
    }
}
