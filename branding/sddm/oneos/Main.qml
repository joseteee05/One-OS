import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: screen
    width: 1280
    height: 800

    readonly property bool spanish: Qt.locale().name.startsWith("es")
    property date currentTime: new Date()
    property bool authenticating: false
    property string status: ""

    function label(english, translated) {
        return spanish ? translated : english
    }

    function authenticate() {
        if (authenticating || username.text.trim().length === 0)
            return
        authenticating = true
        status = ""
        sddm.login(username.text.trim(), password.text, sessions.currentIndex)
    }

    component LoginField: TextField {
        id: field
        leftPadding: 13
        rightPadding: 13
        color: "#f5f7ff"
        placeholderTextColor: "#aeb9d9"
        selectionColor: "#6174ce"
        selectedTextColor: "#ffffff"
        font.pixelSize: 15
        background: Rectangle {
            radius: 10
            color: "#252f51"
            border.color: field.activeFocus ? "#a4b7ff" : "#59688e"
            border.width: field.activeFocus ? 2 : 1
        }
    }

    component LoginAction: Button {
        id: action
        property bool primary: false
        leftPadding: 16
        rightPadding: 16
        contentItem: Label {
            text: action.text
            color: action.enabled ? "#f5f7ff" : "#9ba6c8"
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            font.pixelSize: 14
            font.bold: action.primary
        }
        background: Rectangle {
            radius: 11
            color: !action.enabled ? "#303853"
                : action.primary ? (action.down ? "#465bc0" : "#5269d1")
                : (action.down ? "#323f67" : "#242e4f")
            border.color: action.activeFocus ? "#b6c4ff" : "#67759f"
            border.width: action.activeFocus ? 2 : 1
        }
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: screen.currentTime = new Date()
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            screen.authenticating = false
            screen.status = screen.label("Check your username and password.", "Revisa el usuario y la contraseña.")
            password.clear()
            password.forceActiveFocus()
        }
    }

    Rectangle {
        anchors.fill: parent
        color: "#101832"
    }

    Image {
        anchors.fill: parent
        source: config.background
        fillMode: Image.PreserveAspectCrop
    }

    Row {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.margins: Math.max(20, screen.width * 0.045)
        spacing: 10
        Image {
            width: 26
            height: 26
            source: config.logo || ""
            fillMode: Image.PreserveAspectFit
        }
        Label {
            anchors.verticalCenter: parent.verticalCenter
            color: "#e5e9f9"
            font.pixelSize: 17
            text: "ONE OS"
        }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width - 40, 440)
        height: form.implicitHeight + 48
        radius: 22
        color: "#181f3a"
        border.color: "#626e9b"
        border.width: 1

        ColumnLayout {
            id: form
            anchors.fill: parent
            anchors.margins: 24
            spacing: 10

            Label {
                Layout.alignment: Qt.AlignHCenter
                color: "#f5f7ff"
                font.pixelSize: 43
                text: screen.currentTime.toLocaleTimeString(Qt.locale(), Locale.ShortFormat)
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                color: "#c5cfee"
                text: screen.currentTime.toLocaleDateString(Qt.locale(), Locale.LongFormat)
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: 8
                color: "#f5f7ff"
                font.pixelSize: 20
                font.bold: true
                text: screen.label("Sign in to ONE OS", "Inicia sesión en ONE OS")
            }
            LoginField {
                id: username
                objectName: "oneosUsername"
                Layout.fillWidth: true
                Layout.preferredHeight: 40
                enabled: !screen.authenticating
                placeholderText: screen.label("Username", "Usuario")
                Accessible.name: placeholderText
                inputMethodHints: Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText
                text: userModel.lastUser || ""
                onAccepted: password.forceActiveFocus()
            }
            LoginField {
                id: password
                objectName: "oneosPassword"
                Layout.fillWidth: true
                Layout.preferredHeight: 40
                enabled: !screen.authenticating
                placeholderText: screen.label("Password", "Contraseña")
                Accessible.name: placeholderText
                echoMode: TextInput.Password
                onAccepted: screen.authenticate()
            }
            LoginAction {
                id: loginButton
                objectName: "oneosSignIn"
                Layout.fillWidth: true
                Layout.preferredHeight: 40
                primary: true
                enabled: !screen.authenticating && username.text.trim().length > 0
                text: screen.label("Sign in", "Iniciar sesión")
                onClicked: screen.authenticate()
            }
            Label {
                Layout.fillWidth: true
                color: "#ffc4c4"
                wrapMode: Text.WordWrap
                visible: screen.status.length > 0
                text: screen.status
            }
            ComboBox {
                id: sessions
                Layout.fillWidth: true
                model: sessionModel
                textRole: "name"
                currentIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
                Accessible.name: screen.label("Desktop session", "Sesión de escritorio")
                visible: count > 1
            }
        }
    }

    RowLayout {
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.margins: 22
        spacing: 10

        LoginAction {
            text: screen.label("Restart", "Reiniciar")
            enabled: sddm.canReboot
            onClicked: sddm.reboot()
        }
        LoginAction {
            text: screen.label("Shut down", "Apagar")
            enabled: sddm.canPowerOff
            onClicked: sddm.powerOff()
        }
    }

    Component.onCompleted: {
        if (username.text.length > 0)
            password.forceActiveFocus()
        else
            username.forceActiveFocus()
    }
}
