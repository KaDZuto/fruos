#!/usr/bin/env python3
import os, shutil, subprocess, textwrap, json, gzip
from pathlib import Path

ROOT = Path('/home/alexius/Projects/fruos/fruitiger-os')
CFG = ROOT/'config'
CHROOT = CFG/'includes.chroot'
ASSETS = ROOT/'assets'
WORK = Path('/home/alexius/Projects/fruos/work')
INSPECT = WORK/'inspect'

def mk(p):
    p = Path(p)
    p.mkdir(parents=True, exist_ok=True)
    return p

def write(path, content, mode=0o644, exe=False):
    path = Path(path)
    mk(path.parent)
    path.write_text(content, encoding='utf-8')
    if exe:
        path.chmod(0o755)
    else:
        path.chmod(mode)

def copytree(src, dst):
    src, dst = Path(src), Path(dst)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

def copyfile(src, dst):
    src, dst = Path(src), Path(dst)
    mk(dst.parent)
    shutil.copy2(src, dst)

BRAND='Fruitiger OS'
VER='1.0'
CODENAME='Aero Edition'
FULL=f'{BRAND} {VER} {CODENAME}'
ID='fruitiger'
HOST='fruitiger-os'
USER='fruitiger'
HOME=f'/home/{USER}'

# ---------- auto/config ----------
def gen_auto_config():
    p = ROOT/'auto/config'
    mk(p.parent)
    p.write_text(textwrap.dedent(f"""\
    #!/bin/sh
    set -e
    lb config noauto \\
      --mode debian \\
      --system live \\
      --interactive false \\
      --architecture amd64 \\
      --distribution trixie \\
      --archive-areas "main contrib non-free non-free-firmware" \\
      --mirror-bootstrap http://mirror.yandex.ru/debian \\
      --parent-mirror-bootstrap http://mirror.yandex.ru/debian \\
      --mirror-chroot http://mirror.yandex.ru/debian \\
      --parent-mirror-chroot http://mirror.yandex.ru/debian \\
      --mirror-binary http://mirror.yandex.ru/debian \\
      --parent-mirror-binary http://mirror.yandex.ru/debian \\
      --mirror-chroot-security http://security.debian.org/ \\
      --parent-mirror-chroot-security http://security.debian.org/ \\
      --mirror-binary-security http://security.debian.org/ \\
      --parent-mirror-binary-security http://security.debian.org/ \\
      --security false \\
      --updates false \\
      --backports false \\
      --apt-recommends false \\
      --apt-indices false \\
      --linux-flavours amd64 \\
      --linux-packages linux-image \\
      --initramfs live-boot \\
      --bootappend-live "boot=live components quiet splash username={USER} noautologin hostname={HOST} locales=en_US.UTF-8,ru_RU.UTF-8 keyboard-layouts=us,ru" \\
      --bootloaders "syslinux,grub-efi" \\
      --binary-images iso-hybrid \\
      --image-name "Fruitiger-OS-1.0-Aero-amd64" \\
      --iso-application "{FULL}" \\
      --iso-preparer "{BRAND} live-build" \\
      --iso-publisher "{BRAND} project" \\
      --iso-volume "FRUITIGER_OS_1_0" \\
      --checksums sha256 \\
      --zsync false \\
      --memtest none \\
      --win32-loader false \\
      --debian-installer none \\
      --firmware-chroot true \\
      --firmware-binary true \\
      --chroot-filesystem squashfs \\
      --chroot-squashfs-compression-type xz \\
      --uefi-secure-boot disable \\
      --initsystem systemd \\
      "${{@}}"
    """), encoding='utf-8')
    p.chmod(0o755)

# ---------- package lists ----------
def gen_package_lists():
    pkgs = """# Fruitiger OS 1.0 Aero Edition package list
# Live
live-boot
live-config
live-config-systemd
live-tools
user-setup
sudo
# Base system
systemd
systemd-sysv
dbus
dbus-x11
dbus-user-session
policykit-1
polkitd
pkexec
udev
udisks2
upower
accountsservice
network-manager
network-manager-gnome
wpasupplicant
wireless-tools
iw
bluez
bluetooth
ca-certificates
curl
wget
locales
locales-all
keyboard-configuration
console-setup
xz-utils
bzip2
unzip
zip
p7zip-full
rsync
bash-completion
less
nano
htop
fastfetch
file
pciutils
usbutils
lshw
gdisk
parted
dosfstools
ntfs-3g
exfatprogs
btrfs-progs
xfsprogs
lvm2
cryptsetup
efibootmgr
os-prober
# Firmware / microcode
firmware-linux-free
firmware-misc-nonfree
firmware-iwlwifi
firmware-realtek
firmware-atheros
firmware-sof-signed
intel-microcode
amd64-microcode
# X11 / graphics
xserver-xorg
xserver-xorg-core
xserver-xorg-video-all
xserver-xorg-video-intel
xserver-xorg-video-amdgpu
xserver-xorg-video-ati
xserver-xorg-video-nouveau
xserver-xorg-video-qxl
xserver-xorg-video-vmware
xserver-xorg-video-vesa
xserver-xorg-video-fbdev
xserver-xorg-input-all
xserver-xorg-input-libinput
xinit
x11-xserver-utils
x11-xkb-utils
x11-utils
xdg-utils
xdg-user-dirs
xdg-user-dirs-gtk
mesa-utils
libgl1-mesa-dri
libegl1
libgles2
libglx-mesa0
va-driver-all
vdpau-driver-all
mesa-vulkan-drivers
# KDE Plasma 6
plasma-desktop
plasma-workspace
plasma-workspace-wayland
kwin-x11
kwin-wayland
kwin-common
kwin-addons
sddm
sddm-theme-debian-breeze
plasma-pa
plasma-nm
bluedevil
powerdevil
polkit-kde-agent-1
kscreen
kde-config-screenlocker
kde-config-sddm
kde-config-gtk-style
systemsettings
plasma-systemmonitor
plasma-discover
plasma-discover-backend-fwupd
plasma-widgets-addons
kdeplasma-addons-data
kio-extras
kio-admin
kde-cli-tools
kdialog
keditbookmarks
ffmpegthumbs
ark
dolphin
konsole
kate
gwenview
okular
kcalc
kde-spectacle
plasma-browser-integration
xdg-desktop-portal
xdg-desktop-portal-kde
xwayland
# Theming
qt-style-kvantum
qt-style-kvantum-themes
kde-style-breeze
breeze-gtk-theme
breeze-icon-theme
breeze-cursor-theme
papirus-icon-theme
adwaita-icon-theme
hicolor-icon-theme
fonts-open-sans
fonts-noto-core
fonts-noto-color-emoji
fonts-dejavu-core
fonts-liberation2
# Audio
pipewire
pipewire-pulse
pipewire-alsa
pipewire-jack
wireplumber
libspa-0.2-bluetooth
alsa-utils
pavucontrol-qt
libcanberra0
libcanberra-gtk3-module
sound-theme-freedesktop
gstreamer1.0-pipewire
gstreamer1.0-plugins-base
gstreamer1.0-plugins-good
gstreamer1.0-libav
# Apps
firefox-esr
firefox-esr-l10n-ru
vlc
mpv
# Plymouth/boot
plymouth
plymouth-label
grub-common
grub2-common
grub-pc-bin
grub-efi-amd64-bin
# Installer
calamares
calamares-settings-debian
# Utilities
imagemagick
qml6-module-qtquick-controls
qml6-module-qtquick-layouts
qml6-module-qtquick-window
qml6-module-qtquick-templates
qml6-module-qtquick-dialogs
qml6-module-qtquick-shapes
qml6-module-qt5compat-graphicaleffects
"""
    # remove accidental problematic entries
    cleaned = []
    seen = set()
    for line in pkgs.splitlines():
        s=line.strip()
        if not s or s.startswith('#'):
            cleaned.append(line); continue
        # drop packages we know don't exist or we don't want
        if s in {'policykit-1','plasma-workspace-wayland','calamares-settings-debian','sddm-theme-debian-breeze','pipewire-jack','gstreamer1.0-pulseaudio','plasma-discover-backend-fwupd'}:
            continue
        if s not in seen:
            seen.add(s); cleaned.append(s)
    # add packages we want explicitly
    for extra in ['fonts-noto-ui-core','fonts-cantarell','plasma-workspace-wallpapers','qml6-module-qtqml-workerscript','qml6-module-qtquick-effects','gvfs','gvfs-backends','kio-fuse','ffmpegthumbnailer','file-roller?']:
        pass
    write(CFG/'package-lists/fruitiger.list.chroot', '\n'.join(cleaned) + '\n')

# ---------- os-release / branding ----------
def gen_os_release():
    osr = f"""PRETTY_NAME="{FULL}"
NAME="{BRAND}"
VERSION_ID="{VER}"
VERSION="{VER} ({CODENAME})"
VERSION_CODENAME=trixie
ID={ID}
ID_LIKE=debian
HOME_URL="https://fruitiger-os.local"
SUPPORT_URL="https://fruitiger-os.local/support"
BUG_REPORT_URL="https://fruitiger-os.local/issues"
LOGO=fruitiger-os-logo
"""
    write(CHROOT/'usr/lib/os-release', osr)
    mk(CHROOT/'etc')
    # /etc/os-release will be symlink in hook; also place a copy
    write(CHROOT/'etc/os-release', osr)
    write(CHROOT/'etc/lsb-release', f'DISTRIB_ID={ID}\nDISTRIB_RELEASE={VER}\nDISTRIB_CODENAME={CODENAME}\nDISTRIB_DESCRIPTION="{FULL}"\n')
    write(CHROOT/'etc/hostname', HOST + '\n')
    write(CHROOT/'etc/hosts', f"""127.0.0.1	localhost
127.0.1.1	{HOST}

# The following lines are desirable for IPv6 capable hosts
::1     localhost ip6-localhost ip6-loopback
ff02::1 ip6-allnodes
ff02::2 ip6-allrouters
""")
    write(CHROOT/'etc/issue', f'{FULL} \\n \\l\n\n')
    write(CHROOT/'etc/issue.net', f'{FULL}\n')
    write(CHROOT/'etc/motd', f'Welcome to {FULL}.\n\n')
    write(CHROOT/'etc/fruitiger-release', f'{FULL}\n')
    # default locale
    mk(CHROOT/'etc/default')
    write(CHROOT/'etc/default/locale', 'LANG=en_US.UTF-8\nLC_ALL=\n')
    write(CHROOT/'etc/locale.gen', 'en_US.UTF-8 UTF-8\nru_RU.UTF-8 UTF-8\n')
    # keyboard
    write(CHROOT/'etc/default/keyboard', """XKBMODEL="pc105"
XKBLAYOUT="us,ru"
XKBVARIANT=","
XKBOPTIONS="grp:alt_shift_toggle"
BACKSPACE="guess"
""")
    # GRUB defaults
    write(CHROOT/'etc/default/grub', r"""GRUB_DEFAULT=0
GRUB_TIMEOUT=5
GRUB_DISTRIBUTOR="Fruitiger OS"
GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"
GRUB_CMDLINE_LINUX=""
GRUB_THEME="/usr/share/grub/themes/fruitiger/theme.txt"
GRUB_GFXMODE=1920x1080,1280x1024,1024x768,auto
GRUB_GFXPAYLOAD_LINUX=keep
GRUB_TERMINAL_OUTPUT=gfxterm
GRUB_DISABLE_OS_PROBER=false
""")
    # initramfs plymouth
    write(CHROOT/'etc/initramfs-tools/conf.d/fruitiger-splash.conf', 'FRAMEBUFFER=y\n')

