import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    Slide {
        Image {
            source: "oneos-welcome.png"
            width: parent.width * 0.90
            height: parent.height * 0.65
            anchors.centerIn: parent
            fillMode: Image.PreserveAspectFit
        }
    }
}
