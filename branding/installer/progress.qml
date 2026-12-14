import QtQuick
import calamares.slideshow 1.0

Presentation {
    id: presentation

    function onActivate() { presentation.currentSlide = 0 }

    Slide {
        anchors.fill: parent

        Rectangle {
            anchors.fill: parent
            color: "#19233b"
        }

        Rectangle {
            anchors.fill: parent
            radius: 16
            border.color: "#3d5076"

            gradient: Gradient {
                GradientStop { position: 0.0; color: "#243763" }
                GradientStop { position: 1.0; color: "#111a30" }
            }

            Image {
                anchors.centerIn: parent
                width: Math.min(parent.width * 0.65, 304)
                height: parent.height * 0.55
                source: "wordmark.png"
                fillMode: Image.PreserveAspectFit
            }
        }
    }
}