# ---------- SDDM ----------
def gen_sddm():
    write(CHROOT/'etc/sddm.conf.d/00-fruitiger.conf', """[Theme]
Current=FruitigerAero

[General]
DisplayServer=x11
Numlock=on

[Users]
DefaultPath=/usr/local/bin:/usr/bin:/bin:/usr/local/games:/usr/games
MinimumUid=1000
MaximumUid=60000
RememberLastUser=true
RememberLastSession=true
""")
    mk(CHROOT/'var/lib/sddm')
    write(CHROOT/'var/lib/sddm/state.conf', """[Last]
Session=/usr/share/xsessions/plasmax11.desktop
User=fruitiger
""")

    theme = CHROOT/'usr/share/sddm/themes/FruitigerAero'
    mk(theme)
    write(theme/'metadata.desktop', f"""[SddmGreeterTheme]
Name=Fruitiger Aero
Description={FULL} login theme
Author={BRAND}
Copyright=(c) 2026 {BRAND}
License=CC-BY-SA-4.0
Type=sddm-theme
Version=1.0
Website=https://fruitiger-os.local
Screenshot=preview.png
MainScript=Main.qml
ConfigFile=theme.conf
TranslationsDirectory=translations
Theme-Id=FruitigerAero
Theme-API=2.0
QtVersion=6
""")
    write(theme/'theme.conf', """[General]
type=image
color=#4db7ff
fontSize=10
background=assets/background.jpg
logo=assets/logo.png
showlogo=shown
showClock=true
needsFullUserModel=false
""")
    # QML theme - self-contained QtQuick 2.15, no KDE private imports
    write(theme/'Main.qml', r'''import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#0f5ea8"
    property string notificationMessage: ""
    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0

    Image {
        id: bg
        anchors.fill: parent
        source: Qt.resolvedUrl(config.background || "assets/background.jpg")
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: true
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#22003366" }
            GradientStop { position: 0.45; color: "#00000000" }
            GradientStop { position: 1.0; color: "#551a4f7a" }
        }
    }
    // floating bokeh
    Repeater {
        model: 8
        Rectangle {
            width: 120 + index*35; height: width; radius: width/2
            x: (index*230 + 60) % (root.width - width)
            y: (index*90 + 30) % (root.height - 220)
            color: index % 2 == 0 ? "#22ffffff" : "#18b7f4ff"
            border.color: "#33ffffff"; border.width: 1
            opacity: 0.35
        }
    }

    // clock
    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        anchors.topMargin: root.height * 0.09
        spacing: 4
        Text {
            id: clockTime
            anchors.horizontalCenter: parent.horizontalCenter
            color: "white"
            font.pixelSize: 64
            font.weight: Font.Light
            text: Qt.formatTime(new Date(), "HH:mm")
            layer.enabled: true
        }
        Text {
            id: clockDate
            anchors.horizontalCenter: parent.horizontalCenter
            color: "#e8f7ff"
            font.pixelSize: 18
            text: Qt.formatDate(new Date(), "dddd, d MMMM yyyy")
        }
        Timer { interval: 1000; running: true; repeat: true; onTriggered: { clockTime.text = Qt.formatTime(new Date(), "HH:mm"); clockDate.text = Qt.formatDate(new Date(), "dddd, d MMMM yyyy") } }
    }

    // center glass panel
    Rectangle {
        id: panel
        width: Math.min(520, root.width - 80)
        height: col.implicitHeight + 48
        radius: 18
        anchors.centerIn: parent
        anchors.verticalCenterOffset: 30
        color: "#55f4fbff"
        border.color: "#99e9fbff"
        border.width: 1
        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            radius: 17
            color: "transparent"
            border.color: "#55ffffff"
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            height: parent.height * 0.45
            radius: 18
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#88ffffff" }
                GradientStop { position: 1.0; color: "#00ffffff" }
            }
        }

        ColumnLayout {
            id: col
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            anchors.margins: 24
            spacing: 14

            Image {
                Layout.alignment: Qt.AlignHCenter
                source: Qt.resolvedUrl(config.logo || "assets/logo.png")
                sourceSize.width: 96; sourceSize.height: 96
                width: 96; height: 96
                fillMode: Image.PreserveAspectFit
                smooth: true
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "Fruitiger OS"
                color: "#0c3e63"
                font.pixelSize: 30
                font.weight: Font.DemiBold
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "1.0 Aero Edition"
                color: "#2e6f96"
                font.pixelSize: 14
            }

            // user avatar/name
            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 12
                Rectangle {
                    width: 64; height: 64; radius: 32
                    color: "#ddeff8"
                    border.color: "#a8d5ef"; border.width: 2
                    clip: true
                    Image {
                        anchors.fill: parent; anchors.margins: 2
                        source: "/usr/share/sddm/faces/" + (userModel.lastUser || "fruitiger") + ".face.icon"
                        fillMode: Image.PreserveAspectCrop
                        smooth: true
                        visible: status === Image.Ready
                    }
                    Text {
                        anchors.centerIn: parent
                        text: (userName.currentText || "F").charAt(0).toUpperCase()
                        color: "#4b86ad"; font.pixelSize: 28; font.weight: Font.DemiBold
                        visible: !avatarImg.visible
                    }
                    Image { id: avatarImg; visible: false }
                }
                ColumnLayout {
                    spacing: 2
                    ComboBox {
                        id: userName
                        Layout.preferredWidth: 260
                        model: userModel
                        textRole: "name"
                        currentIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
                        editable: true
                        font.pixelSize: 16
                        onAccepted: passwordField.forceActiveFocus()
                    }
                    Text { text: "Local account"; color: "#4e7894"; font.pixelSize: 12 }
                }
            }

            TextField {
                id: passwordField
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 340
                placeholderText: "Password"
                echoMode: TextInput.Password
                font.pixelSize: 14
                leftPadding: 14; rightPadding: 14; topPadding: 10; bottomPadding: 10
                background: Rectangle {
                    radius: 10
                    color: "#f4fbff"
                    border.color: passwordField.activeFocus ? "#66b7f0" : "#a9d4ea"
                    border.width: 1
                }
                Keys.onReturnPressed: login()
                Keys.onEnterPressed: login()
            }

            Text {
                id: errorText
                Layout.alignment: Qt.AlignHCenter
                text: notificationMessage
                color: "#b03030"
                font.pixelSize: 12
                visible: text.length > 0
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 10
                Button {
                    id: loginButton
                    text: "Sign in"
                    Layout.preferredWidth: 160
                    Layout.preferredHeight: 40
                    onClicked: login()
                    contentItem: Text { text: loginButton.text; color: "white"; font.pixelSize: 15; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    background: Rectangle {
                        radius: 10
                        gradient: Gradient {
                            GradientStop { position: 0.0; color: loginButton.down ? "#4fa3df" : "#8ad0ff" }
                            GradientStop { position: 0.5; color: loginButton.down ? "#2e84c7" : "#57b0ea" }
                            GradientStop { position: 1.0; color: loginButton.down ? "#1f6cae" : "#3a96d4" }
                        }
                        border.color: "#6ea9d2"; border.width: 1
                    }
                }
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 8
                Text { text: "Session:"; color: "#2d6488"; font.pixelSize: 12 }
                ComboBox {
                    id: sessionBox
                    model: sessionModel
                    textRole: "name"
                    currentIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
                    Layout.preferredWidth: 220
                    onCurrentIndexChanged: root.sessionIndex = currentIndex
                }
            }
        }
    }

    // bottom bar
    Rectangle {
        anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
        height: 54
        color: "#334d6f8d"
        border.color: "#44ffffff"
        Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; height: 1; color: "#77ffffff" }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 20
            Text { text: "Fruitiger OS 1.0 Aero Edition"; color: "#eef9ff"; font.pixelSize: 13 }
            Item { Layout.fillWidth: true }
            // keyboard layout indicator
            Text {
                id: kbdLabel
                text: keyboard.layouts && keyboard.layouts.length > 0 ? (keyboard.layouts[keyboard.currentLayout].shortName || keyboard.layouts[keyboard.currentLayout].longName || "") : ""
                color: "#eef9ff"; font.pixelSize: 12
                visible: text.length > 0
                MouseArea { anchors.fill: parent; onClicked: keyboard.currentLayout = (keyboard.currentLayout + 1) % keyboard.layouts.length }
            }
            ToolButton {
                text: "Suspend"; visible: sddm.canSuspend
                onClicked: sddm.suspend()
                contentItem: Text { text: parent.text; color: "#eef9ff"; font.pixelSize: 12 }
            }
            ToolButton {
                text: "Restart"; visible: sddm.canReboot
                onClicked: sddm.reboot()
                contentItem: Text { text: parent.text; color: "#eef9ff"; font.pixelSize: 12 }
            }
            ToolButton {
                text: "Shut Down"; visible: sddm.canPowerOff
                onClicked: sddm.powerOff()
                contentItem: Text { text: parent.text; color: "#eef9ff"; font.pixelSize: 12 }
            }
        }
    }

    function login() {
        notificationMessage = ""
        var user = userName.editText !== undefined && userName.editText.length > 0 ? userName.editText : userName.currentText
        sddm.login(user, passwordField.text, sessionBox.currentIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            notificationMessage = "Incorrect password. Please try again."
            passwordField.text = ""
            passwordField.forceActiveFocus()
        }
        function onLoginSucceeded() {
        }
    }

    Component.onCompleted: {
        passwordField.forceActiveFocus()
    }
}
''')
    # preview.png - reuse branding background scaled
    src = CHROOT/'usr/share/sddm/themes/FruitigerAero/assets/background.jpg'
    prev = theme/'preview.png'
    if src.exists():
        subprocess.run(['python3','-c', f"""
from PIL import Image
im=Image.open('{src}').convert('RGB').resize((1200,675), Image.LANCZOS)
im.save('{prev}', optimize=True)
"""], check=False)


