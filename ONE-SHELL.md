# One Shell

One Shell is a native Qt 6 desktop session on X11 with Openbox. The Debian base and KDE recovery session are preserved.

The Silver Glass desktop follows the supplied desktop reference with a 31-pixel top bar, a floating Dock and separate cards for the greeting, clock, calendar, resource use and media. Cards sample a softened version of the desktop wallpaper. Shaped X11 windows keep their rounded silhouette in a software-rendered session. Welcome, One Files and One Launcher share the Silver Glass palette and use rounded Qt windows with native system move, maximize, minimize and close controls. One Settings persists the light, dark or time-based appearance, accent, wallpaper and accessibility preferences. One Shell applies those settings to the desktop while it is running. The Display page previews modes on active X11 outputs for the current session and restores the previous mode after 15 seconds without confirmation.

- The Dock launches installed applications and enlarges their icons on hover. Its indicators track windows opened by processes launched from One Shell.
- The system card reads Linux CPU, memory and home filesystem usage. Media uses MPRIS over D-Bus.
- One Launcher lists visible XDG desktop entries and groups them by declared categories. One Search uses the same catalog, supports arrow keys and Enter, and evaluates basic arithmetic. Search also opens settings sections and performs local storage-unit conversions. File matching covers the top level of the home directory.
- One Files has directory history, path navigation, current-folder filtering, grid and list views, a list of recently opened files, and an information panel with image previews and file metadata. Its file menu supports rename, copy, cut, paste and move to Trash.
- One Shell can receive and dismiss session notifications over the freedesktop D-Bus interface. The Window overview lists real Openbox windows and desktops and can snap a selected window left or right.
- The ISO overlay deploys Silver Glass artwork for the SDDM sign-in theme and styling for the Calamares wizard. SDDM handles PAM authentication and Calamares handles the actual disks and partition layout.

The preflight starts a real Openbox session, takes a desktop capture, clicks four Dock tiles to open Settings, Welcome, Files and Launcher and takes a workspace capture. CI runs it at 1672 × 941 in light mode and 1280 × 720 in dark mode. The component test also launches a real XDG entry and checks file creation, navigation and filtering in a temporary home.

Desktop surfaces sample the wallpaper; compositor blur and live refraction behind application windows remain pending. The current shell places its panels on the primary display. The reference's cloud panels, full native application suite, secure lock redesign and complete widget configuration remain pending. Live boot and a reboot from an installed disk are separate validation milestones.

## Captures

- [Light · 1672 × 941](docs/screenshots/one-shell-light.png)
- [Dark · 1280 × 720](docs/screenshots/one-shell-dark.png)

Both captures are from the X11/Openbox preflight on an isolated test session. Its Launcher lists applications available on the test host.

### Additional interface references

- [Personalization](docs/screenshots/one-settings.png)
- [Files inspector](docs/screenshots/one-files-inspector.png)
- [Search](docs/screenshots/one-search.png)
- [Control Center in dark mode](docs/screenshots/one-control-center.png)
- [Sign-in in SDDM test mode](docs/screenshots/one-sign-in.png)

The application captures use an isolated X11 test session. Settings and device status reflect what is available there. The SDDM capture demonstrates the theme with the test host's available session. The browser continues to use the installed Firefox or Chromium interface, and the installer uses Calamares with Silver Glass styling.
