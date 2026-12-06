#include <QFile>
#include <QGuiApplication>
#include <QJsonArray>
#include <QJsonDocument>
#include <QProcess>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickStyle>
#include <QSet>
#include <QSettings>
#include <QStandardPaths>

class DesktopSettings : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool dark READ dark NOTIFY appearanceChanged)
    Q_PROPERTY(bool busy READ busy NOTIFY appearanceChanged)

public:
    explicit DesktopSettings(const QJsonArray &sections)
    {
        for (const auto &section : sections) {
            m_modules.insert(section.toArray().at(6).toString());
        }
        m_modules.insert(QStringLiteral("kcm_wallpaper"));
        m_modules.insert(QStringLiteral("kcm_soundtheme"));
        m_modules.insert(QStringLiteral("kcm_clock"));
        m_modules.insert(QStringLiteral("kcm_updates"));
        const auto dir = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation);
        const QSettings config(dir + QStringLiteral("/kdeglobals"), QSettings::IniFormat);
        m_dark = config.value(QStringLiteral("ColorScheme"), QStringLiteral("OneMidnight")).toString()
            != QStringLiteral("OneSilver");
        connect(&m_apply, &QProcess::finished, this, [this](int rc, QProcess::ExitStatus status) {
            const bool success = status == QProcess::NormalExit && rc == 0;
            if (success) {
                m_dark = m_nextDark;
                QProcess::startDetached(QStringLiteral("/usr/bin/plasma-apply-desktoptheme"),
                    {m_dark ? QStringLiteral("breeze-dark") : QStringLiteral("breeze-light")});
            }
            emit appearanceChanged();
            emit appearanceApplied(success);
        });
        connect(&m_apply, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
            if (error == QProcess::FailedToStart) {
                emit appearanceChanged();
                emit appearanceApplied(false);
            }
        });
    }

    bool dark() const { return m_dark; }
    bool busy() const { return m_apply.state() != QProcess::NotRunning; }

    Q_INVOKABLE bool openModule(const QString &module)
    {
        return m_modules.contains(module) && QProcess::startDetached(QStringLiteral("/usr/bin/kcmshell6"), {module});
    }

    Q_INVOKABLE bool openMaintenance(const QString &action)
    {
        if (action == QStringLiteral("updates")) {
            return QProcess::startDetached(QStringLiteral("/usr/lib/oneos/updates-dialog"));
        }
        if (action == QStringLiteral("recovery")) {
            return QProcess::startDetached(QStringLiteral("/usr/bin/python3"), {QStringLiteral("/usr/lib/oneos/oneos-recovery-dialog.py")});
        }
        return false;
    }

    Q_INVOKABLE void setDark(bool dark)
    {
        if (busy() || dark == m_dark) {
            return;
        }
        m_nextDark = dark;
        m_apply.start(QStringLiteral("/usr/bin/plasma-apply-colorscheme"),
                      {dark ? QStringLiteral("OneMidnight") : QStringLiteral("OneSilver")});
        emit appearanceChanged();
    }

Q_SIGNALS:
    void appearanceChanged();
    void appearanceApplied(bool success);

private:
    QSet<QString> m_modules;
    QProcess m_apply;
    bool m_dark = true;
    bool m_nextDark = true;
};

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("One OS Settings"));
    app.setDesktopFileName(QStringLiteral("oneos-settings"));
    QQuickStyle::setStyle(QStringLiteral("Basic"));
    const auto directory = QStringLiteral("/usr/share/oneos/settings/");
    QFile file(directory + QStringLiteral("sections.json"));
    if (!file.open(QIODevice::ReadOnly)) {
        return 1;
    }
    const auto sections = QJsonDocument::fromJson(file.readAll()).array();
    if (sections.isEmpty()) {
        return 1;
    }
    DesktopSettings desktop(sections);
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("desktopSettings"), &desktop);
    engine.rootContext()->setContextProperty(QStringLiteral("sections"), sections.toVariantList());
    engine.rootContext()->setContextProperty(QStringLiteral("iconsDir"),
        QStringLiteral("file:///usr/share/icons/hicolor/256x256/apps/"));
    engine.rootContext()->setContextProperty(QStringLiteral("wallpaperUrl"),
        QStringLiteral("file:///usr/share/wallpapers/OneOS/contents/images/1920x1080.jpg"));
    engine.load(QUrl::fromLocalFile(directory + QStringLiteral("Main.qml")));
    return engine.rootObjects().isEmpty() ? 1 : app.exec();
}

#include "main.moc"
