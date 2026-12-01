// One UI Silver Glass — Plasma 6 native layout.
var wallpaper = "file:///usr/share/wallpapers/OneOS/contents/images/3840x2160.svg";
for (var d of desktops()) {
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", wallpaper);
}
function widget(panel,id){try{return panel.addWidget(id);}catch(e){print("One UI: "+id+" "+e);return null;}}
var top = new Panel;
top.location = "top";
top.height = 36;
top.lengthMode = "fill";
top.floating = true;
var menu = widget(top,"org.kde.plasma.kickoff");
if(menu){menu.currentConfigGroup=["General"];menu.writeConfig("icon","oneos");}
widget(top,"org.kde.plasma.appmenu");
widget(top,"org.kde.plasma.panelspacer");
widget(top,"org.kde.plasma.systemtray");
widget(top,"org.kde.plasma.digitalclock");
var dock = new Panel;
dock.location = "bottom";
dock.height = 72;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.hiding = "dodgewindows";
widget(dock,"org.kde.plasma.kicker");
var tasks = widget(dock,"org.kde.plasma.icontasks");
if(tasks){tasks.currentConfigGroup=["General"];tasks.writeConfig("launchers",["applications:one-ui-dashboard.desktop", "applications:one-ui-files.desktop", "applications:one-ui-search.desktop","applications:one-browser.desktop","applications:one-notes.desktop","applications:one-calendar.desktop","applications:one-store.desktop","applications:one-about.desktop","applications:one-ui-settings.desktop", "applications:one-ui-controls.desktop","applications:org.kde.konsole.desktop"]);}
widget(dock,"org.kde.plasma.trash");
