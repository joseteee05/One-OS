import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import io.calamares.ui 1.0

Rectangle {
    id: page
    color: "#f6f7fb"

    readonly property bool spanish: /atrás|anterior|volver/i.test(ViewManager.backLabel.replace("&", ""))

    component FieldLabel: Text {
        Layout.fillWidth: true
        font.pixelSize: 14
        font.weight: Font.Medium
        color: "#25314c"
        wrapMode: Text.WordWrap
    }

    component FieldError: Text {
        Layout.fillWidth: true
        visible: text.length > 0
        font.pixelSize: 13
        color: "#a12436"
        wrapMode: Text.WordWrap
    }

    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: form.y * 2 + form.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        ColumnLayout {
            id: form
            width: Math.min(page.width - 44, 450)
            x: (page.width - width) / 2
            y: Math.max(12, (page.height - implicitHeight) / 2)
            spacing: 9

            SetupHeader {
                Layout.fillWidth: true
                artwork: "users.png"
                title: page.spanish ? "Crea tu cuenta" : "Create your account"
                subtitle: page.spanish ? "Usarás esta cuenta para entrar en One OS." : "You’ll use this account to sign in to One OS."
                Layout.bottomMargin: 7
            }

            FieldLabel { id: fullNameLabel; text: page.spanish ? "¿Cómo te llamas?" : "What is your name?" }
            SetupField {
                Layout.fillWidth: true
                Accessible.name: fullNameLabel.text
                placeholderText: page.spanish ? "Nombre completo" : "Full name"
                text: config ? config.fullName : ""
                enabled: config && config.isEditable("fullName")
                onTextEdited: config.fullName = text
            }

            FieldLabel { id: loginLabel; text: page.spanish ? "Nombre de usuario" : "Username" }
            SetupField {
                Layout.fillWidth: true
                Accessible.name: loginLabel.text
                text: config ? config.loginName : ""
                enabled: config && config.isEditable("loginName")
                onTextEdited: config.loginName = text
            }
            FieldError { text: config && config.loginName ? config.loginNameStatus : "" }

            FieldLabel { id: hostLabel; text: page.spanish ? "Nombre del equipo" : "Computer name" }
            SetupField {
                Layout.fillWidth: true
                Accessible.name: hostLabel.text
                text: config ? config.hostname : ""
                enabled: config && config.isEditable("hostname")
                onTextEdited: config.hostname = text
            }
            FieldError { text: config && config.hostname ? config.hostnameStatus : "" }

            FieldLabel { text: page.spanish ? "Contraseña" : "Password" }
            RowLayout {
                Layout.fillWidth: true
                spacing: 9
                SetupField {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Accessible.name: placeholderText
                    placeholderText: page.spanish ? "Contraseña" : "Password"
                    echoMode: TextInput.Password
                    text: config ? config.userPassword : ""
                    onTextEdited: config.userPassword = text
                }
                SetupField {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Accessible.name: placeholderText
                    placeholderText: page.spanish ? "Repite la contraseña" : "Repeat password"
                    echoMode: TextInput.Password
                    text: config ? config.userPasswordSecondary : ""
                    onTextEdited: config.userPasswordSecondary = text
                }
            }
            FieldError {
                text: config && config.userPasswordSecondary ? config.userPasswordMessage : ""
            }
        }
    }
}