# ---------- Plymouth ----------
def gen_plymouth():
    theme = CHROOT/'usr/share/plymouth/themes/fruitiger-aero'
    mk(theme)
    write(theme/'fruitiger-aero.plymouth', """[Plymouth Theme]
Name=Fruitiger Aero
Description=Fruitiger OS 1.0 Aero Edition boot splash
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/fruitiger-aero
ScriptFile=/usr/share/plymouth/themes/fruitiger-aero/fruitiger-aero.script
""")
    # Script: background + logo + progress bar + subtle pulse + message
    write(theme/'fruitiger-aero.script', r'''
# Fruitiger Aero Plymouth script

Window.SetBackgroundTopColor(0.04, 0.30, 0.62);
Window.SetBackgroundBottomColor(0.45, 0.79, 0.98);

bg_image = Image("background.png");
bg_sprite = Sprite(bg_image);
bg_sprite.SetX(Window.GetX());
bg_sprite.SetY(Window.GetY());
bg_sprite.SetZ(-100);

logo.image = Image("logo.png");
logo.sprite = Sprite(logo.image);
logo.sprite.SetX(Window.GetX() + Window.GetWidth() / 2 - logo.image.GetWidth() / 2);
logo.sprite.SetY(Window.GetY() + Window.GetHeight() / 2 - logo.image.GetHeight() / 2 - 40);
logo.sprite.SetZ(10);

title_image = Image.Text("Fruitiger OS", 1.0, 1.0, 1.0, 1, "Sans 24");
title_sprite = Sprite(title_image);
title_sprite.SetX(Window.GetX() + Window.GetWidth() / 2 - title_image.GetWidth() / 2);
title_sprite.SetY(Window.GetY() + Window.GetHeight() / 2 + logo.image.GetHeight() / 2 - 10);
title_sprite.SetZ(10);

subtitle_image = Image.Text("1.0 Aero Edition", 0.82, 0.95, 1.0, 1, "Sans 14");
subtitle_sprite = Sprite(subtitle_image);
subtitle_sprite.SetX(Window.GetX() + Window.GetWidth() / 2 - subtitle_image.GetWidth() / 2);
subtitle_sprite.SetY(Window.GetY() + Window.GetHeight() / 2 + logo.image.GetHeight() / 2 + 28);
subtitle_sprite.SetZ(10);

progress_box.image = Image("progress_box.png");
progress_box.sprite = Sprite(progress_box.image);
progress_box.x = Window.GetX() + Window.GetWidth() / 2 - progress_box.image.GetWidth() / 2;
progress_box.y = Window.GetY() + Window.GetHeight() * 0.78 - progress_box.image.GetHeight() / 2;
progress_box.sprite.SetPosition(progress_box.x, progress_box.y, 20);

progress_bar.original_image = Image("progress_bar.png");
progress_bar.sprite = Sprite();
progress_bar.x = Window.GetX() + Window.GetWidth() / 2 - progress_bar.original_image.GetWidth() / 2;
progress_bar.y = progress_box.y + (progress_box.image.GetHeight() - progress_bar.original_image.GetHeight()) / 2;
progress_bar.sprite.SetPosition(progress_bar.x, progress_bar.y, 21);

# Bubbles
bubble.image = Image("bubble.png");
for (i = 0; i < 6; i++) {
  bubble[i].sprite = Sprite(bubble.image);
  bubble[i].x = Window.GetX() + (Window.GetWidth() * (i * 17 % 100)) / 100;
  bubble[i].y = Window.GetY() + Window.GetHeight() - (i * 90);
  bubble[i].sprite.SetPosition(bubble[i].x, bubble[i].y, 5);
  bubble[i].sprite.SetOpacity(0.15 + (i % 3) * 0.05);
}

angle = 0.0;
fun refresh_callback() {
  angle += 0.04;
  opacity = 0.82 + (Math.Sin(angle) + 1) * 0.09;
  logo.sprite.SetOpacity(opacity);
  for (i = 0; i < 6; i++) {
    y = bubble[i].y - 0.5 - (i % 2) * 0.2;
    if (y < Window.GetY() - 80) y = Window.GetY() + Window.GetHeight() + 20;
    bubble[i].y = y;
    bubble[i].sprite.SetY(y);
  }
}
Plymouth.SetRefreshFunction(refresh_callback);

fun progress_callback(duration, progress) {
  if (progress_bar.original_image.GetWidth() > 0) {
    w = progress_bar.original_image.GetWidth() * progress;
    if (w < 1) w = 1;
    progress_bar.image = progress_bar.original_image.Scale(w, progress_bar.original_image.GetHeight());
    progress_bar.sprite.SetImage(progress_bar.image);
  }
}
Plymouth.SetBootProgressFunction(progress_callback);

fun quit_callback() {
  logo.sprite.SetOpacity(1);
}
Plymouth.SetQuitFunction(quit_callback);

# Message
message_sprite = Sprite();
message_sprite.SetPosition(Window.GetX() + 20, Window.GetY() + Window.GetHeight() - 40, 10000);
fun display_message_callback(text) {
  my_image = Image.Text(text, 1, 1, 1);
  message_sprite.SetImage(my_image);
}
fun hide_message_callback(text) {
  message_sprite.SetImage(Image.Text("", 1,1,1));
}
Plymouth.SetDisplayMessageFunction(display_message_callback);
Plymouth.SetHideMessageFunction(hide_message_callback);
''')
    write(CHROOT/'etc/plymouth/plymouthd.conf', """[Daemon]
Theme=fruitiger-aero
ShowDelay=0
DeviceTimeout=8
""")

# ---------- Calamares ----------
def gen_calamares():
    etc = CHROOT/'etc/calamares'
    mod = etc/'modules'
    branding = etc/'branding/fruitiger'
    mk(mod); mk(branding)

    # copy debian-specific custom modules/helpers from inspect xroot
    xroot = INSPECT/'xroot'
    # helpers
    for name in ['calamares-bootloader-config','calamares-dpkg-unsafe-io','calamares-sources-final','calamares-sources-media']:
        src = xroot/'usr/share/calamares/helpers'/name
        dst = CHROOT/'usr/share/calamares/helpers'/name
        if src.exists():
            copyfile(src, dst)
            dst.chmod(0o755)
    # module descs
    for name in ['bootloader-config','dpkg-unsafe-io','dpkg-unsafe-io-undo','sources-final','sources-media','sources-media-unmount']:
        src = xroot/'usr/lib/calamares/modules'/name/'module.desc'
        dst = CHROOT/'usr/lib/calamares/modules'/name/'module.desc'
        if src.exists():
            copyfile(src, dst)
    # custom sources-final: include contrib/non-free/non-free-firmware
    write(CHROOT/'usr/share/calamares/helpers/calamares-sources-final', r"""#!/bin/sh
#
# Writes the final sources.list file for Fruitiger OS (Debian 13 trixie)
#
CHROOT=$(mount | grep proc | grep calamares | awk '{print $3}' | sed -e "s#/proc##g")
RELEASE="trixie"

cat << EOF > $CHROOT/etc/apt/sources.list
# Fruitiger OS 1.0 Aero Edition - Debian 13 (trixie) package sources
# See https://wiki.debian.org/SourcesList for more information.

deb http://deb.debian.org/debian $RELEASE main contrib non-free non-free-firmware
deb-src http://deb.debian.org/debian $RELEASE main contrib non-free non-free-firmware

deb http://security.debian.org/debian-security $RELEASE-security main contrib non-free non-free-firmware
deb-src http://security.debian.org/debian-security $RELEASE-security main contrib non-free non-free-firmware

deb http://deb.debian.org/debian $RELEASE-updates main contrib non-free non-free-firmware
deb-src http://deb.debian.org/debian $RELEASE-updates main contrib non-free non-free-firmware
EOF

# keep our branding but do not touch os-release identity
exit 0
""", exe=True)
    # keep sources-media as-is (from Debian) - it already works
    sm = CHROOT/'usr/share/calamares/helpers/calamares-sources-media'
    if sm.exists():
        sm.chmod(0o755)
    for n in ['calamares-bootloader-config','calamares-dpkg-unsafe-io']:
        p=CHROOT/'usr/share/calamares/helpers'/n
        if p.exists(): p.chmod(0o755)

    write(etc/'settings.conf', """# Fruitiger OS Calamares settings
---
modules-search: [ local, /usr/lib/calamares/modules, /usr/lib/x86_64-linux-gnu/calamares/modules ]

oem-setup: false
disable-cancel: false
disable-cancel-during-exec: false
quit-at-end: false

sequence:
- show:
  - welcome
  - locale
  - keyboard
  - partition
  - users
  - summary
- exec:
  - partition
  - mount
  - unpackfs
  - dpkg-unsafe-io
  - sources-media
  - machineid
  - fstab
  - locale
  - keyboard
  - localecfg
  - luksbootkeyfile
  - luksopenswaphookcfg
  - users
  - displaymanager
  - networkcfg
  - hwclock
  - services-systemd
  - bootloader-config
  - grubcfg
  - bootloader
  - packages
  - plymouthcfg
  - initramfscfg
  - initramfs
  - dpkg-unsafe-io-undo
  - removeuser
  - sources-media-unmount
  - sources-final
  - umount
- show:
  - finished

branding: fruitiger
prompt-install: false
dont-chroot: false
""")

    write(mod/'welcome.conf', """---
showSupportUrl:         false
showKnownIssuesUrl:     false
showReleaseNotesUrl:    false
showDonateUrl:          false

requirements:
    requiredStorage:    15
    requiredRam:        2.0
    internetCheckUrl:   http://deb.debian.org
    check:
        - storage
        - ram
        - power
        - root
    required:
        - storage
        - ram
        - root
""")
    write(mod/'locale.conf', """---
region: "America"
zone: "New_York"
localeGenPath: "/etc/locale.gen"
geoip:
    style:  "json"
    url:    "https://ipapi.co/json"
    selector: "timezone"
""")
    write(mod/'keyboard.conf', """---
xOrgConfFileName: "/etc/X11/xorg.conf.d/00-keyboard.conf"
convertedKeymapPath: "/lib/kbd/keymaps/xkb"
""")
    write(mod/'partition.conf', """---
efi:
    mountPoint:         "/boot/efi"
    recommendedSize:    512MiB
    minimumSize:        300MiB
    label:              "EFI"
userSwapChoices:
    - none
    - small
    - suspend
    - file
luksGeneration: luks1
drawNestedPartitions:   false
alwaysShowPartitionLabels: true
initialPartitioningChoice: none
initialSwapChoice: none
defaultFileSystemType:  "ext4"
availableFileSystemTypes:  ["ext4","btrfs","xfs","f2fs"]
""")
    write(mod/'users.conf', f"""---
userGroup:       users
defaultGroups:
    - cdrom
    - floppy
    - sudo
    - audio
    - dip
    - video
    - plugdev
    - netdev
    - lpadmin
    - scanner
    - bluetooth
autologinGroup:  autologin
sudoersGroup:    sudo
setRootPassword: false
doReusePassword: true
allowWeakPasswords: true
allowWeakPasswordsDefault: false
passwordRequirements:
    nonempty: true
    minLength: 1
    maxLength: -1
    libpwquality:
        - minlen=0
        - minclass=0
hostname:
  location: EtcFile
  writeHostsFile: true
  template: "{HOST}"
  forbiddenNames: [ localhost ]
user:
  shell: /bin/bash
  forbiddenNames: [ root ]
""")
    write(mod/'unpackfs.conf', """---
unpack:
    -   source: "/run/live/medium/live/filesystem.squashfs"
        sourcefs: "squashfs"
        destination: ""
""")
    write(mod/'displaymanager.conf', """---
displaymanagers:
  - sddm

basicSetup: false
sysconfigSetup: false
""")
    write(mod/'packages.conf', """---
backend: apt

operations:
  - remove:
      - 'live-boot'
      - 'live-boot-doc'
      - 'live-config'
      - 'live-config-doc'
      - 'live-config-systemd'
      - 'live-tools'
      - 'live-task-localisation'
      - 'live-task-recommended'
      - 'calamares-settings-debian'
""")
    write(mod/'finished.conf', """---
restartNowEnabled: true
restartNowChecked: true
restartNowMode: user-checked
restartNowCommand: "systemctl -i reboot"
""")
    write(mod/'bootloader.conf', """---
efiBootLoader: "grub"
kernel: "/vmlinuz-linux"
img: "/initramfs-linux.img"
fallback: "/initramfs-linux-fallback.img"
timeout: "10"
kernelParams: [ "quiet", "splash" ]
grubInstall: "grub-install"
grubMkconfig: "grub-mkconfig"
grubCfg: "/boot/grub/grub.cfg"
grubProbe: "grub-probe"
efiBootMgr: "efibootmgr"
installEFIFallback: true
""")
    write(mod/'grubcfg.conf', """---
overwrite: false
prefer_grub_d: false
keep_distributor: false
kernel_params: [ "quiet", "splash" ]
defaults:
    GRUB_TIMEOUT: 5
    GRUB_DEFAULT: "saved"
    GRUB_DISABLE_SUBMENU: true
    GRUB_TERMINAL_OUTPUT: "gfxterm"
    GRUB_DISABLE_RECOVERY: true
    GRUB_DISTRIBUTOR: "Fruitiger OS"
    GRUB_THEME: "/usr/share/grub/themes/fruitiger/theme.txt"
    GRUB_GFXMODE: "1920x1080,1280x1024,1024x768,auto"
    GRUB_GFXPAYLOAD_LINUX: "keep"
    GRUB_CMDLINE_LINUX_DEFAULT: "quiet splash"
always_use_defaults: false
""")
    write(mod/'plymouthcfg.conf', """---
plymouth_theme: fruitiger-aero
""")
    write(mod/'initramfs.conf', """---
kernel: "all"
be_unsafe: false
""")
    # ensure other module configs exist/copy defaults
    for name in ['mount.conf','fstab.conf','machineid.conf','luksopenswaphookcfg.conf']:
        src = xroot/'etc/calamares/modules'/name
        if src.exists():
            copyfile(src, mod/name)
    # hwclock/services-systemd/networkcfg may be builtin with no conf needed, but add safe ones
    write(mod/'services-systemd.conf', """---
units:
  - name: "NetworkManager"
    action: "enable"
    mandatory: false
  - name: "bluetooth"
    action: "enable"
    mandatory: false
  - name: "sddm"
    action: "enable"
    mandatory: false
""")
    write(mod/'removeuser.conf', f"""---
username: {USER}
""")
    # preserve branding assets already created by gen_branding
    branding_desc = r"""---
componentName:  fruitiger

welcomeStyleCalamares:   false
welcomeExpandingLogo:   true
windowExpanding:    normal
windowSize: 900px,640px
windowPlacement: center

strings:
    productName:         "Fruitiger OS"
    shortProductName:    "Fruitiger OS"
    version:             "1.0 Aero Edition"
    shortVersion:        "1.0"
    versionedName:       "Fruitiger OS 1.0 Aero Edition"
    shortVersionedName:  "Fruitiger OS 1.0"
    bootloaderEntryName: "Fruitiger OS"
    productUrl:          "https://fruitiger-os.local/"
    supportUrl:          "https://fruitiger-os.local/support"
    knownIssuesUrl:      "https://fruitiger-os.local/issues"
    releaseNotesUrl:     "https://fruitiger-os.local/notes"

images:
    productLogo:         "logo.png"
    productIcon:         "logo.png"
    productWelcome:      "welcome.png"

slideshow:               "show.qml"
slideshowAPI: 2

style:
   SidebarBackground:        "#1e6fb2"
   SidebarText:              "#FFFFFF"
   SidebarTextCurrent:       "#0a3d66"
   SidebarBackgroundCurrent: "#b9e8ff"
"""
    write(branding/'branding.desc', branding_desc)
    write(branding/'show.qml', r'''import QtQuick 2.15
import calamares.slideshow 1.0

Presentation {
    id: presentation

    Timer {
        interval: 12000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Slide {
        Image {
            anchors.fill: parent
            source: "slide1.png"
            fillMode: Image.PreserveAspectCrop
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            height: 120
            color: "#6600142a"
        }
        Column {
            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 28
            spacing: 6
            Text { text: "Welcome to Fruitiger OS"; color: "white"; font.pixelSize: 28; font.bold: true }
            Text { text: "A bright Frutiger Aero desktop built on Debian 13 and KDE Plasma 6."; color: "#e8f8ff"; font.pixelSize: 16 }
        }
    }

    Slide {
        Image {
            anchors.fill: parent
            source: "slide2.png"
            fillMode: Image.PreserveAspectCrop
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            height: 120
            color: "#6600142a"
        }
        Column {
            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 28
            spacing: 6
            Text { text: "Glass, light, and motion"; color: "white"; font.pixelSize: 28; font.bold: true }
            Text { text: "Custom wallpapers, sounds, icons, themes, and a polished Aero experience."; color: "#e8f8ff"; font.pixelSize: 16 }
        }
    }

    Slide {
        Image {
            anchors.fill: parent
            source: "slide3.png"
            fillMode: Image.PreserveAspectCrop
        }
        Rectangle {
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            height: 120
            color: "#6600142a"
        }
        Column {
            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 28
            spacing: 6
            Text { text: "Ready for everyday use"; color: "white"; font.pixelSize: 28; font.bold: true }
            Text { text: "Firefox, Dolphin, VLC, Libre-ready base apps, and Debian repositories after install."; color: "#e8f8ff"; font.pixelSize: 16 }
        }
    }
}
''')

