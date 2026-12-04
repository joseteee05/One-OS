// First login in the One OS Plasma preview. Use the Pear desktop widgets on the current screen.
for (const existing of panels()) existing.remove();

const top = new Panel;
top.location = "top";
top.height = 36;
top.lengthMode = "fill";
top.floating = false;
top.hiding = "none";
top.addWidget("xyz.pearos.pearmenu");
top.addWidget("PearAppTitle");
top.addWidget("org.kde.plasma.appmenu");
top.addWidget("org.kde.plasma.panelspacer");
top.addWidget("org.kde.plasma.systemtray");
top.addWidget("org.kde.plasma.digitalclock");

const dock = new Panel;
dock.location = "bottom";
dock.height = 72;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.hiding = "none";
const tasks = dock.addWidget("PearDock");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:com.ione.onebrowser.desktop",
    "applications:one-ui-notes.desktop",
    "applications:one-ui-calendar.desktop",
    "applications:one-ui-store.desktop",
    "applications:one-ui-settings.desktop",
    "applications:org.kde.konsole.desktop"
]);
