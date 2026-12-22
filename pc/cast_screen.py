"""Stream this PC's main screen to the PIVM Pi (menu -> PC Screen). ffmpeg grabs the primary monitor, scales it to the
Pi's 800 px width and encodes JPEG frames; each frame goes to the Pi as 4-byte length + JPEG after the study token.
Retries until the Pi's PC Screen is open. Ctrl+C to stop.   Run: python cast_screen.py [fps]
StudySender's CAST SCREEN button runs main() in a thread with its own stop event.
Capture: Windows = ddagrab. Linux Wayland = grim (one screenshot per frame) or else wf-recorder, on one output: $PIVM_CAST_OUTPUT,
else the focused output (niri / sway). Linux X11 = ffmpeg x11grab of the whole screen.
Pi host: ssh alias $PIVM_PI (default rpi2), set up in ~/.ssh/config."""
import json, os, shutil, socket, struct, subprocess, sys, threading, time

FPS = int(sys.argv[1]) if len(sys.argv) > 1 and __name__ == '__main__' else 10
PORT, QUALITY = 5152, 6           # ffmpeg -q:v: 2 = best/biggest, 31 = worst. ponytail: fixed, lower it on a fast network
QUIET = 0x08000000 if os.name == 'nt' else 0   # CREATE_NO_WINDOW: no console flashes when run from StudySender.exe
PI = os.environ.get('PIVM_PI', 'rpi2')
ENCODE = ['-vf', 'scale=800:-2:flags=bicubic', '-q:v', str(QUALITY), '-f', 'image2pipe', '-vcodec', 'mjpeg', 'pipe:1']


def ssh(*args):
    return subprocess.run(['ssh', *args], capture_output=True, text=True, creationflags=QUIET).stdout


def wayland_output():                # which monitor to cast on Wayland: env, else the focused one
    if os.environ.get('PIVM_CAST_OUTPUT'): return os.environ['PIVM_CAST_OUTPUT']
    try:
        if shutil.which('niri'):
            return json.loads(subprocess.run(['niri', 'msg', '--json', 'focused-output'], capture_output=True, text=True).stdout)['name']
        if shutil.which('swaymsg'):
            outs = json.loads(subprocess.run(['swaymsg', '-t', 'get_outputs', '-r'], capture_output=True, text=True).stdout)
            return next(o['name'] for o in outs if o.get('focused'))
    except (ValueError, KeyError, TypeError, StopIteration):
        pass
    return None                      # grim: all outputs; wf-recorder: first one


def capture(fps):
    """Start the capture; returns (ffmpeg process whose stdout is MJPEG, list of all processes to kill)."""
    if os.name == 'nt':              # ddagrab = Desktop Duplication on the GPU; gdigrab (BitBlt of the whole 4K desktop) lagged games
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'ddagrab=output_idx=0:framerate=%d,hwdownload,format=bgra' % fps,
                              *ENCODE], stdout=subprocess.PIPE, creationflags=QUIET)
        return p, [p]
    if not os.environ.get('WAYLAND_DISPLAY'):    # X11
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-f', 'x11grab', '-framerate', str(fps), '-i', os.environ.get('DISPLAY', ':0'),
                              *ENCODE], stdout=subprocess.PIPE)
        return p, [p]
    out = wayland_output()
    if shutil.which('grim'):         # one screenshot per frame, paced to fps, fed to one ffmpeg
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-f', 'image2pipe', '-vcodec', 'ppm', '-framerate', str(fps), '-i', 'pipe:0',
                              *ENCODE], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        def feed():
            nxt = time.monotonic()
            try:
                while p.poll() is None:
                    shot = subprocess.run(['grim', *(['-o', out] if out else []), '-t', 'ppm', '-'], capture_output=True).stdout
                    if not shot: break
                    p.stdin.write(shot); p.stdin.flush()
                    nxt = max(nxt + 1 / fps, time.monotonic()); time.sleep(max(0, nxt - time.monotonic()))
            except (OSError, ValueError):
                pass
        threading.Thread(target=feed, daemon=True).start()
        return p, [p]
    if shutil.which('wf-recorder'):  # wlr-screencopy stream, scaled down before it leaves wf-recorder -> raw frames over the pipe are small
        w = subprocess.Popen(['wf-recorder', '-y', *(['-o', out] if out else []), '-r', str(fps), '-F', 'scale=800:-2', '-c', 'rawvideo',
                              '-x', 'bgr0', '-m', 'nut', '-f', '/dev/stdout'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-f', 'nut', '-i', 'pipe:0', *ENCODE], stdin=w.stdout, stdout=subprocess.PIPE)
        w.stdout.close()
        return p, [w, p]
    raise RuntimeError('no Wayland screen grabber: install grim (or wf-recorder)')


def frames(p):                     # split ffmpeg's MJPEG byte stream into JPEGs (FFD8 ... FFD9; FF is stuffed inside)
    buf = b''
    while chunk := p.stdout.read(65536):
        buf += chunk
        while (e := buf.find(b'\xff\xd9')) >= 0:
            s = buf.find(b'\xff\xd8')
            if 0 <= s < e: yield buf[s:e + 2]
            buf = buf[e + 2:]


def main(stop=threading.Event(), say=print, fps=FPS):
    token = ssh(PI, 'cat /etc/pivm/study.token').strip()
    if not token: return say('cast: Pi not reachable (ssh %s)' % PI)
    host = next(l.split()[1] for l in ssh('-G', PI).splitlines() if l.startswith('hostname '))
    say('cast: main screen @ %d fps -> %s' % (fps, host))
    while not stop.is_set():
        try:
            conn = socket.create_connection((host, PORT), 3); conn.settimeout(10)
        except OSError:
            say('cast: waiting, open PC Screen on the Pi'); stop.wait(3); continue
        conn.sendall(token.encode() + b'\n'); say('cast: streaming')
        p, procs = capture(fps)
        try:
            for jpg in frames(p):
                if stop.is_set(): break
                conn.sendall(struct.pack('>I', len(jpg)) + jpg)
        except OSError:
            say('cast: Pi closed the screen')
        finally:
            for q in procs: q.kill(); q.wait()
            conn.close()


if __name__ == '__main__':
    assert list(frames(type('P', (), {'stdout': __import__('io').BytesIO(b'x\xff\xd8ab\xff\xd9\xff\xd8c\xff\xd9')})())) == [b'\xff\xd8ab\xff\xd9', b'\xff\xd8c\xff\xd9']
    try: main()
    except KeyboardInterrupt: pass
