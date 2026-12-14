#include <QFile>
#include <QDBusPendingCallWatcher>
#include <QGuiApplication>
#include <QHash>
#include <QJsonArray>
#include <QJsonDocument>
#include <QImageReader>
#include <QLinearGradient>
#include <QLocale>
#include <QPalette>
#include <QPainter>
#include <QPainterPath>
#include <QProcess>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickPaintedItem>
#include <QQuickStyle>
#include <QQuickWindow>
#include <QRegion>
#include <QSet>
#include <QSettings>
#include <QStandardPaths>
#include <QStorageInfo>
#include <QTimer>
#include <QVariant>
#include <NetworkManagerQt/Manager>
#include <NetworkManagerQt/WirelessDevice>
#include <NetworkManagerQt/WirelessNetwork>
#include <algorithm>

static const QString wallpaperPath = QStringLiteral("/usr/share/wallpapers/OneOS/contents/images/1920x1080.jpg");

class SettingsBackdrop : public QQuickPaintedItem
{
    Q_OBJECT
    Q_PROPERTY(bool dark MEMBER m_dark NOTIFY appearanceChanged)
    Q_PROPERTY(qreal strength MEMBER m_strength NOTIFY appearanceChanged)
    Q_PROPERTY(qreal radius MEMBER m_radius NOTIFY appearanceChanged)

public:
    explicit SettingsBackdrop(QQuickItem *parent = nullptr) : QQuickPaintedItem(parent)
    {
        connect(this, &SettingsBackdrop::appearanceChanged, this, [this] { update(); });
    }

    void paint(QPainter *painter) override
    {
        const QRectF frame = boundingRect().adjusted(.5, .5, -.5, -.5);
        QPainterPath outline;
        outline.addRoundedRect(frame, m_radius, m_radius);
        painter->setRenderHint(QPainter::Antialiasing);
        QLinearGradient gradient(frame.topLeft(), frame.bottomLeft());
        gradient.setColorAt(0, QColor(m_dark ? "#293c62" : "#cfdef5"));
        gradient.setColorAt(.58, QColor(m_dark ? "#172440" : "#e8effb"));
        gradient.setColorAt(1, QColor(m_dark ? "#24213e" : "#e2d9ef"));
        painter->fillPath(outline, gradient);

        if (m_strength > 0) {
            static const QImage wallpaper = [] {
                QImageReader reader(wallpaperPath);
                reader.setScaledSize(reader.size().scaled(1024, 1024, Qt::KeepAspectRatio));
                return reader.read();
            }();
            if (!wallpaper.isNull()) {
                QRectF target(QPointF(), QSizeF(wallpaper.size()).scaled(frame.size(), Qt::KeepAspectRatioByExpanding));
                target.moveCenter(frame.center());
                painter->save();
                painter->setClipPath(outline);
                painter->setRenderHint(QPainter::SmoothPixmapTransform);
                painter->setOpacity(m_strength * .48);
                painter->drawImage(target, wallpaper);
                painter->restore();
            }
        }
        painter->strokePath(outline, QPen(QColor(m_dark ? "#694f669f" : "#cffbffff")));
    }

Q_SIGNALS:
    void appearanceChanged();

private:
    bool m_dark = true;
    qreal m_strength = 0;
    qreal m_radius = 0;
};

