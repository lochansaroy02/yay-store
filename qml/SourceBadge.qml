import QtQuick

Badge {
    property string repo
    text: repo === "aur" ? "AUR" : repo
    container: repo === "aur" ? m3.tertiaryContainer : m3.secondaryContainer
    content: repo === "aur" ? m3.onTertiaryContainer : m3.onSecondaryContainer
}
