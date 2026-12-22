#!/bin/sh
# PIVM rice (skynet): red-on-black palette everywhere, scanline wallpaper, SKYNET neofetch logo, pyramid-eye sigil,
# top bar with workspaces, translucent borderless tiles via `rice` (neofetch | cava / btop).
# Run on the Pi as root from this folder: sh rice.sh   (re-runnable)
# Needs: apt install --no-install-recommends picom neofetch btop cava python3-gi python3-gi-cairo gir1.2-gtk-3.0
set -e
U=dietpi; H=/home/$U; C=$H/.config
WALL=${1:-plain}                                       # plain (dark, lets the sigil stand out) | sepia (old chrome wall)
install -Dm644 pivm-wall-$WALL.png /usr/local/share/pivm/pivm-wall.png
install -Dm644 logo.txt /usr/local/share/pivm/logo.txt
install -Dm644 skynet-screen.bin /usr/local/share/pivm/skynet-screen.bin     # menu pixel layer (make_banner.py)
install -Dm644 skynet-fetch.png /usr/local/share/pivm/skynet-fetch.png       # desktop fetch tile art
install -Dm755 banner /usr/local/bin/banner
install -Dm755 rice /usr/local/bin/rice
install -Dm755 sigil /usr/local/bin/sigil
install -Dm644 sigil.txt /usr/local/share/pivm/sigil.txt
install -Dm755 sigil-ascii /usr/local/bin/sigil-ascii
install -Dm644 pivm.vtrgb /etc/pivm/pivm.vtrgb        # console: 0 bg, 3 ochre (menu bar), 7 parchment
install -Dm644 themerc $H/.themes/PIVM/openbox-3/themerc
install -Dm644 panel $C/lxpanel/LXDE/panels/panel
install -Dm644 btop.theme $C/btop/themes/pivm.theme
install -Dm644 cava.conf $C/cava/config
setvtrgb /etc/pivm/pivm.vtrgb

# desktop
f=$C/pcmanfm/LXDE/desktop-items-0.conf
sed -i 's|^wallpaper_mode=.*|wallpaper_mode=crop|; s|^wallpaper=.*|wallpaper=/usr/local/share/pivm/pivm-wall.png|;
        s|^desktop_bg=.*|desktop_bg=#0a0202|; s|^desktop_fg=.*|desktop_fg=#e0d0d0|; s|^desktop_shadow=.*|desktop_shadow=#000000|' $f

sed -i 's|^show_trash=.*|show_trash=0|' $f
find $H/Desktop -maxdepth 1 -type l -name '*.desktop' -delete 2>/dev/null || true   # clean desktop: drop launcher links

# openbox: theme, 4 workspaces, tile rules for the `rice` windows (between markers, re-runnable)
o=$C/openbox/lxde-rc.xml
sed -i '/<theme>/,/<\/theme>/ s|^  <name>.*</name>|  <name>PIVM</name>|; s|<number>[0-9]*</number>|<number>4</number>|' $o   # 2-space indent = theme name only, not the font <name>s
sed -i '/<!-- PIVM-RICE -->/,/<!-- \/PIVM-RICE -->/d' $o
sed -i 's|<applications>|&\
<!-- PIVM-RICE -->\
<application title="rice-*"><decor>no</decor></application>\
<application title="pivm-sigil"><decor>no</decor><layer>above</layer><focus>no</focus><skip_taskbar>yes</skip_taskbar><skip_pager>yes</skip_pager></application>\
<application title="rice-fetch"><position force="yes"><x>6</x><y>28</y></position><size><width>408</width><height>238</height></size></application>\
<application title="rice-viz"><position force="yes"><x>6</x><y>272</y></position><size><width>408</width><height>202</height></size></application>\
<application title="rice-top"><position force="yes"><x>420</x><y>28</y></position><size><width>374</width><height>446</height></size></application>\
<!-- /PIVM-RICE -->|' $o

# Super+P launches the rice layout (between markers, re-runnable; Super+R is LXDE's Run dialog)
sed -i '/<!-- PIVM-KEY -->/,/<!-- \/PIVM-KEY -->/d' $o
sed -i 's|<keyboard>|&\
<!-- PIVM-KEY -->\
<keybind key="W-p"><action name="Execute"><command>/usr/local/bin/rice</command></action></keybind>\
<!-- /PIVM-KEY -->|' $o   # markers on their own lines: a sed range never ends on its start line

# GTK3 dark (Chromium etc.)
mkdir -p $C/gtk-3.0
printf '[Settings]\ngtk-application-prefer-dark-theme=1\ngtk-font-name=DejaVu Sans Condensed 10\n' > $C/gtk-3.0/settings.ini

# terminal: translucent red-black, small font so btop fits its tile
t=$C/lxterminal/lxterminal.conf
sed -i '/^bgalpha=/d; /^palette_color_/d' $t
sed -i 's|^fontname=.*|fontname=DejaVu Sans Mono 8|; s|^bgcolor=.*|bgcolor=rgba(10,2,2,0.80)|; s|^fgcolor=.*|fgcolor=rgb(224,208,208)|' $t
sed -i '/^fgcolor=/r lxterminal-palette.conf' $t
grep -q '^hidemenubar=' $t && sed -i 's|^hidemenubar=.*|hidemenubar=true|' $t || sed -i '/^fgcolor=/a hidemenubar=true' $t
grep -q '^hidescrollbar=' $t && sed -i 's|^hidescrollbar=.*|hidescrollbar=true|' $t || sed -i '/^fgcolor=/a hidescrollbar=true' $t

# btop: skynet theme, see-through background
mkdir -p $C/btop
[ -f $C/btop/btop.conf ] || printf 'color_theme = "pivm"\ntheme_background = False\nupdate_ms = 1500\nshown_boxes = "cpu proc"\n' > $C/btop/btop.conf
sed -i '/^color_theme = /d; /^theme_background = /d; /^shown_boxes = /d' $C/btop/btop.conf
printf 'color_theme = "pivm"\ntheme_background = False\nshown_boxes = "cpu proc"\n' >> $C/btop/btop.conf   # tall narrow tile: cpu + processes

# compositor for real transparency; xrender backend = no GL, light on the Pi
mkdir -p $C/autostart
printf '[Desktop Entry]\nType=Application\nName=picom\nExec=picom --backend xrender --no-vsync\n' > $C/autostart/picom.desktop

chown -R $U:$U $C $H/.themes
echo riced
