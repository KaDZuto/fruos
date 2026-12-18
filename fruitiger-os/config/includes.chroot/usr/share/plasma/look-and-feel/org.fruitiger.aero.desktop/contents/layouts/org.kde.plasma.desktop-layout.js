loadTemplate("org.kde.plasma.desktop.defaultPanel")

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
