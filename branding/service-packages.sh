#!/bin/bash
# Components shared by the ISO and the installer for existing systems.
oneos_printing_packages=(cups cups-ipp-utils cups-filters system-config-printer)
oneos_link_packages=(kdeconnect uxplay avahi-daemon gstreamer1.0-libav gstreamer1.0-plugins-good)
oneos_airplay_packages=(
  pipewire/trixie-backports pipewire-bin/trixie-backports pipewire-pulse/trixie-backports
  pipewire-alsa/trixie-backports libpipewire-0.3-modules/trixie-backports
  libspa-0.2-bluetooth/trixie-backports
)
