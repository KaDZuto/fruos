import QtQuick 2.15
import calamares.slideshow 1.0

Presentation {
    id: presentation

    Timer {
        interval: 12000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Slide {
        Image {
            anchors.fill: parent
            source: "slide1.png"
            fillMode: Image.PreserveAspectCrop
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            height: 120
            color: "#6600142a"
        }
        Column {
            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 28
            spacing: 6
            Text { text: "Welcome to Fruitiger OS"; color: "white"; font.pixelSize: 28; font.bold: true }
            Text { text: "A bright Frutiger Aero desktop built on Debian 13 and KDE Plasma 6."; color: "#e8f8ff"; font.pixelSize: 16 }
        }
    }

    Slide {
        Image {
            anchors.fill: parent
            source: "slide2.png"
            fillMode: Image.PreserveAspectCrop
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            height: 120
            color: "#6600142a"
        }
        Column {
            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 28
            spacing: 6
            Text { text: "Glass, light, and motion"; color: "white"; font.pixelSize: 28; font.bold: true }
            Text { text: "Custom wallpapers, sounds, icons, themes, and a polished Aero experience."; color: "#e8f8ff"; font.pixelSize: 16 }
        }
    }

    Slide {
        Image {
            anchors.fill: parent
            source: "slide3.png"
            fillMode: Image.PreserveAspectCrop
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            height: 120
            color: "#6600142a"
        }
        Column {
            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 28
            spacing: 6
            Text { text: "Ready for everyday use"; color: "white"; font.pixelSize: 28; font.bold: true }
            Text { text: "Firefox, Dolphin, VLC, Libre-ready base apps, and Debian repositories after install."; color: "#e8f8ff"; font.pixelSize: 16 }
        }
    }
}
