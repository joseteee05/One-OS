import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: screen
    width: 1440
    height: 900
    property date now: new Date()
    property bool waiting: false
    readonly property string title: "One OS @ONEOS_VERSION@"

    component GlassField: TextField {
        implicitHeight: screen.height < 670 ? 39 : 47
        leftPadding: 16
        rightPadding: 16
        font.pixelSize: 15
        color: "#282330"
        placeholderTextColor: "#5f576b"
        background: Rectangle {
            radius: 17
            color: "#f4f1f8"
            border.color: parent.activeFocus ? "#7a6596" : "#fbfdf8"
        }
    }

    function authenticate() {
        if (!waiting && username.text.trim().length && password.text.length) {
            waiting = true
            feedback.text = qsTr("Signing in…")
            sddm.login(username.text.trim(), password.text, sessions.currentIndex)
        }
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: screen.now = new Date()
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            screen.waiting = false
            password.clear()
            feedback.text = qsTr("Sign-in failed. Check your username and password.")
            password.forceActiveFocus()
        }
        function onLoginSucceeded() {
            password.clear()
        }
    }

    Rectangle {
        anchors.fill: parent
        color: "#c2b9cf"
        Image {
            anchors.fill: parent
            source: "wallpaper.jpg"
            fillMode: Image.PreserveAspectCrop
            sourceSize.width: 1920
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: "#20121d4b" }
                GradientStop { position: 1; color: "#38101d41" }
            }
        }
    }

    Text {
        anchors { left: parent.left; top: parent.top; margins: 28 }
        text: screen.title
        color: "#f2f6ff"
        font.pixelSize: 22
        font.weight: Font.DemiBold
    }

    Column {
        visible: screen.width >= 820
        anchors { left: parent.left; leftMargin: Math.round(screen.width * 0.065); top: parent.top; topMargin: Math.round(screen.height * 0.18) }
        spacing: 3
        Text {
            text: screen.now.toLocaleDateString(Qt.locale(), Locale.LongFormat)
            font.pixelSize: 19
            color: "#d2dfff"
        }
        Text {
            text: Qt.formatTime(screen.now, "HH:mm")
            font.pixelSize: Math.min(154, screen.width * 0.105)
            font.weight: Font.Light
            color: "#f9fcf7"
        }
    }

    Rectangle {
        id: card
        width: Math.min(474, screen.width - 44)
        height: content.implicitHeight + (screen.height < 670 ? 28 : 48)
        anchors.verticalCenter: parent.verticalCenter
        x: screen.width >= 820 ? screen.width - width - Math.max(34, screen.width * 0.07) : (screen.width - width) / 2
        radius: 32
        border.color: "#f8fcf7"
        gradient: Gradient {
            GradientStop { position: 0; color: "#eaf6faf5" }
            GradientStop { position: 1; color: "#ece8e0ee" }
        }

        ColumnLayout {
            id: content
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: screen.height < 670 ? 14 : 24 }
            spacing: screen.height < 670 ? 8 : 13
            Image {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 132
                Layout.preferredHeight: screen.height < 670 ? 70 : 103
                source: "orbit.svg"
                fillMode: Image.PreserveAspectFit
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: screen.title
                color: "#292133"
                font.pixelSize: screen.height < 670 ? 31 : 38
                font.weight: Font.DemiBold
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: qsTr("Sign in to your local account")
                color: "#5a4d66"
                font.pixelSize: 15
            }
            GlassField {
                id: username
                Layout.fillWidth: true
                Layout.topMargin: 8
                text: userModel.lastUser
                placeholderText: qsTr("Username")
                Accessible.name: placeholderText
                selectByMouse: true
                onAccepted: password.forceActiveFocus()
                Component.onCompleted: {
                    if (text.length)
                        password.forceActiveFocus()
                    else
                        forceActiveFocus()
                }
            }
            GlassField {
                id: password
                Layout.fillWidth: true
                placeholderText: qsTr("Password")
                Accessible.name: placeholderText
                echoMode: TextInput.Password
                inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                onAccepted: screen.authenticate()
            }
            Button {
                Layout.fillWidth: true
                Layout.preferredHeight: 42
                text: qsTr("Sign In")
                enabled: !screen.waiting && username.text.trim().length > 0 && password.text.length > 0
                onClicked: screen.authenticate()
                background: Rectangle {
                    radius: 13
                    color: parent.down ? "#4c3d60" : "#66517e"
                    opacity: parent.enabled ? 1 : 0.48
                }
                contentItem: Text {
                    text: parent.text
                    color: "white"
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    font.weight: Font.DemiBold
                }
            }
            Text {
                id: feedback
                Layout.fillWidth: true
                color: "#913d50"
                wrapMode: Text.WordWrap
                Accessible.name: text
                visible: text.length > 0
            }
            ComboBox {
                id: sessions
                Layout.fillWidth: true
                Layout.preferredHeight: 38
                background: Rectangle {
                    radius: 13
                    color: "#f4f0f8"
                    border.color: parent.activeFocus ? "#7a6596" : "#fbfdf8"
                }
                model: sessionModel
                textRole: "name"
                currentIndex: sessionModel.lastIndex

                function selectFirstSession() {
                    if (userModel.lastUser)
                        return
                    const oneShell = find("One OS (Silver Glass)")
                    if (oneShell >= 0)
                        currentIndex = oneShell
                }

                Component.onCompleted: selectFirstSession()
                onCountChanged: selectFirstSession()
                Accessible.name: qsTr("Desktop session")
            }
        }
    }

    RowLayout {
        anchors { left: parent.left; bottom: parent.bottom; margins: 23 }
        Button {
            text: qsTr("Shut Down")
            visible: sddm.canPowerOff
            onClicked: sddm.powerOff()
        }
        Button {
            text: qsTr("Restart")
            visible: sddm.canReboot
            onClicked: sddm.reboot()
        }
    }
}
