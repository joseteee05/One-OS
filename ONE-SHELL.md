# One Shell

One Shell is a native Qt 6 desktop session on X11 with Openbox. The Debian base and KDE recovery session are preserved.

The Silver Glass desktop follows the supplied desktop reference with a 31-pixel top bar, a floating Dock and separate cards for the greeting, clock, calendar, resource use and media. Cards sample a softened version of the desktop wallpaper. Shaped X11 windows keep their rounded silhouette in a software-rendered session. Welcome, One Files and One Launcher share the Silver Glass palette and use rounded Qt windows with native system move, maximize, minimize and close controls. The theme button on the bar saves the light or dark preference for the shell and newly opened One UI windows.

- The Dock launches installed applications and enlarges their icons on hover. Its indicators track windows opened by processes launched from One Shell.
- The system card reads Linux CPU, memory and home filesystem usage. Media uses MPRIS over D-Bus. Weather displays the configuration state.
- One Launcher lists visible XDG desktop entries and groups them by declared categories. One Search uses the same catalog, supports arrow keys and Enter, and evaluates basic arithmetic. File matching in One Search covers the top level of the home directory.
- One Files uses the system filesystem model, with directory history, path navigation, current-folder filtering, grid and list views, folder creation and a list of files opened in One Files.

The preflight starts a real Openbox session, takes a desktop capture, clicks three Dock tiles to open native applications and takes a workspace capture. CI runs it at 1672 × 941 in light mode and 1280 × 720 in dark mode. The component test also launches a real XDG entry and checks file creation, navigation and filtering in a temporary home.

Desktop surfaces sample the wallpaper; compositor blur and live refraction behind application windows remain pending. The current shell places its panels on the primary display. The reference's cloud panels, full native application suite, secure lock redesign and complete widget configuration remain pending. Live boot and a reboot from an installed disk are separate validation milestones.

## Captures

- [Light · 1672 × 941](docs/screenshots/one-shell-light.png)
- [Dark · 1280 × 720](docs/screenshots/one-shell-dark.png)

Both captures are from the X11/Openbox preflight on an isolated test session. Its Launcher lists applications available on the test host.