# ---------- Theming (Kvantum/GTK/colors/Plasma) ----------
def gen_kvantum():
    src = INSPECT/'root/usr/share/Kvantum/KvArc'
    dst = CHROOT/'usr/share/Kvantum/FruitigerAero'
    mk(dst)
    kvconfig = (src/'KvArc.kvconfig').read_text()
    svg = (src/'KvArc.svg').read_text()
    kvconfig = kvconfig.replace('author=Tsu Jan', 'author=Fruitiger OS (based on KvArc by Tsu Jan)')
    kvconfig = kvconfig.replace('comment=A minimalistic theme inspired by the Arc GTK theme', 'comment=Fruitiger Aero glass theme for Fruitiger OS')
    # recolor accents toward aqua/sky
    repl = {
        '#5294e2':'#4aa8e8',
        '#5294e2':'#4aa8e8',
        '#3daee9':'#47b4ec',
        '#0057AE':'#0a63a8',
        '#f5f6f7':'#f2f8fc',
        '#fbfbfc':'#f7fcff',
        '#f8f8f8':'#f1f8fc',
        'white':'#ffffff',
    }
    for k,v in repl.items():
        kvconfig = kvconfig.replace(k,v)
    # a bit stronger translucency feel
    kvconfig = kvconfig.replace('translucent_windows=false', 'translucent_windows=true')
    kvconfig = kvconfig.replace('blurring=false', 'blurring=true')
    kvconfig = kvconfig.replace('menu_shadow_depth=7', 'menu_shadow_depth=12')
    kvconfig = kvconfig.replace('tooltip_shadow_depth=6', 'tooltip_shadow_depth=8')
    kvconfig = kvconfig.replace('reduce_window_opacity=0', 'reduce_window_opacity=10')
    # svg color tweaks
    svg = svg.replace('#5294e2','#4aa8e8').replace('#5294e2','#4aa8e8')
    svg = svg.replace('#4080d0','#3d9edd').replace('#4085d5','#3d9edd')
    svg = svg.replace('#3daee9','#47b4ec').replace('#2d8fd0','#2f96d6')
    write(dst/'FruitigerAero.kvconfig', kvconfig)
    write(dst/'FruitigerAero.svg', svg)

    # Kvantum config for users
    write(CHROOT/'etc/skel/.config/Kvantum/kvantum.kvconfig', '[General]\ntheme=FruitigerAero\n')

def gen_color_scheme():
    # based on KvArc but aero-tuned
    content = r"""[ColorEffects:Disabled]
Color=112,111,110
ColorAmount=0
ColorEffect=0
ContrastAmount=0.65
ContrastEffect=1
IntensityAmount=0.1
IntensityEffect=0

[ColorEffects:Inactive]
ChangeSelectionColor=false
Color=112,111,110
ColorAmount=0.025
ColorEffect=2
ContrastAmount=0.1
ContrastEffect=2
Enable=true
IntensityAmount=0
IntensityEffect=0

[Colors:Button]
BackgroundAlternate=246,251,255
BackgroundNormal=246,251,255
DecorationFocus=74,168,232
DecorationHover=120,196,245
ForegroundActive=61,174,233
ForegroundInactive=120,135,145
ForegroundLink=10,99,168
ForegroundNegative=191,3,3
ForegroundNeutral=176,128,0
ForegroundNormal=32,54,68
ForegroundPositive=0,110,40
ForegroundVisited=69,40,134

[Colors:Selection]
BackgroundAlternate=74,168,232
BackgroundNormal=74,168,232
DecorationFocus=74,168,232
DecorationHover=120,196,245
ForegroundActive=255,255,255
ForegroundInactive=225,242,255
ForegroundLink=10,99,168
ForegroundNegative=156,14,14
ForegroundNeutral=255,221,0
ForegroundNormal=255,255,255
ForegroundPositive=128,255,128
ForegroundVisited=69,40,134

[Colors:Tooltip]
BackgroundAlternate=240,250,255
BackgroundNormal=240,250,255
DecorationFocus=74,168,232
DecorationHover=120,196,245
ForegroundActive=61,174,233
ForegroundInactive=120,135,145
ForegroundLink=10,99,168
ForegroundNegative=191,3,3
ForegroundNeutral=176,128,0
ForegroundNormal=32,54,68
ForegroundPositive=0,110,40
ForegroundVisited=69,40,134

[Colors:View]
BackgroundAlternate=244,250,254
BackgroundNormal=255,255,255
DecorationFocus=74,168,232
DecorationHover=120,196,245
ForegroundActive=61,174,233
ForegroundInactive=120,135,145
ForegroundLink=10,99,168
ForegroundNegative=191,3,3
ForegroundNeutral=176,128,0
ForegroundNormal=32,54,68
ForegroundPositive=0,110,40
ForegroundVisited=69,40,134

[Colors:Window]
BackgroundAlternate=236,245,251
BackgroundNormal=240,247,252
DecorationFocus=74,168,232
DecorationHover=120,196,245
ForegroundActive=61,174,233
ForegroundInactive=120,135,145
ForegroundLink=10,99,168
ForegroundNegative=191,3,3
ForegroundNeutral=176,128,0
ForegroundNormal=32,54,68
ForegroundPositive=0,110,40
ForegroundVisited=69,40,134

[Colors:Complementary]
BackgroundAlternate=36,64,86
BackgroundNormal=36,64,86
DecorationFocus=74,168,232
DecorationHover=120,196,245
ForegroundActive=61,174,233
ForegroundInactive=170,190,200
ForegroundLink=120,200,255
ForegroundNegative=255,120,120
ForegroundNeutral=255,221,120
ForegroundNormal=236,246,252
ForegroundPositive=140,255,180
ForegroundVisited=180,160,255

[General]
ColorScheme=FruitigerAero
Name=Fruitiger Aero
shadeSortColumn=true

[KDE]
contrast=4

[WM]
activeBackground=220,238,248
activeBlend=255,255,255
activeForeground=32,54,68
inactiveBackground=232,240,246
inactiveBlend=232,240,246
inactiveForeground=120,135,145
"""
    write(CHROOT/'usr/share/color-schemes/FruitigerAero.colors', content)

