import QtQuick
import org.kde.kirigami 2 as Kirigami

Rectangle {
    id: root
    color: "#0f5ea8"
    property int stage

    onStageChanged: {
        if (stage == 2) introAnimation.running = true;
        else if (stage == 5) { introAnimation.target = busyIndicator; introAnimation.from = 1; introAnimation.to = 0; introAnimation.running = true; }
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("images/background.png")
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#33003366" }
            GradientStop { position: 1.0; color: "#553a8fd0" }
        }
    }

    Item {
        id: content
        anchors.fill: parent
        opacity: 0

        Column {
            anchors.centerIn: parent
            spacing: 18
            Image {
                id: logo
                anchors.horizontalCenter: parent.horizontalCenter
                source: Qt.resolvedUrl("images/logo.png")
                sourceSize.width: Kirigami.Units.gridUnit * 10
                sourceSize.height: Kirigami.Units.gridUnit * 10
                width: Kirigami.Units.gridUnit * 10
                height: Kirigami.Units.gridUnit * 10
                fillMode: Image.PreserveAspectFit
                smooth: true
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Fruitiger OS"
                color: "white"
                font.pixelSize: Math.round(Kirigami.Units.gridUnit * 2)
                font.weight: Font.Light
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "1.0 Aero Edition"
                color: "#d8f3ff"
                font.pixelSize: Math.round(Kirigami.Units.gridUnit * 0.9)
            }
        }

        Image {
            id: busyIndicator
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: Kirigami.Units.gridUnit * 4
            asynchronous: true
            source: "images/busywidget.svgz"
            sourceSize.height: Kirigami.Units.gridUnit * 2
            sourceSize.width: Kirigami.Units.gridUnit * 2
            RotationAnimator on rotation {
                from: 0; to: 360; duration: 2000; loops: Animation.Infinite
                running: Kirigami.Units.longDuration > 1
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: Kirigami.Units.gridUnit * 1.5
            color: "#ecf9ff"
            text: "Starting Fruitiger OS..."
            font.pixelSize: Math.round(Kirigami.Units.gridUnit * 0.7)
        }
    }

    OpacityAnimator {
        id: introAnimation
        running: false
        target: content
        from: 0
        to: 1
        duration: Kirigami.Units.veryLongDuration * 2
        easing.type: Easing.InOutQuad
    }
}
