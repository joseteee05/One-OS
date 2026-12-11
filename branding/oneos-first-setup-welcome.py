"""One OS first-run welcome screens with GTK widgets and project artwork."""

from gi.repository import Gtk

from ..background import Background


class WelcomeScreen:
    def __init__(self, app, next_page, greeting, message):
        self.app = app
        self.next_page = next_page
        self.widget = Background(sharp=True)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        panel.add_css_class("oneos-setup-welcome")
        panel.set_halign(Gtk.Align.CENTER)
        panel.set_valign(Gtk.Align.CENTER)

        logo = Gtk.Image.new_from_icon_name("oneos-logo")
        logo.set_pixel_size(104)
        panel.append(logo)

        self.title = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        self.title.add_css_class("oneos-welcome-title")
        panel.append(self.title)
        self.subtitle = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        self.subtitle.set_max_width_chars(42)
        self.subtitle.add_css_class("oneos-welcome-subtitle")
        panel.append(self.subtitle)

        self.forward = Gtk.Button()
        self.forward.add_css_class("nav-button")
        self.forward.set_halign(Gtk.Align.CENTER)
        self.forward.set_margin_top(9)
        self.forward.connect("clicked", lambda _button: app.go_to(self.next_page))
        panel.append(self.forward)
        self.widget.add_overlay(panel)
        self.greeting = greeting
        self.message = message

    def on_show(self):
        self.title.set_label(self.app.t(*self.greeting))
        self.subtitle.set_label(self.app.t(*self.message))
        self.forward.set_label(self.app.t("oneosSetup.continue", "Continue"))


class HelloPage(WelcomeScreen):
    def __init__(self, app):
        super().__init__(app, "country", ("oneosSetup.welcome", "Welcome to One OS"),
                         ("oneosSetup.startDescription", "Set up your computer in a few steps."))


class WelcomePage(WelcomeScreen):
    def __init__(self, app):
        super().__init__(app, "finish", ("oneosSetup.welcome", "Welcome to One OS"),
                         ("oneosSetup.finishDescription", "Your account is ready. Finish setting up your desktop."))
