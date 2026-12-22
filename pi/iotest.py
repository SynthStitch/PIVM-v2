#!/usr/bin/env python3
"""PIVM front-panel IO test, shown on the HDMI screen.
Start from SSH:  openvt -s -c 2 -- /usr/local/bin/iotest      (or type `iotest` at the console)
Button A cycles the RGB LED, button B plays an L/R speaker test, q quits.
ponytail: reads GPIO through /dev/gpiomem (stdlib only, no gpiozero install); Pi 4 only."""
import curses, mmap, os, struct, subprocess, threading, time

IN = [('Toggle 1', 5, 29), ('Toggle 2', 6, 31), ('Toggle 3', 13, 33), ('PWR toggle', 3, 5),
      ('Button A', 17, 11), ('Button B', 27, 13), ('Encoder A', 23, 16), ('Encoder B', 24, 18)]
LED = {'R': 12, 'G': 16, 'B': 20}
COLOURS = [('off', ''), ('red', 'R'), ('green', 'G'), ('blue', 'B'), ('white', 'RGB')]
LED_BRIGHT = 0.15   # ponytail: software PWM ~150 Hz, tune here (0..1); bigger resistors are the flicker-free fix
QUAD = {(0, 1): 1, (1, 3): 1, (3, 2): 1, (2, 0): 1, (1, 0): -1, (3, 1): -1, (2, 3): -1, (0, 2): -1}


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


def quad_step(prev, now):
    return QUAD.get((prev, now), 0)


class Gpio:
    def __init__(self):
        sh('pinctrl set %s ip pu' % ','.join(str(g) for _, g, _ in IN))
        sh('pinctrl set %s op dl' % ','.join(str(g) for g in LED.values()))
        fd = os.open('/dev/gpiomem', os.O_RDWR | os.O_SYNC)
        self.m = mmap.mmap(fd, 4096)

    def level(self, g):
        return struct.unpack_from('<I', self.m, 0x34)[0] >> g & 1

    def led(self, names):
        on = sum(1 << LED[n] for n in names)
        off = sum(1 << g for g in LED.values()) & ~on
        if off: struct.pack_into('<I', self.m, 0x28, off)   # GPCLR0
        if on: struct.pack_into('<I', self.m, 0x1C, on)     # GPSET0


def audio_test(status):
    card = 'Headphones' if 'Headphones' in sh('aplay -l') else None
    if not card:
        status[0] = 'no analog audio: add dtparam=audio=on to config.txt and reboot'
        return
    status[0] = 'playing: front left, front right ...'
    sh('speaker-test -D plughw:%s -c2 -t wav -l1' % card)
    status[0] = 'audio test done'


def main(scr):
    curses.curs_set(0); scr.nodelay(True)
    io = Gpio()
    enc = 0; ab = (io.level(23) << 1) | io.level(24)
    prev = {g: io.level(g) for _, g, _ in IN}
    presses = {17: 0, 27: 0}; ci = 0; tick = 0; audio = ['press button B']; sysline = ''; t_sys = t_draw = 0
    while True:
        lv = {g: io.level(g) for _, g, _ in IN}
        now = (lv[23] << 1) | lv[24]
        if now != ab: enc += quad_step(ab, now); ab = now
        for g in (17, 27):
            if prev[g] and not lv[g]:
                presses[g] += 1
                if g == 17: ci = (ci + 1) % len(COLOURS)
                elif not audio[0].startswith('playing'): threading.Thread(target=audio_test, args=(audio,), daemon=True).start()
        prev = lv
        tick = (tick + 1) % 10
        io.led(COLOURS[ci][1] if tick < LED_BRIGHT * 10 else '')
        t = time.monotonic()
        if t - t_sys > 2:
            sysline = '%s   %s' % (sh('vcgencmd measure_temp'), sh('vcgencmd get_throttled')); t_sys = t
        if t - t_draw > 0.05:
            io.led('')   # keep the LED off while curses redraws
            scr.erase()
            scr.addstr(0, 0, 'PIVM IO TEST      q = quit', curses.A_BOLD)
            for i, (name, g, pin) in enumerate(IN):
                active = lv[g] == 0
                extra = '  presses %d' % presses[g] if g in presses else ''
                scr.addstr(2 + i, 0, '%-11s GPIO%-2d pin %-2d ' % (name, g, pin))
                scr.addstr(' %-12s' % ('LOW (closed)' if active else 'high (open)'), curses.A_REVERSE if active else 0)
                scr.addstr(extra)
            scr.addstr(11, 0, 'Encoder count  %+d  (detents ~ %+d)' % (enc, round(enc / 4)), curses.A_BOLD)
            scr.addstr(12, 0, 'RGB LED        %-6s at %d%% (button A cycles)' % (COLOURS[ci][0], LED_BRIGHT * 100))
            scr.addstr(13, 0, 'Audio          %s' % audio[0][:70])
            scr.addstr(15, 0, sysline[:78])
            scr.refresh(); t_draw = t
        k = scr.getch()
        if k in (ord('q'), ord('Q')): break
        time.sleep(0.0005)
    io.led('')


if __name__ == '__main__':
    assert [quad_step(a, b) for a, b in ((0, 1), (1, 3), (3, 2), (2, 0))] == [1] * 4
    assert quad_step(1, 0) == -1 and quad_step(0, 3) == 0
    os.environ.setdefault('TERM', 'linux')
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
