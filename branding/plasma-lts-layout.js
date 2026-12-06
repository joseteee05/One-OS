// Use Plasma's native app launcher, task manager, and hardware controls.
const wallpaper = 'file:///usr/share/wallpapers/OneOS/contents/images/3840x2160.svg';
for (const desktop of desktops()) {
    desktop.wallpaperPlugin = 'org.kde.image';
    desktop.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];
    desktop.writeConfig('Image', wallpaper);
}

const panel = new Panel;
panel.location = 'bottom';
panel.height = 56;
panel.lengthMode = 'fill';
panel.floating = true;
const launcher = panel.addWidget('org.kde.plasma.kickoff');
launcher.currentConfigGroup = ['General'];
launcher.writeConfig('icon', 'oneos-logo');
panel.addWidget('org.kde.plasma.panelspacer');

const tasks = panel.addWidget('org.kde.plasma.icontasks');
tasks.currentConfigGroup = ['General'];
tasks.writeConfig('fill', false);
tasks.writeConfig('launchers', [
    'applications:org.kde.dolphin.desktop',
    'applications:com.ione.onebrowser.desktop',
    'applications:systemsettings.desktop',
    'applications:org.kde.discover.desktop',
    'applications:org.kde.kate.desktop',
    'applications:org.kde.konsole.desktop'
]);

panel.addWidget('org.kde.plasma.panelspacer');
panel.addWidget('org.kde.plasma.systemtray');
panel.addWidget('org.kde.plasma.digitalclock');