def gen_gtk():
    # copy breeze gtk assets for completeness then override css
    breeze = INSPECT/'xroot/usr/share/themes/Breeze'
    for ver in ['gtk-3.0','gtk-4.0']:
        dst = CHROOT/'usr/share/themes/FruitigerAero'/ver
        mk(dst)
        src_assets = breeze/ver/'assets'
        if src_assets.exists():
            copytree(src_assets, dst/'assets')
    css = r'''
/* Fruitiger Aero GTK theme (light) - simple coherent override */
@define-color theme_fg_color #203644;
@define-color theme_bg_color #eef6fb;
@define-color theme_base_color #ffffff;
@define-color theme_selected_bg_color #4aa8e8;
@define-color theme_selected_fg_color #ffffff;
@define-color theme_text_color #203644;
@define-color borders #9dc3da;
@define-color insensitive_fg_color #7f98a8;
@define-color insensitive_bg_color #e7f1f7;
@define-color warning_color #f6a623;
@define-color error_color #da4453;
@define-color success_color #27ae60;
@define-color link_color #0a63a8;

* { outline-color: alpha(@theme_selected_bg_color, 0.7); }

window, .background { background-color: @theme_bg_color; color: @theme_fg_color; }
headerbar, .titlebar {
  background-image: linear-gradient(to bottom, #f7fcff, #d8ecf8);
  color: #204058;
  border-bottom: 1px solid #9cc5dd;
  box-shadow: inset 0 1px 0 #ffffff;
  padding: 6px;
}
headerbar:backdrop, .titlebar:backdrop { background-image: linear-gradient(to bottom, #f0f5f8, #e1ebf1); color: #6e8796; }
button {
  background-image: linear-gradient(to bottom, #ffffff, #dceef8);
  color: #204058;
  border: 1px solid #9bc2da;
  border-radius: 6px;
  padding: 5px 10px;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.9);
}
button:hover { background-image: linear-gradient(to bottom, #ffffff, #cfe8f8); border-color: #6fb3e3; }
button:active, button:checked { background-image: linear-gradient(to bottom, #bfe0f5, #e8f7ff); }
button.suggested-action { background-image: linear-gradient(to bottom, #8fd3ff, #45a6e5); color: white; border-color: #3c93cf; }
entry, textview, .view {
  background-color: @theme_base_color;
  color: @theme_text_color;
  border: 1px solid #a9cde1;
  border-radius: 5px;
  padding: 6px;
}
entry:focus, textview:focus { border-color: #58afe7; box-shadow: 0 0 0 2px alpha(#58afe7,0.2); }
selection, *:selected { background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }
.sidebar, placessidebar, .navigation-sidebar { background-color: #e9f4fa; color: #204058; }
popover, menu, .menu, .context-menu {
  background-color: #f8fcff;
  color: #203644;
  border: 1px solid #9fc6dc;
  border-radius: 8px;
}
menuitem:hover, modelbutton:hover { background-color: #d7effd; }
notebook > header { background-color: #e5f2f9; }
notebook tab { padding: 6px 10px; border-radius: 6px 6px 0 0; }
notebook tab:checked { background-color: #f7fcff; border: 1px solid #a9cde1; border-bottom: none; }
scrollbar slider { background-color: #9ecae3; border-radius: 10px; min-width: 8px; min-height: 8px; }
scrollbar slider:hover { background-color: #6db4df; }
tooltip { background-color: #f3fbff; color: #203644; border: 1px solid #9fc6dc; border-radius: 6px; }
check, radio { min-width: 16px; min-height: 16px; }
progressbar trough, levelbar trough { background-color: #d8eaf4; border-radius: 6px; border: 1px solid #a9cde1; }
progressbar progress, levelbar block.filled { background-image: linear-gradient(to bottom, #8ed8a8, #43b76d); border-radius: 6px; }
scale trough { background-color: #d4e8f3; border-radius: 999px; min-height: 6px; }
scale highlight { background-image: linear-gradient(to bottom, #88d3ff, #45a8e5); border-radius: 999px; }
switch { border-radius: 999px; background-color: #c8dce8; }
switch:checked { background-color: #66bce9; }
'''
    for ver in ['gtk-3.0','gtk-4.0']:
        write(CHROOT/f'usr/share/themes/FruitigerAero/{ver}/gtk.css', css)
        if ver == 'gtk-3.0':
            write(CHROOT/f'usr/share/themes/FruitigerAero/{ver}/gtk-dark.css', css)
    # settings.ini defaults for skel
    settings = """[Settings]
gtk-theme-name=FruitigerAero
gtk-icon-theme-name=Papirus
gtk-cursor-theme-name=breeze_cursors
gtk-font-name=Open Sans 10
gtk-application-prefer-dark-theme=0
gtk-enable-animations=true
"""
    write(CHROOT/'etc/skel/.config/gtk-3.0/settings.ini', settings)
    write(CHROOT/'etc/skel/.config/gtk-4.0/settings.ini', settings)
    write(CHROOT/'etc/gtk-3.0/settings.ini', settings)
    write(CHROOT/'etc/gtk-4.0/settings.ini', settings)

def make_panel_svg():
    # Glassy panel with top highlight and subtle bottom shade, matching default tile geometry.
    return r'''<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="157" height="64" viewBox="0 0 157 64" version="1.1">
  <defs>
    <linearGradient id="panelGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" style="stop-color:#f7fcff;stop-opacity:0.92"/>
      <stop offset="0.35" style="stop-color:#d9eefb;stop-opacity:0.84"/>
      <stop offset="0.5" style="stop-color:#b8dbf2;stop-opacity:0.82"/>
      <stop offset="0.51" style="stop-color:#9ecce8;stop-opacity:0.84"/>
      <stop offset="1" style="stop-color:#d6effc;stop-opacity:0.90"/>
    </linearGradient>
    <linearGradient id="panelGradHi" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" style="stop-color:#ffffff;stop-opacity:0.75"/>
      <stop offset="1" style="stop-color:#ffffff;stop-opacity:0.05"/>
    </linearGradient>
    <linearGradient id="shadow-side" gradientUnits="userSpaceOnUse">
      <stop offset="0" style="stop-color:#000000;stop-opacity:0.25"/>
      <stop offset="1" style="stop-color:#000000;stop-opacity:0"/>
    </linearGradient>
    <linearGradient id="shadow-corner" gradientUnits="userSpaceOnUse">
      <stop offset="0" style="stop-color:#000000;stop-opacity:0.25"/>
      <stop offset="1" style="stop-color:#000000;stop-opacity:0"/>
    </linearGradient>
    <radialGradient id="radialShadowTL" xlink:href="#shadow-corner" cx="95" cy="50" fx="95" fy="50" r="6.5" gradientUnits="userSpaceOnUse" gradientTransform="matrix(0,2.1538462,-2.1538462,0,107.69231,-202.30769)"/>
    <radialGradient id="radialShadowTR" xlink:href="#shadow-corner" cx="93.14286" cy="50" fx="93.14286" fy="50" r="6.5" gradientUnits="userSpaceOnUse" gradientTransform="matrix(0,2.1538462,-2.1538462,0,107.69231,-202.30769)"/>
    <radialGradient id="radialShadowBL" xlink:href="#shadow-corner" cx="95" cy="50" fx="95" fy="50" r="6.5" gradientUnits="userSpaceOnUse" gradientTransform="matrix(0,2.1538462,-2.1538462,0,107.69231,-202.30769)"/>
    <radialGradient id="radialShadowBR" xlink:href="#shadow-corner" cx="95" cy="50" fx="95" fy="50" r="6.5" gradientUnits="userSpaceOnUse" gradientTransform="matrix(0,2.1538462,-2.1538462,0,107.69231,-202.30769)"/>
    <linearGradient id="linearShadowTop" xlink:href="#shadow-side" gradientUnits="userSpaceOnUse" x1="16" y1="14" x2="16" y2="4"/>
    <linearGradient id="linearShadowBottom" xlink:href="#shadow-side" gradientUnits="userSpaceOnUse" x1="16" y1="6" x2="16" y2="16"/>
    <linearGradient id="linearShadowLeft" xlink:href="#shadow-side" gradientUnits="userSpaceOnUse" x1="12" y1="16" x2="2" y2="16"/>
    <linearGradient id="linearShadowRight" xlink:href="#shadow-side" gradientUnits="userSpaceOnUse" x1="4" y1="16" x2="14" y2="16"/>
    <style id="current-color-scheme" type="text/css">.ColorScheme-Background { color:#d7ebf7; stop-color:#d7ebf7; }
.ColorScheme-Text { color:#203644; stop-color:#203644; }
.ColorScheme-Highlight { color:#4aa8e8; stop-color:#4aa8e8; }</style>
  </defs>

  <rect id="hint-tile-center" x="0" y="0" width="5" height="5" style="fill:#ff6600;opacity:1"/>
  <rect id="thick-hint-right-margin" transform="rotate(90)" x="95" y="-56" width="4" height="8" style="fill:#800080"/>
  <rect id="thick-hint-left-margin" transform="rotate(90)" x="95" y="-20" width="4" height="8" style="fill:#800080"/>
  <rect id="thick-hint-top-margin" x="38" y="69" width="4" height="8" style="fill:#800080"/>
  <rect id="thick-hint-bottom-margin" x="39" y="105" width="4" height="8" style="fill:#800080"/>
  <rect id="thick-center" x="19" y="75" width="32" height="32" class="ColorScheme-Background" style="fill:currentColor;fill-opacity:0.85"/>

  <!-- center -->
  <g id="center" transform="translate(6,16)">
    <rect width="32" height="32" style="fill:url(#panelGrad);fill-opacity:1;stroke:none"/>
    <rect x="0" y="0" width="32" height="14" style="fill:url(#panelGradHi);fill-opacity:0.55;stroke:none"/>
  </g>
  <!-- top -->
  <g id="top" transform="translate(6,10)">
    <rect width="32" height="6" style="fill:url(#panelGrad);fill-opacity:1;stroke:none"/>
    <rect x="0" y="0" width="32" height="1" style="fill:#ffffff;fill-opacity:0.75"/>
    <rect x="0" y="5" width="32" height="1" style="fill:#8ec3e4;fill-opacity:0.25"/>
  </g>
  <!-- bottom -->
  <g id="bottom" transform="translate(6,48)">
    <rect width="32" height="6" style="fill:url(#panelGrad);fill-opacity:1;stroke:none"/>
    <rect x="0" y="5" width="32" height="1" style="fill:#6aa9d0;fill-opacity:0.55"/>
  </g>
  <!-- left -->
  <g id="left" transform="translate(0,16)">
    <rect width="6" height="32" style="fill:url(#panelGrad);fill-opacity:1;stroke:none"/>
    <rect x="0" y="0" width="1" height="32" style="fill:#ffffff;fill-opacity:0.45"/>
  </g>
  <!-- right -->
  <g id="right" transform="translate(38,16)">
    <rect width="6" height="32" style="fill:url(#panelGrad);fill-opacity:1;stroke:none"/>
    <rect x="5" y="0" width="1" height="32" style="fill:#6aa9d0;fill-opacity:0.35"/>
  </g>
  <!-- corners -->
  <g id="topleft" transform="translate(0,10)">
    <path d="M 0,6 H 6 V 0 C 2,0 0,2 0,6 Z" style="fill:url(#panelGrad);fill-opacity:1"/>
    <path d="M 0,6 C 0,2 2,0 6,0" style="fill:none;stroke:#ffffff;stroke-opacity:0.7;stroke-width:1"/>
  </g>
  <g id="topright" transform="translate(38,10)">
    <path d="M 0,0 V 6 H 6 C 6,2 4,0 0,0 Z" style="fill:url(#panelGrad);fill-opacity:1"/>
    <path d="M 0,0 C 4,0 6,2 6,6" style="fill:none;stroke:#ffffff;stroke-opacity:0.6;stroke-width:1"/>
  </g>
  <g id="bottomleft" transform="translate(0,48)">
    <path d="M 6,6 V 0 H 0 c 0,4 2,6 6,6 z" style="fill:url(#panelGrad);fill-opacity:1"/>
    <path d="M 0,0 C 0,4 2,6 6,6" style="fill:none;stroke:#6aa9d0;stroke-opacity:0.5;stroke-width:1"/>
  </g>
  <g id="bottomright" transform="translate(38,48)">
    <path d="M 0,6 V 0 H 6 C 6,4 4,6 0,6 Z" style="fill:url(#panelGrad);fill-opacity:1"/>
    <path d="M 0,6 C 4,6 6,4 6,0" style="fill:none;stroke:#6aa9d0;stroke-opacity:0.5;stroke-width:1"/>
  </g>

  <!-- hints -->
  <rect id="hint-top-margin" x="20" y="10" width="4" height="4" style="fill:#ff00ff"/>
  <rect id="hint-bottom-margin" x="20" y="50" width="4" height="4" style="fill:#ff00ff"/>
  <rect id="hint-right-margin" x="40" y="30" width="4" height="4" style="fill:#ff00ff"/>
  <rect id="hint-left-margin" x="0" y="30" width="4" height="4" style="fill:#ff00ff"/>
  <rect id="hint-top-inset" x="20" y="10" width="4" height="0.00000001" style="fill:#00ff00"/>
  <rect id="hint-bottom-inset" x="20" y="54" width="4" height="0.00000001" style="fill:#00ff00"/>
  <rect id="hint-left-inset" x="0" y="30" width="0.00000001" height="4" style="fill:#00ff00"/>
  <rect id="hint-right-inset" x="44" y="30" width="0.00000001" height="4" style="fill:#00ff00"/>

  <!-- mask -->
  <rect id="mask-top" x="119" y="10" width="32" height="6"/>
  <rect id="mask-center" x="119" y="16" width="32" height="32"/>
  <rect id="mask-bottom" transform="scale(1,-1)" x="119" y="-54" width="32" height="6"/>
  <rect id="mask-left" x="113" y="16" width="6" height="32"/>
  <rect id="mask-right" x="151" y="16" width="6" height="32"/>
  <path id="mask-topleft" d="m 114,16 h -1 6 v -6 1 c -3.45746,-0.0052 -4.96328,1.572529 -5,5 z"/>
  <path id="mask-topright" d="m 156,16 h 1 -6 v -6 1 c 3.23259,0.0063 5.02079,1.824404 5,5 z"/>
  <path id="mask-bottomright" d="m 156,48 h 1 -6 v 6 -1 c 3.53089,-0.03156 5,-1.55417 5,-5 z"/>
  <path id="mask-bottomleft" d="m 114,48 h -1 6 v 6 -1 c -3.45746,0.0052 -4.98407,-1.580156 -5,-5 z"/>

  <!-- shadow placeholders (minimal) -->
  <g id="shadow-center" transform="translate(63,16)"><rect width="32" height="32" style="opacity:0.001;fill:#000"/></g>
  <g id="shadow-top" transform="translate(63)"><rect width="32" height="10" style="fill:url(#linearShadowTop);opacity:0.6"/><rect y="10" width="32" height="6" style="opacity:0.001"/></g>
  <g id="shadow-bottom" transform="translate(63,48)"><rect width="32" height="6" style="opacity:0.001"/><rect y="6" width="32" height="10" style="fill:url(#linearShadowBottom);opacity:0.6"/></g>
  <g id="shadow-left" transform="translate(47,16)"><rect width="10" height="32" style="fill:url(#linearShadowLeft);opacity:0.6"/><rect x="10" width="6" height="32" style="opacity:0.001"/></g>
  <g id="shadow-right" transform="translate(95,16)"><rect width="6" height="32" style="opacity:0.001"/><rect x="6" width="10" height="32" style="fill:url(#linearShadowRight);opacity:0.6"/></g>
  <g id="shadow-topleft" transform="rotate(180,31.5,8)"><path d="M 0,6 V 0 H 6 C 6,4 4,6 0,6 Z" style="opacity:0.001"/><path d="M 6,0 C 6,4 4,6 0,6 V 16 H 3 C 10.179702,16 16,10.179702 16,3 V 0 Z" style="fill:url(#radialShadowTL);opacity:0.6"/></g>
  <g id="shadow-topright" transform="matrix(1,0,0,-1,95,16)"><path d="M 3,6 H 0 V 0 H 6 V 3 C 6,4.6568542 4.6568542,6 3,6 Z" style="opacity:0.001"/><path d="M 6,0 C 6,3.9881462 3.9744051,6 0,6 V 16 H 3 C 10.179702,16 16,10.179702 16,3 V 0 Z" style="fill:url(#radialShadowTR);opacity:0.6"/></g>
  <g id="shadow-bottomleft" transform="matrix(-1,0,0,1,63,48)"><path d="M 3,6 H 0 V 0 H 6 V 3 C 6,4.6568542 4.6568542,6 3,6 Z" style="opacity:0.001"/><path d="M 6,0 C 6,3.9985637 3.9951555,6 0,6 V 16 H 3 C 10.179702,16 16,10.179702 16,3 V 0 Z" style="fill:url(#radialShadowBL);opacity:0.6"/></g>
  <g id="shadow-bottomright" transform="translate(95,48)"><path d="M 0,6 V 0 H 6 C 6,3.9985637 3.9804714,6 0,6 Z" style="opacity:0.001"/><path d="M 6,0 C 6,4 4,6 0,6 V 16 H 3 C 10.179702,16 16,10.179702 16,3 V 0 Z" style="fill:url(#radialShadowBR);opacity:0.6"/></g>
  <rect id="shadow-hint-top-margin" x="76" y="0" width="2" height="10" style="fill:#ff00ff"/>
  <rect id="shadow-hint-bottom-margin" x="76" y="54" width="2" height="10" style="fill:#ff00ff"/>
  <rect id="shadow-hint-right-margin" x="101" y="33" width="2" height="2" style="fill:#ff00ff"/>
  <rect id="shadow-hint-left-margin" x="47" y="29" width="10" height="2" style="fill:#ff00ff"/>
  <rect id="shadow-hint-top-inset" x="80" y="0" width="2" height="10" style="fill:#00ff00"/>
  <rect id="shadow-hint-bottom-inset" x="80" y="54" width="2" height="10" style="fill:#00ff00"/>
  <rect id="shadow-hint-right-inset" x="101" y="29" width="10" height="2" style="fill:#00ff00"/>
  <rect id="shadow-hint-left-inset" x="47" y="33" width="10" height="2" style="fill:#00ff00"/>
</svg>'''

