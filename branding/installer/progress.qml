import QtQuick
import calamares.slideshow 1.0

Presentation {
    id: presentation

    function onActivate() { presentation.currentSlide = 0 }

    Slide {
        anchors.fill: parent

        Rectangle {
            anchors.fill: parent
            color: "#f6f7fb"
        }

        Rectangle {
            anchors.fill: parent
            radius: 16
            border.color: "#d2daeb"

            gradient: Gradient {
                GradientStop { position: 0.0; color: "#eef4ff" }
                GradientStop { position: 1.0; color: "#e6eafb" }
            }

            Image {
                anchors.centerIn: parent
                width: Math.min(parent.width * 0.35, parent.height * 0.55, 116)
                height: width
                source: "logo.png"
                fillMode: Image.PreserveAspectFit
            }
        }
    }
}
