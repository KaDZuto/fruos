# Fruitiger OS 1.0 Aero Edition - Test Report

## Build
- [x] ISO built successfully (`lb build` exit 0).
- [x] ISO exists: `release/Fruitiger-OS-1.0-Aero-amd64.iso` (1.8G).
- [x] SHA256 generated: `release/SHA256SUMS.txt`.

## Automated/observed checks in this session
- [x] QEMU launched with the built ISO (UEFI OVMF, KVM, virtio VGA, GTK display) on host display.
- [ ] Full graphical boot verification to Plasma desktop was not fully automated in this session (GUI opened for manual confirmation).
- [ ] Calamares install to a separate virtual disk was not fully executed in this session.
- [ ] Post-install reboot verification was not executed in this session.

## What was configured (source-level)
- Branding: os-release/lsb-release/hostname/issue/motd/GRUB/SDDM/Plymouth/Calamares.
- KDE Plasma 6 + SDDM + Kvantum + custom Fruitiger Aero color scheme/GTK theme/desktop theme/LNF.
- KWin effects enabled in skel config (blur, translucency, wobbly, magic lamp, fade/scale/slide, overview, etc.).
- Custom original sound theme (FruitigerAero) + login sound autostart script.
- Custom wallpapers/icons/logo/boot assets.
- Calamares configured with Fruitiger branding and live-user removal/module sequence.

## Known / to verify manually in VM
- Confirm SDDM theme renders correctly and login works (fruitiger / fruitiger).
- Confirm Plasma session uses Fruitiger Aero look-and-feel, panel, widgets, wallpaper.
- Confirm audio playback (login sound/notifications) in VM audio setup.
- Run Calamares install on a clean virtual disk, reboot, verify installed system.

## Artifacts
- `release/Fruitiger-OS-1.0-Aero-amd64.iso`
- `release/SHA256SUMS.txt`
- `release/BUILD-INFO.txt`
- `release/TEST-REPORT.md`
- `logs/build-main.log`
- `fruitiger-os/` (source)