def gen_plasma_theme():
    # place overlay files; hook will copy default theme and overlay these
    base = CHROOT/'usr/share/fruitiger-os/theme/desktoptheme/FruitigerAero'
    mk(base/'widgets')
    # metadata
    write(base/'metadata.json', json.dumps({
        "KPlugin": {
            "Authors": [{"Email": "dev@fruitiger-os.local", "Name": "Fruitiger OS"}],
            "Category": "Plasma Theme",
            "Description": "Fruitiger Aero glass desktop theme",
            "EnabledByDefault": True,
            "Id": "FruitigerAero",
            "License": "GPL-2.0+",
            "Name": "Fruitiger Aero",
            "Version": "1.0",
            "Website": "https://fruitiger-os.local"
        },
        "X-Plasma-API": "5.0"
    }, indent=2, ensure_ascii=False))
    # colors
    write(base/'colors', """[Colors:Window]
BackgroundNormal=240,247,252
ForegroundNormal=32,54,68

[Colors:View]
BackgroundNormal=255,255,255
ForegroundNormal=32,54,68

[Colors:Button]
BackgroundNormal=246,251,255
ForegroundNormal=32,54,68

[Colors:Selection]
BackgroundNormal=74,168,232
ForegroundNormal=255,255,255

[Colors:Tooltip]
BackgroundNormal=240,250,255
ForegroundNormal=32,54,68

[Colors:Complementary]
BackgroundNormal=36,64,86
ForegroundNormal=236,246,252
""")
    panel_svg = make_panel_svg()
    # write svgz
    (base/'widgets').mkdir(parents=True, exist_ok=True)
    with gzip.open(base/'widgets/panel-background.svgz', 'wt', encoding='utf-8') as f:
        f.write(panel_svg)
    # also write as translucent variant names used by plasma? default uses same file names in subdirs; hook will copy.

