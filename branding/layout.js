// One UI: native KDE Plasma widgets, no HTML desktop.
var wallpaper = "file:///usr/share/wallpapers/OneOS/contents/images/3840x2160.svg";
for (var d of desktops()) {
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", wallpaper);
}
var top = new Panel;
top.location = "top";
top.height = 34;
top.lengthMode = "fill";
var menu = top.addWidget("org.kde.plasma.kickoff");
menu.currentConfigGroup = ["General"];
menu.writeConfig("icon", "oneos");
top.addWidget("org.kde.plasma.appmenu");
top.addWidget("org.kde.plasma.panelspacer");
top.addWidget("org.kde.plasma.systemtray");
top.addWidget("org.kde.plasma.digitalclock");
var dock = new Panel;
dock.location = "bottom";
dock.height = 58;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.hiding = "dodgewindows";
var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", ["applications:one-files.desktop", "applications:one-browser.desktop", "applications:one-settings.desktop", "applications:one-store.desktop", "applications:org.kde.konsole.desktop"]);
dock.addWidget("org.kde.plasma.trash");
