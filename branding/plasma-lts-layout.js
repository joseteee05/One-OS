// Use Plasma's native app launcher, task manager, and hardware controls.
const wallpaper = 'file:///usr/share/wallpapers/OneOS/contents/images/3840x2160.svg';
for (const desktop of desktops()) {
    desktop.wallpaperPlugin = 'org.kde.image';
    desktop.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];
    desktop.writeConfig('Image', wallpaper);
}

const statusBar = new Panel();
statusBar.location = 'top';
statusBar.height = 34;
statusBar.lengthMode = 'fill';
statusBar.opacity = 'adaptive';
const launcher = statusBar.addWidget('org.kde.plasma.kickoff');
launcher.currentConfigGroup = ['General'];
launcher.writeConfig('icon', 'oneos-logo');
statusBar.addWidget('org.kde.plasma.appmenu');
statusBar.addWidget('org.kde.plasma.panelspacer');
statusBar.addWidget('org.kde.plasma.systemtray');
const clock = statusBar.addWidget('org.kde.plasma.digitalclock');
clock.currentConfigGroup = ['Appearance'];
clock.writeConfig('showDate', false);

const dock = new Panel();
dock.location = 'bottom';
dock.alignment = 'center';
dock.height = 58;
dock.lengthMode = 'fit';
dock.floating = true;
dock.opacity = 'adaptive';
dock.hiding = 'dodgewindows';
const tasks = dock.addWidget('org.kde.plasma.icontasks');
tasks.currentConfigGroup = ['General'];
tasks.writeConfig('fill', false);
tasks.writeConfig('launchers', [
    'applications:org.kde.dolphin.desktop',
    'applications:com.ione.onebrowser.desktop',
    'applications:systemsettings.desktop',
    'applications:org.kde.discover.desktop',
    'applications:org.kde.kate.desktop',
    'applications:org.kde.konsole.desktop',
    'applications:org.kde.kdeconnect.app.desktop'
]);
dock.addWidget('org.kde.plasma.trash');