def gen_lnf():
    lnf = CHROOT/'usr/share/plasma/look-and-feel/org.fruitiger.aero.desktop'
    mk(lnf/'contents/layouts')
    mk(lnf/'contents/previews')

    write(lnf/'metadata.json', json.dumps({
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {
            "Authors": [{"Email": "dev@fruitiger-os.local", "Name": "Fruitiger OS"}],
            "Category": "Global Themes (Plasma 6)",
            "Description": "Fruitiger Aero - glassy Frutiger Aero theme for Fruitiger OS",
            "Id": "org.fruitiger.aero.desktop",
            "License": "GPL-2.0+",
            "Name": "Fruitiger Aero",
            "Version": "1.0",
            "Website": "https://fruitiger-os.local"
        },
        "Keywords": "Desktop;Workspace;Appearance;Look and Feel;",
        "X-Plasma-APIVersion": "2"
    }, indent=2, ensure_ascii=False))

    write(lnf/'contents/defaults', """[kdeglobals][KDE]
widgetStyle=kvantum

[kdeglobals][General]
ColorScheme=FruitigerAero

[kdeglobals][Icons]
Theme=Papirus

[kdeglobals][Sounds]
Theme=FruitigerAero

[plasmarc][Theme]
name=FruitigerAero

[Wallpaper]
Image=FruitigerDaylightAero

[kcminputrc][Mouse]
cursorTheme=breeze_cursors

[kwinrc][org.kde.kdecoration2]
library=org.kde.breeze
theme=Breeze

[KSplash]
Theme=org.fruitiger.aero.desktop
""")

    # layout
    layout = r'''loadTemplate("org.kde.plasma.desktop.defaultPanel")

var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    var d = desktopsArray[j];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General");
    d.writeConfig("Image", "file:///usr/share/backgrounds/fruitiger/daylight-2560x1440.jpg");
    d.writeConfig("FillMode", "2");

    // Desktop widgets
    var clock = d.addWidget("org.kde.plasma.analogclock");
    clock.rect.x = d.screenGeometry(d.screen).width - 260;
    clock.rect.y = 40;
    clock.rect.width = 200;
    clock.rect.height = 200;

    var cal = d.addWidget("org.kde.plasma.calendar");
    cal.rect.x = d.screenGeometry(d.screen).width - 320;
    cal.rect.y = 260;
    cal.rect.width = 280;
    cal.rect.height = 260;

    var sys = d.addWidget("org.kde.plasma.systemmonitor.cpu");
    sys.rect.x = 40;
    sys.rect.y = 60;
    sys.rect.width = 260;
    sys.rect.height = 180;

    var mem = d.addWidget("org.kde.plasma.systemmonitor.memory");
    mem.rect.x = 40;
    mem.rect.y = 260;
    mem.rect.width = 260;
    mem.rect.height = 180;
}

// Configure panel: make it slightly taller, glassy
var panels = panels();
for (var i = 0; i < panels.length; i++) {
    var p = panels[i];
    p.height = Math.round(gridUnit * 2.6);
    p.location = "bottom";

    var widgets = p.widgets();
    for (var k = 0; k < widgets.length; k++) {
        var w = widgets[k];
        if (w.type === "org.kde.plasma.kickoff") {
            w.currentConfigGroup = ["General"];
            w.writeConfig("icon", "fruitiger-os-logo");
            w.writeConfig("primaryActions", 3); // power/session actions prominent
            w.writeConfig("favoritesDisplay", 0);
            w.writeConfig("applicationsDisplay", 1);
            w.writeConfig("alphaSort", false);
            w.writeConfig("showActionButtonCaptions", true);
        }
        if (w.type === "org.kde.plasma.digitalclock") {
            w.currentConfigGroup = ["Appearance"];
            w.writeConfig("showDate", "true");
            w.writeConfig("dateFormat", "isoDate");
        }
    }
}
'''
    write(lnf/'contents/layouts/org.kde.plasma.desktop-layout.js', layout)

    # Copy Breeze logout/osd/systemdialog components for reliability
    breeze = INSPECT/'root/usr/share/plasma/look-and-feel/org.kde.breeze.desktop/contents'
    for sub in ['logout','osd','systemdialog','splash','components']:
        src = breeze/sub
        if src.exists():
            dst = lnf/'contents'/sub
            copytree(src, dst)

    # Replace splash with branded one
    splash_qml = r'''import QtQuick
import org.kde.kirigami 2 as Kirigami

Rectangle {
    id: root
    color: "#0f5ea8"
    property int stage

    onStageChanged: {
        if (stage == 2) introAnimation.running = true;
        else if (stage == 5) { introAnimation.target = busyIndicator; introAnimation.from = 1; introAnimation.to = 0; introAnimation.running = true; }
    }

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("images/background.png")
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#33003366" }
            GradientStop { position: 1.0; color: "#553a8fd0" }
        }
    }

    Item {
        id: content
        anchors.fill: parent
        opacity: 0

        Column {
            anchors.centerIn: parent
            spacing: 18
            Image {
                id: logo
                anchors.horizontalCenter: parent.horizontalCenter
                source: Qt.resolvedUrl("images/logo.png")
                sourceSize.width: Kirigami.Units.gridUnit * 10
                sourceSize.height: Kirigami.Units.gridUnit * 10
                width: Kirigami.Units.gridUnit * 10
                height: Kirigami.Units.gridUnit * 10
                fillMode: Image.PreserveAspectFit
                smooth: true
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Fruitiger OS"
                color: "white"
                font.pixelSize: Math.round(Kirigami.Units.gridUnit * 2)
                font.weight: Font.Light
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "1.0 Aero Edition"
                color: "#d8f3ff"
                font.pixelSize: Math.round(Kirigami.Units.gridUnit * 0.9)
            }
        }

        Image {
            id: busyIndicator
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: Kirigami.Units.gridUnit * 4
            asynchronous: true
            source: "images/busywidget.svgz"
            sourceSize.height: Kirigami.Units.gridUnit * 2
            sourceSize.width: Kirigami.Units.gridUnit * 2
            RotationAnimator on rotation {
                from: 0; to: 360; duration: 2000; loops: Animation.Infinite
                running: Kirigami.Units.longDuration > 1
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: Kirigami.Units.gridUnit * 1.5
            color: "#ecf9ff"
            text: "Starting Fruitiger OS..."
            font.pixelSize: Math.round(Kirigami.Units.gridUnit * 0.7)
        }
    }

    OpacityAnimator {
        id: introAnimation
        running: false
        target: content
        from: 0
        to: 1
        duration: Kirigami.Units.veryLongDuration * 2
        easing.type: Easing.InOutQuad
    }
}
'''
    mk(lnf/'contents/splash/images')
    write(lnf/'contents/splash/Splash.qml', splash_qml)
    # splash assets
    # copy busywidget and kde logo from breeze if present
    breeze_splash = INSPECT/'root/usr/share/plasma/look-and-feel/org.kde.breeze.desktop/contents/splash/images'
    for name in ['busywidget.svgz']:
        src = breeze_splash/name
        if src.exists(): copyfile(src, lnf/'contents/splash/images'/name)
    # logo + background
    copyfile(ASSETS/'logo-mark.png', lnf/'contents/splash/images/logo.png')
    # make splash background from daylight wallpaper
    wp = ASSETS/'wallpapers'/'fruitiger-daylight-1920x1080.png'
    if wp.exists():
        copyfile(wp, lnf/'contents/splash/images/background.png')

    # previews (simple generated)
    prev = lnf/'contents/previews'
    mk(prev)
    for name, size in [('preview.png',(600,337)), ('splash.png',(300,169)), ('lockscreen.png',(600,337))]:
        try:
            from PIL import Image, ImageDraw
            im = Image.open(wp).convert('RGB').resize(size, Image.LANCZOS)
            d = ImageDraw.Draw(im)
            d.rectangle((0,size[1]-50,size[0],size[1]), fill=(30,100,160))
            im.save(prev/name)
        except Exception:
            pass
    try:
        from PIL import Image
        im = Image.open(wp).convert('RGB').resize((1920,1080), Image.LANCZOS)
        im.save(prev/'fullscreenpreview.jpg', quality=92)
    except Exception:
        pass

def gen_skel():
    skel = CHROOT/'etc/skel/.config'
    mk(skel)

    write(skel/'kdeglobals', r"""[General]
ColorScheme=FruitigerAero
Name=Fruitiger Aero
TerminalApplication=konsole
TerminalService=org.kde.konsole.desktop
fixed=DejaVu Sans Mono,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1
font=Open Sans,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1
menuFont=Open Sans,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1
smallestReadableFont=Open Sans,9,-1,5,400,0,0,0,0,0,0,0,0,0,0,1
toolBarFont=Open Sans,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1
widgetStyle=kvantum

[Icons]
Theme=Papirus

[KDE]
LookAndFeelPackage=org.fruitiger.aero.desktop
SingleClick=false
widgetStyle=kvantum
ColorScheme=FruitigerAero

[Sounds]
Theme=FruitigerAero
Enable=true

[PreviewSettings]
EnableRemoteFolderThumbnail=false
MaximumRemoteSize=0
""")

    write(skel/'kwinrc', r"""[Compositing]
Enabled=true
OpenGLIsUnsafe=false
AnimationSpeed=2

[Plugins]
blurEnabled=true
contrastEnabled=true
diminactiveEnabled=true
fadeEnabled=true
glideEnabled=true
kwin4_effect_geometry_changeEnabled=true
kwin4_effect_scaleEnabled=true
loginEnabled=true
logoutEnabled=true
magiclampEnabled=true
maximizeEnabled=true
overviewEnabled=true
sheetEnabled=true
slideEnabled=true
slidingpopupsEnabled=true
squashEnabled=true
translucencyEnabled=true
windowviewEnabled=true
wobblywindowsEnabled=true

[Effect-blur]
BlurStrength=9
NoiseStrength=4

[Effect-diminactive]
DimByGroup=true
DimDesktop=false
DimFullScreen=true
DimKeepAbove=false
DimPanels=false
Strength=18

[Effect-slide]
HorizontalGap=0
VerticalGap=0

[Effect-wobblywindows]
Drag=85
Stiffness=10
WobblynessLevel=1

[Effect-overview]
BorderActivate=9

[Windows]
FocusPolicy=ClickToFocus
Placement=Centered

[Desktops]
Id_1=6f2b5e5d-7d7a-4c12-a1e2-000000000001
Id_2=6f2b5e5d-7d7a-4c12-a1e2-000000000002
Id_3=6f2b5e5d-7d7a-4c12-a1e2-000000000003
Id_4=6f2b5e5d-7d7a-4c12-a1e2-000000000004
Number=4
Rows=1
Name_1=Desktop 1
Name_2=Desktop 2
Name_3=Desktop 3
Name_4=Desktop 4
""")

    write(skel/'ksplashrc', """[KSplash]
Engine=KSplashQML
Theme=org.fruitiger.aero.desktop
""")
    write(skel/'plasmarc', """[Theme]
name=FruitigerAero
""")
    write(skel/'kcminputrc', """[Mouse]
cursorTheme=breeze_cursors

[Keyboard]
NumLock=0
""")
    write(skel/'kscreenlockerrc', """[Greeter][Wallpaper][org.kde.image][General]
Image=file:///usr/share/backgrounds/fruitiger/daylight-2560x1440.jpg
PreviewImage=file:///usr/share/backgrounds/fruitiger/daylight-2560x1440.jpg
""")
    write(skel/'kxkbrc', """[Layout]
LayoutList=us,ru
Options=grp:alt_shift_toggle
ResetOldOptions=true
Use=true
""")
    # Plasma locale
    write(skel/'plasma-localerc', """[Formats]
LANG=en_US.UTF-8
""")
    # dolphin/konsole sane defaults
    write(skel/'dolphinrc', """[General]
RememberOpenedTabs=false
""")
    # xdg global defaults
    write(CHROOT/'etc/xdg/kdeglobals', (CHROOT/'etc/skel/.config/kdeglobals').read_text())
    write(CHROOT/'etc/xdg/kscreenlockerrc', (CHROOT/'etc/skel/.config/kscreenlockerrc').read_text())

    # profile.d env for Qt/Kvantum
    write(CHROOT/'etc/profile.d/fruitiger-theme.sh', """# Fruitiger OS theme environment
export QT_QPA_PLATFORMTHEME=kde
export QT_STYLE_OVERRIDE=kvantum
export XDG_MENU_PREFIX=plasma-
""")
    # xdg dirs
    write(CHROOT/'etc/xdg/user-dirs.defaults', """DESKTOP=Desktop
DOWNLOAD=Downloads
TEMPLATES=Templates
PUBLICSHARE=Public
DOCUMENTS=Documents
MUSIC=Music
PICTURES=Pictures
VIDEOS=Videos
""")

def gen_sounds_and_scripts():
    # copy sound theme
    src = ASSETS/'sounds/FruitigerAero'
    dst = CHROOT/'usr/share/sounds/FruitigerAero'
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    # login sound script
    write(CHROOT/'usr/bin/fruitiger-login-sound', r"""#!/bin/bash
set -euo pipefail
RUNTIME="${XDG_RUNTIME_DIR:-/tmp}"
STAMP="$RUNTIME/fruitiger-login-sound.$(id -u).stamp"
# avoid replay during same session (panel restarts etc.)
if [ -f "$STAMP" ]; then
  exit 0
fi
mkdir -p "$RUNTIME"
echo "$$" > "$STAMP"

SOUND="/usr/share/sounds/FruitigerAero/stereo/desktop-login.oga"
[ -f "$SOUND" ] || exit 0

# wait for audio session to settle
sleep 2

if command -v pw-play >/dev/null 2>&1; then
  pw-play "$SOUND" >/dev/null 2>&1 || true
elif command -v paplay >/dev/null 2>&1; then
  paplay "$SOUND" >/dev/null 2>&1 || true
elif command -v aplay >/dev/null 2>&1; then
  aplay -q "$SOUND" >/dev/null 2>&1 || true
fi
""", exe=True)

    # generic event sound helper
    write(CHROOT/'usr/bin/fruitiger-sound', r"""#!/bin/bash
set -euo pipefail
EVENT="${1:-notification}"
SOUND="/usr/share/sounds/FruitigerAero/stereo/${EVENT}.oga"
[ -f "$SOUND" ] || exit 0
if command -v pw-play >/dev/null 2>&1; then
  pw-play "$SOUND" >/dev/null 2>&1 & exit 0
elif command -v paplay >/dev/null 2>&1; then
  paplay "$SOUND" >/dev/null 2>&1 & exit 0
elif command -v canberra-gtk-play >/dev/null 2>&1; then
  canberra-gtk-play -f "$SOUND" >/dev/null 2>&1 & exit 0
fi
""", exe=True)

    mk(CHROOT/'etc/xdg/autostart')
    write(CHROOT/'etc/xdg/autostart/fruitiger-login-sound.desktop', """[Desktop Entry]
Type=Application
Name=Fruitiger Login Sound
Comment=Play Fruitiger OS login sound once per session
Exec=/usr/bin/fruitiger-login-sound
OnlyShowIn=KDE;
X-KDE-autostart-phase=2
X-KDE-StartupNotify=false
X-KDE-autostart-after=panel
Terminal=false
NoDisplay=true
""")

    # Plasma notifyrc override for common events
    # Place in /etc/xdg so it applies system-wide
    mk(CHROOT/'etc/xdg')
    # KNotify can pick up theme; also add some explicit notifyrcs
    mk(CHROOT/'usr/share/knotifications6')
    # device notifications
    write(CHROOT/'usr/share/knotifications6/fruitiger.notifyrc', """[Global]
IconName=fruitiger-os-logo
Comment=Fruitiger OS notifications

[Event/notification]
Name=Notification
Sound=notification
Action=Sound|Popup

[Event/warning]
Name=Warning
Sound=dialog-warning
Action=Sound|Popup

[Event/error]
Name=Error
Sound=dialog-error
Action=Sound|Popup
""")