class DesktopSettings : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool dark READ dark NOTIFY appearanceChanged)
    Q_PROPERTY(bool busy READ busy NOTIFY appearanceChanged)
    Q_PROPERTY(int glassStrength READ glassStrength NOTIFY glassStrengthChanged)
    Q_PROPERTY(bool wifiAvailable READ wifiAvailable NOTIFY wifiChanged)
    Q_PROPERTY(bool wifiHardwareEnabled READ wifiHardwareEnabled NOTIFY wifiChanged)
    Q_PROPERTY(bool wifiEnabled READ wifiEnabled NOTIFY wifiChanged)
    Q_PROPERTY(bool wifiScanning READ wifiScanning NOTIFY wifiChanged)
    Q_PROPERTY(QString wifiError MEMBER m_wifiError NOTIFY wifiChanged)
    Q_PROPERTY(QVariantList networks MEMBER m_networks NOTIFY wifiChanged)
    Q_PROPERTY(QVariantMap currentNetwork MEMBER m_currentNetwork NOTIFY wifiChanged)
    Q_PROPERTY(QString storageSummary READ storageSummary CONSTANT)
    Q_PROPERTY(double storageUsed READ storageUsed CONSTANT)
    Q_PROPERTY(QString releaseVersion READ releaseVersion CONSTANT)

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
        m_modules.insert(QStringLiteral("kcm_screenlocker"));
        m_modules.insert(QStringLiteral("kcm_firewall"));
        const auto dir = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation);
        const QSettings config(dir + QStringLiteral("/kdeglobals"), QSettings::IniFormat);
        const auto scheme = config.value(QStringLiteral("ColorScheme")).toString();
        m_dark = scheme == QStringLiteral("OneMidnight") || (scheme != QStringLiteral("OneSilver")
            && QGuiApplication::palette().color(QPalette::Window).lightness() < 128);
        connect(&m_apply, &QProcess::finished, this, [this](int rc, QProcess::ExitStatus status) {
            const bool success = status == QProcess::NormalExit && rc == 0;
            if (success) {
                m_dark = m_nextDark;
            }
            emit appearanceChanged();
            emit appearanceApplied(success);
        });
        auto *notifier = NetworkManager::notifier();
        connect(notifier, &NetworkManager::Notifier::wirelessEnabledChanged, this, &DesktopSettings::refreshWifi);
        connect(notifier, &NetworkManager::Notifier::wirelessHardwareEnabledChanged, this, &DesktopSettings::refreshWifi);
        refreshWifi();
        connect(&m_apply, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
            if (error == QProcess::FailedToStart) {
                emit appearanceChanged();
                emit appearanceApplied(false);
            }
        });
    }

    bool dark() const { return m_dark; }
    int glassStrength() const { return std::clamp(m_appearance.value(QStringLiteral("GlassStrength"), 0).toInt(), 0, 60); }

    Q_INVOKABLE void setGlassStrength(int strength)
    {
        const auto level = std::clamp(strength, 0, 60);
        if (level != glassStrength()) {
            m_appearance.setValue(QStringLiteral("GlassStrength"), level);
            emit glassStrengthChanged();
        }
    }
    bool busy() const { return m_apply.state() != QProcess::NotRunning; }
    bool wifiAvailable() const { return !m_radios.isEmpty(); }
    bool wifiHardwareEnabled() const { return NetworkManager::isWirelessHardwareEnabled(); }
    bool wifiEnabled() const { return NetworkManager::isWirelessEnabled(); }
    bool wifiScanning() const { return m_scans > 0; }

    QString releaseVersion() const
    {
        QFile release(QStringLiteral("/etc/oneos-plasma-release"));
        return release.open(QIODevice::ReadOnly) ? QString::fromUtf8(release.readAll()).trimmed() : QString();
    }

    QString storageSummary() const
    {
        const QLocale locale;
        const auto capacity = m_storage.bytesTotal();
        if (capacity <= 0 || m_storage.bytesAvailable() < 0) {
            return {};
        }
        return locale.formattedDataSize(capacity - m_storage.bytesAvailable(), 1, QLocale::DataSizeSIFormat)
            + QStringLiteral(" / ") + locale.formattedDataSize(capacity, 1, QLocale::DataSizeSIFormat);
    }

    double storageUsed() const
    {
        return m_storage.bytesTotal() > 0 && m_storage.bytesAvailable() >= 0
            ? std::clamp(1.0 - double(m_storage.bytesAvailable()) / double(m_storage.bytesTotal()), 0.0, 1.0) : 0.0;
    }

    Q_INVOKABLE void refreshWifi()
    {
        m_radios.clear();
        m_currentNetwork.clear();
        QHash<QString, QVariantMap> visible;
        for (const auto &device : NetworkManager::networkInterfaces()) {
            const auto radio = device.dynamicCast<NetworkManager::WirelessDevice>();
            if (!radio) {
                continue;
            }
            m_radios.append(radio);
            if (!wifiEnabled()) {
                continue;
            }
            if (const auto access = radio->activeAccessPoint(); access && !access->ssid().isEmpty()) {
                m_currentNetwork = {{QStringLiteral("name"), access->ssid()},
                                    {QStringLiteral("strength"), access->signalStrength()},
                                    {QStringLiteral("frequency"), access->frequency()}};
            }
            for (const auto &network : radio->networks()) {
                const auto access = network->referenceAccessPoint();
                const auto name = network->ssid();
                const auto strength = network->signalStrength();
                if (!access || name.isEmpty() || (visible.contains(name) && visible[name].value(QStringLiteral("strength")).toInt() >= strength)) {
                    continue;
                }
                visible.insert(name, {{QStringLiteral("name"), name}, {QStringLiteral("strength"), strength},
                    {QStringLiteral("secured"), access->capabilities().testFlag(NetworkManager::AccessPoint::Privacy)}});
            }
        }
        auto sorted = visible.values();
        std::sort(sorted.begin(), sorted.end(), [](const QVariantMap &a, const QVariantMap &b) {
            return a.value(QStringLiteral("strength")).toInt() > b.value(QStringLiteral("strength")).toInt();
        });
        m_networks.clear();
        for (const auto &network : sorted) {
            if (network.value(QStringLiteral("name")) != m_currentNetwork.value(QStringLiteral("name"))) {
                m_networks.append(network);
            }
        }
        emit wifiChanged();
    }

    Q_INVOKABLE void setWifiEnabled(bool enabled)
    {
        if (wifiAvailable() && wifiHardwareEnabled() && enabled != wifiEnabled()) {
            NetworkManager::setWirelessEnabled(enabled);
            QTimer::singleShot(350, this, &DesktopSettings::refreshWifi);
        }
    }

    Q_INVOKABLE void scanWifi()
    {
        if (wifiScanning() || !wifiAvailable() || !wifiHardwareEnabled() || !wifiEnabled()) {
            return;
        }
        m_wifiError.clear();
        m_scans = m_radios.size();
        const auto radios = m_radios;
        for (const auto &radio : radios) {
            auto *watcher = new QDBusPendingCallWatcher(radio->requestScan(), this);
            connect(watcher, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *request) {
                if (request->isError()) {
                    m_wifiError = request->error().message();
                }
                --m_scans;
                request->deleteLater();
                refreshWifi();
            });
        }
        emit wifiChanged();
    }

    Q_INVOKABLE void setWindowRadius(QQuickWindow *window, qreal radius)
    {
        if (radius <= 0) {
            window->setMask(QRegion());
            return;
        }
        QPainterPath outline;
        outline.addRoundedRect(QRectF(0, 0, window->width(), window->height()), radius, radius);
        window->setMask(QRegion(outline.toFillPolygon().toPolygon()));
    }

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

    Q_INVOKABLE bool openTool(const QString &tool)
    {
        static const QSet<QString> tools = {
            QStringLiteral("disks"), QStringLiteral("diagnostics"), QStringLiteral("search"),
            QStringLiteral("rollback"), QStringLiteral("repair-boot-menu"), QStringLiteral("graphics-once"),
            QStringLiteral("history"), QStringLiteral("workspaces"), QStringLiteral("tiles"),
            QStringLiteral("activity"), QStringLiteral("autostart"), QStringLiteral("phone"),
            QStringLiteral("games"), QStringLiteral("scan"), QStringLiteral("media"),
            QStringLiteral("lock"), QStringLiteral("energy"),
        };
        return tools.contains(tool) && QProcess::startDetached(QStringLiteral("/usr/bin/python3"),
            {QStringLiteral("/usr/lib/oneos/desktop_tools.py"), tool});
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
    void wifiChanged();
    void glassStrengthChanged();

private:
    QSettings m_appearance{QStringLiteral("One OS"), QStringLiteral("Appearance")};
    QSet<QString> m_modules;
    QProcess m_apply;
    QList<NetworkManager::WirelessDevice::Ptr> m_radios;
    QVariantList m_networks;
    QVariantMap m_currentNetwork;
    QString m_wifiError;
    QStorageInfo m_storage = QStorageInfo::root();
    int m_scans = 0;
    bool m_dark = true;
    bool m_nextDark = true;
};

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("One OS Settings"));
    app.setDesktopFileName(QStringLiteral("pearos-systemsettings"));
    QQuickStyle::setStyle(QStringLiteral("Basic"));
    qmlRegisterType<SettingsBackdrop>("OneOS.Settings", 1, 0, "SettingsBackdrop");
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
    engine.rootContext()->setContextProperty(QStringLiteral("requestedSection"), app.arguments().value(1));
    engine.rootContext()->setContextProperty(QStringLiteral("iconsDir"),
        QStringLiteral("file:///usr/share/icons/hicolor/256x256/apps/"));
    engine.rootContext()->setContextProperty(QStringLiteral("browserIconUrl"),
        QStringLiteral("file:///usr/share/pixmaps/com.ione.onebrowser.png"));
    engine.rootContext()->setContextProperty(QStringLiteral("wallpaperUrl"), QUrl::fromLocalFile(wallpaperPath));
    engine.rootContext()->setContextProperty(QStringLiteral("useTransparentCorners"),
        app.platformName().startsWith(QStringLiteral("wayland")));
    engine.load(QUrl::fromLocalFile(directory + QStringLiteral("Main.qml")));
    if (engine.rootObjects().isEmpty()) {
        return 1;
    }
    return app.exec();
}

#include "main.moc"
