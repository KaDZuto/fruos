import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#0f5ea8"
    property string notificationMessage: ""
    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0

    Image {
        id: bg
        anchors.fill: parent
        source: Qt.resolvedUrl(config.background || "assets/background.jpg")
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: true
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#22003366" }
            GradientStop { position: 0.45; color: "#00000000" }
            GradientStop { position: 1.0; color: "#551a4f7a" }
        }
    }
    // floating bokeh
    Repeater {
        model: 8
        Rectangle {
            width: 120 + index*35; height: width; radius: width/2
            x: (index*230 + 60) % (root.width - width)
            y: (index*90 + 30) % (root.height - 220)
            color: index % 2 == 0 ? "#22ffffff" : "#18b7f4ff"
            border.color: "#33ffffff"; border.width: 1
            opacity: 0.35
        }
    }

    // clock
    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        anchors.topMargin: root.height * 0.09
        spacing: 4
        Text {
            id: clockTime
            anchors.horizontalCenter: parent.horizontalCenter
            color: "white"
            font.pixelSize: 64
            font.weight: Font.Light
            text: Qt.formatTime(new Date(), "HH:mm")
            layer.enabled: true
        }
        Text {
            id: clockDate
            anchors.horizontalCenter: parent.horizontalCenter
            color: "#e8f7ff"
            font.pixelSize: 18
            text: Qt.formatDate(new Date(), "dddd, d MMMM yyyy")
        }
        Timer { interval: 1000; running: true; repeat: true; onTriggered: { clockTime.text = Qt.formatTime(new Date(), "HH:mm"); clockDate.text = Qt.formatDate(new Date(), "dddd, d MMMM yyyy") } }
    }

    // center glass panel
    Rectangle {
        id: panel
        width: Math.min(520, root.width - 80)
        height: col.implicitHeight + 48
        radius: 18
        anchors.centerIn: parent
        anchors.verticalCenterOffset: 30
        color: "#55f4fbff"
        border.color: "#99e9fbff"
        border.width: 1
        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            radius: 17
            color: "transparent"
            border.color: "#55ffffff"
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            height: parent.height * 0.45
            radius: 18
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#88ffffff" }
                GradientStop { position: 1.0; color: "#00ffffff" }
            }
        }

        ColumnLayout {
            id: col
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            anchors.margins: 24
            spacing: 14

            Image {
                Layout.alignment: Qt.AlignHCenter
                source: Qt.resolvedUrl(config.logo || "assets/logo.png")
                sourceSize.width: 96; sourceSize.height: 96
                width: 96; height: 96
                fillMode: Image.PreserveAspectFit
                smooth: true
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "Fruitiger OS"
                color: "#0c3e63"
                font.pixelSize: 30
                font.weight: Font.DemiBold
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "1.0 Aero Edition"
                color: "#2e6f96"
                font.pixelSize: 14
            }

            // user avatar/name
            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 12
                Rectangle {
                    width: 64; height: 64; radius: 32
                    color: "#ddeff8"
                    border.color: "#a8d5ef"; border.width: 2
                    clip: true
                    Image {
                        anchors.fill: parent; anchors.margins: 2
                        source: "/usr/share/sddm/faces/" + (userModel.lastUser || "fruitiger") + ".face.icon"
                        fillMode: Image.PreserveAspectCrop
                        smooth: true
                        visible: status === Image.Ready
                    }
                    Text {
                        anchors.centerIn: parent
                        text: (userName.currentText || "F").charAt(0).toUpperCase()
                        color: "#4b86ad"; font.pixelSize: 28; font.weight: Font.DemiBold
                        visible: !avatarImg.visible
                    }
                    Image { id: avatarImg; visible: false }
                }
                ColumnLayout {
                    spacing: 2
                    ComboBox {
                        id: userName
                        Layout.preferredWidth: 260
                        model: userModel
                        textRole: "name"
                        currentIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
                        editable: true
                        font.pixelSize: 16
                        onAccepted: passwordField.forceActiveFocus()
                    }
                    Text { text: "Local account"; color: "#4e7894"; font.pixelSize: 12 }
                }
            }

            TextField {
                id: passwordField
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 340
                placeholderText: "Password"
                echoMode: TextInput.Password
                font.pixelSize: 14
                leftPadding: 14; rightPadding: 14; topPadding: 10; bottomPadding: 10
                background: Rectangle {
                    radius: 10
                    color: "#f4fbff"
                    border.color: passwordField.activeFocus ? "#66b7f0" : "#a9d4ea"
                    border.width: 1
                }
                Keys.onReturnPressed: login()
                Keys.onEnterPressed: login()
            }

            Text {
                id: errorText
                Layout.alignment: Qt.AlignHCenter
                text: notificationMessage
                color: "#b03030"
                font.pixelSize: 12
                visible: text.length > 0
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 10
                Button {
                    id: loginButton
                    text: "Sign in"
                    Layout.preferredWidth: 160
                    Layout.preferredHeight: 40
                    onClicked: login()
                    contentItem: Text { text: loginButton.text; color: "white"; font.pixelSize: 15; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    background: Rectangle {
                        radius: 10
                        gradient: Gradient {
                            GradientStop { position: 0.0; color: loginButton.down ? "#4fa3df" : "#8ad0ff" }
                            GradientStop { position: 0.5; color: loginButton.down ? "#2e84c7" : "#57b0ea" }
                            GradientStop { position: 1.0; color: loginButton.down ? "#1f6cae" : "#3a96d4" }
                        }
                        border.color: "#6ea9d2"; border.width: 1
                    }
                }
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 8
                Text { text: "Session:"; color: "#2d6488"; font.pixelSize: 12 }
                ComboBox {
                    id: sessionBox
                    model: sessionModel
                    textRole: "name"
                    currentIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
                    Layout.preferredWidth: 220
                    onCurrentIndexChanged: root.sessionIndex = currentIndex
                }
            }
        }
    }

    // bottom bar
    Rectangle {
        anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
        height: 54
        color: "#334d6f8d"
        border.color: "#44ffffff"
        Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; height: 1; color: "#77ffffff" }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 20
            Text { text: "Fruitiger OS 1.0 Aero Edition"; color: "#eef9ff"; font.pixelSize: 13 }
            Item { Layout.fillWidth: true }
            // keyboard layout indicator
            Text {
                id: kbdLabel
                text: keyboard.layouts && keyboard.layouts.length > 0 ? (keyboard.layouts[keyboard.currentLayout].shortName || keyboard.layouts[keyboard.currentLayout].longName || "") : ""
                color: "#eef9ff"; font.pixelSize: 12
                visible: text.length > 0
                MouseArea { anchors.fill: parent; onClicked: keyboard.currentLayout = (keyboard.currentLayout + 1) % keyboard.layouts.length }
            }
            ToolButton {
                text: "Suspend"; visible: sddm.canSuspend
                onClicked: sddm.suspend()
                contentItem: Text { text: parent.text; color: "#eef9ff"; font.pixelSize: 12 }
            }
            ToolButton {
                text: "Restart"; visible: sddm.canReboot
                onClicked: sddm.reboot()
                contentItem: Text { text: parent.text; color: "#eef9ff"; font.pixelSize: 12 }
            }
            ToolButton {
                text: "Shut Down"; visible: sddm.canPowerOff
                onClicked: sddm.powerOff()
                contentItem: Text { text: parent.text; color: "#eef9ff"; font.pixelSize: 12 }
            }
        }
    }

    function login() {
        notificationMessage = ""
        var user = userName.editText !== undefined && userName.editText.length > 0 ? userName.editText : userName.currentText
        sddm.login(user, passwordField.text, sessionBox.currentIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            notificationMessage = "Incorrect password. Please try again."
            passwordField.text = ""
            passwordField.forceActiveFocus()
        }
        function onLoginSucceeded() {
        }
    }

    Component.onCompleted: {
        passwordField.forceActiveFocus()
    }
}