def gen_hook():
    hook = r"""#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "==> Fruitiger OS hook: branding and system setup"

# --- OS identity ---
ln -sf /usr/lib/os-release /etc/os-release || true
echo "fruitiger-os" > /etc/hostname
printf "127.0.0.1\tlocalhost\n127.0.1.1\tfruitiger-os\n\n::1\tlocalhost ip6-localhost ip6-loopback\nff02::1\tip6-allnodes\nff02::2\tip6-allrouters\n" > /etc/hosts

# --- locale ---
if ! grep -q '^en_US.UTF-8 UTF-8' /etc/locale.gen 2>/dev/null; then
  echo 'en_US.UTF-8 UTF-8' >> /etc/locale.gen
fi
if ! grep -q '^ru_RU.UTF-8 UTF-8' /etc/locale.gen 2>/dev/null; then
  echo 'ru_RU.UTF-8 UTF-8' >> /etc/locale.gen
fi
locale-gen en_US.UTF-8 ru_RU.UTF-8 || locale-gen || true
update-locale LANG=en_US.UTF-8 || true

# --- live user (precreate so live-config does not mess it up) ---
if ! id fruitiger >/dev/null 2>&1; then
  groupadd -g 1000 fruitiger || true
  useradd -m -u 1000 -g 1000 -s /bin/bash -c "Fruitiger User" fruitiger || true
fi
echo "fruitiger:fruitiger" | chpasswd
usermod -aG sudo,audio,video,plugdev,netdev,bluetooth,cdrom,floppy,dip,lpadmin,scanner fruitiger || true
mkdir -p /home/fruitiger
chown -R fruitiger:fruitiger /home/fruitiger || true

# sudoers (live-config 0040-sudo will skip if this exists)
mkdir -p /etc/sudoers.d
echo "fruitiger ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/live
chmod 0440 /etc/sudoers.d/live

# --- skel/home defaults ---
mkdir -p /etc/skel/.config
# copy skel into existing home
rsync -a /etc/skel/ /home/fruitiger/ || cp -a /etc/skel/. /home/fruitiger/
chown -R fruitiger:fruitiger /home/fruitiger

# face icon
mkdir -p /usr/share/sddm/faces /var/lib/AccountsService/users /var/lib/AccountsService/icons
if [ -f /usr/share/sddm/faces/fruitiger.face.icon ]; then
  cp -f /usr/share/sddm/faces/fruitiger.face.icon /etc/skel/.face.icon || true
  cp -f /usr/share/sddm/faces/fruitiger.face.icon /home/fruitiger/.face.icon || true
  cp -f /usr/share/sddm/faces/fruitiger.face.icon /var/lib/AccountsService/icons/fruitiger || true
fi
cat > /var/lib/AccountsService/users/fruitiger << 'EOF'
[User]
Session=plasmax11
Icon=/var/lib/AccountsService/icons/fruitiger
SystemAccount=false
EOF
chmod 644 /var/lib/AccountsService/users/fruitiger || true

# --- desktop theme (overlay our glass panel on default) ---
if [ -d /usr/share/plasma/desktoptheme/default ]; then
  rm -rf /usr/share/plasma/desktoptheme/FruitigerAero
  cp -a /usr/share/plasma/desktoptheme/default /usr/share/plasma/desktoptheme/FruitigerAero
elif [ -d /usr/share/plasma/desktoptheme/breeze-light ]; then
  rm -rf /usr/share/plasma/desktoptheme/FruitigerAero
  cp -a /usr/share/plasma/desktoptheme/breeze-light /usr/share/plasma/desktoptheme/FruitigerAero
fi
if [ -d /usr/share/fruitiger-os/theme/desktoptheme/FruitigerAero ]; then
  cp -av /usr/share/fruitiger-os/theme/desktoptheme/FruitigerAero/. /usr/share/plasma/desktoptheme/FruitigerAero/
fi

# --- Plymouth ---
if command -v plymouth-set-default-theme >/dev/null 2>&1; then
  plymouth-set-default-theme fruitiger-aero || true
fi
if [ -f /etc/plymouth/plymouthd.conf ]; then
  mkdir -p /etc/plymouth
  printf "[Daemon]\nTheme=fruitiger-aero\nShowDelay=0\nDeviceTimeout=8\n" > /etc/plymouth/plymouthd.conf
fi

# --- GRUB theme ---
if [ -f /usr/share/grub/themes/fruitiger/theme.txt ]; then
  mkdir -p /etc/default/grub.d
  cat > /etc/default/grub.d/50-fruitiger.cfg << 'EOF'
GRUB_DISTRIBUTOR="Fruitiger OS"
GRUB_THEME="/usr/share/grub/themes/fruitiger/theme.txt"
GRUB_BACKGROUND="/usr/share/grub/themes/fruitiger/background.png"
GRUB_GFXMODE=1920x1080,1280x1024,1024x768,auto
GRUB_GFXPAYLOAD_LINUX=keep
GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"
GRUB_TIMEOUT=5
EOF
fi

# --- SDDM ---
mkdir -p /etc/sddm.conf.d
cat > /etc/sddm.conf.d/00-fruitiger.conf << 'EOF'
[Theme]
Current=FruitigerAero

[General]
DisplayServer=x11
Numlock=on

[Users]
DefaultPath=/usr/local/bin:/usr/bin:/bin:/usr/local/games:/usr/games
MinimumUid=1000
MaximumUid=60000
RememberLastUser=true
RememberLastSession=true
EOF
mkdir -p /var/lib/sddm
cat > /var/lib/sddm/state.conf << 'EOF'
[Last]
Session=/usr/share/xsessions/plasmax11.desktop
User=fruitiger
EOF

# --- services ---
systemctl set-default graphical.target || true
systemctl enable sddm.service || true
systemctl enable NetworkManager.service || true
systemctl enable bluetooth.service || true
systemctl enable systemd-timesyncd.service || true

# --- PipeWire user services (mask pulseaudio leftovers) ---
# PipeWire is socket/user activated via packages on Debian, nothing destructive here.

# --- update caches ---
if command -v fc-cache >/dev/null 2>&1; then fc-cache -f || true; fi
if command -v update-icon-caches >/dev/null 2>&1; then update-icon-caches /usr/share/icons/hicolor || true; fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  for d in /usr/share/icons/*; do [ -d "$d" ] && gtk-update-icon-cache -f -q "$d" || true; done
fi
if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database /usr/share/applications || true; fi
if command -v kbuildsycoca6 >/dev/null 2>&1; then echo "kbuildsycoca6 will run on first session"; fi

# --- Calamares desktop icon on live desktop ---
mkdir -p /etc/skel/Desktop /home/fruitiger/Desktop
cp -f /usr/share/applications/fruitiger-installer.desktop /etc/skel/Desktop/ || true
cp -f /usr/share/applications/fruitiger-installer.desktop /home/fruitiger/Desktop/ || true
chmod +x /home/fruitiger/Desktop/fruitiger-installer.desktop || true
chown -R fruitiger:fruitiger /home/fruitiger/Desktop || true

# --- cleanup unwanted Debian branding leftovers in common places ---
# keep package-managed files intact; only tweak obvious text files
if [ -f /etc/debian_version ]; then :; fi

# --- update initramfs with plymouth ---
if command -v update-initramfs >/dev/null 2>&1; then
  update-initramfs -u -k all || update-initramfs -u || true
fi

echo "==> Fruitiger OS hook complete"
"""
    p = CFG/'hooks/normal/0500-fruitiger.hook.chroot'
    write(p, hook, exe=True)

def gen_build_script():
    # convenience script to sync and build
    script = r"""#!/bin/bash
set -euo pipefail
ROOT=/home/alexius/Projects/fruos
SRC="$ROOT/fruitiger-os"
WORK="$ROOT/work/lb-fruitiger"
LOG="$ROOT/logs/build-$(date +%Y%m%d-%H%M%S).log"
mkdir -p "$ROOT/logs" "$ROOT/release"

# sync config
rm -rf "$WORK/config" "$WORK/auto"
mkdir -p "$WORK"
cp -a "$SRC/auto" "$WORK/auto"
cp -a "$SRC/config" "$WORK/config"
chmod +x "$WORK/auto/config"
find "$WORK/config/hooks" -type f -name '*.hook.*' -exec chmod +x {} \;

echo "== syncing done ==" | tee -a "$LOG"
echo "== starting lb build in podman ==" | tee -a "$LOG"

podman run --rm --privileged --security-opt seccomp=unconfined \
  -v "$ROOT:/work" -w /work/work/lb-fruitiger fruos-builder:13 bash -lc '
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
printf "Types: deb\nURIs: http://mirror.yandex.ru/debian\nSuites: trixie\nComponents: main contrib non-free non-free-firmware\nEnabled: yes\n" > /etc/apt/sources.list.d/all.sources
rm -f /etc/apt/sources.list.d/debian.sources
apt-get update
apt-get install -y --no-install-recommends live-build ca-certificates
cd /work/work/lb-fruitiger
lb clean --purge || true
rm -rf config .build || true
cp -a /work/fruitiger-os/auto auto
cp -a /work/fruitiger-os/config config
chmod +x auto/config
find config/hooks -type f -exec chmod +x {} \;
lb config
lb build
' 2>&1 | tee -a "$LOG"

echo "== build exit $? ==" | tee -a "$LOG"
ls -lh "$WORK"/*.iso "$WORK"/*.hybrid.iso 2>/dev/null | tee -a "$LOG" || true
"""
    p = ROOT/'scripts/build.sh'
    write(p, script, exe=True)

def main():
    print('gen_auto_config'); gen_auto_config()
    print('gen_package_lists'); gen_package_lists()
    print('gen_os_release'); gen_os_release()
    print('gen_sddm'); gen_sddm()
    print('gen_plymouth'); gen_plymouth()
    print('gen_calamares'); gen_calamares()
    print('gen_kvantum'); gen_kvantum()
    print('gen_color_scheme'); gen_color_scheme()
    print('gen_gtk'); gen_gtk()
    print('gen_plasma_theme'); gen_plasma_theme()
    print('gen_lnf'); gen_lnf()
    print('gen_skel'); gen_skel()
    print('gen_sounds_and_scripts'); gen_sounds_and_scripts()
    print('gen_hook'); gen_hook()
    print('gen_build_script'); gen_build_script()
    print('DONE')

if __name__ == '__main__':
    main()
