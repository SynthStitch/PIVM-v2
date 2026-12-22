"""PC side of the PIVM study deck. Captures what the PC is playing (speaker loopback), streams it to the Pi's
study port, and turns the transcript the Pi sends back into notes with `claude -p` (your Claude subscription).
The Pi only accepts while toggle 1 is ON and its Study screen is open; until then this waits and retries.
When the Pi drops the link (toggle OFF): final Notion-style notes + web-researched sources become a page in an
Obsidian-style vault, Documents/Study/<Course>/<date> <topic>.md (frontmatter + linked from <Course>/<Course>.md),
a copy goes to the Pi screen, and the vault is committed + pushed if it is a git repo with a remote.
Notion (through `claude -p` + the Notion MCP server, name `notion`): the course is the child page of $PIVM_NOTION_PAGE (default
WGU) with the course's name. During a session the transcript fills <Course>/Transcripts/<date time>; at the end Claude files the
notes onto the course's topic sub-pages (an existing topic page when one fits, else a new one) with a link to the transcript.
UI: sender.html (same frosted-glass-over-the-lake style as the Pi; assets/ = video, poster, fonts) in an Edge app window (Linux: Chromium/Chrome/Brave/Edge app window, else the
default browser); closing it quits.   Run: python study_sender.py   Pi host: ssh alias $PIVM_PI (default rpi2)"""
import datetime, http.server, json, os, re, shutil, socket, subprocess, sys, threading, time
import numpy as np, soundcard as sc
import cast_screen

PORT, RATE, UI_PORT = 5151, 16000, 8766
EVERY = 300                               # rolling notes every 5 min of new transcript
NOTION_EVERY = 120                        # transcript -> Notion page every 2 min (each push is one `claude -p` run)
CHUNK = 6000                              # max characters of transcript per Notion append
NOTION_ROOT = os.environ.get('PIVM_NOTION_PAGE', 'WGU')     # Notion page (title or URL) whose child pages are the courses; '' = off
URL_RE = r'https://[\w.]*notion\.(?:so|com|site)/[^\s)>\]"]+'
NOTION_TOOLS = ','.join('mcp__notion__notion-' + t for t in ('search', 'fetch', 'create-pages', 'update-page'))   # no deletes


def documents():                          # ~/Documents, or the XDG Documents folder on Linux
    if os.name != 'nt' and shutil.which('xdg-user-dir'):
        d = subprocess.run(['xdg-user-dir', 'DOCUMENTS'], capture_output=True, text=True).stdout.strip()
        if d and d != os.path.expanduser('~'): return d
    return os.path.join(os.path.expanduser('~'), 'Documents')


OUT = os.path.join(documents(), 'Study')
NOTES = '/var/lib/pivm/study/notes.txt'
POMO = '/var/lib/pivm/pomo.json'           # pomodoro lengths, read live by the Pi's study deck
HERE = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))   # bundled files when frozen
QUIET = 0x08000000 if os.name == 'nt' else 0                                   # CREATE_NO_WINDOW for ssh/claude
PI = os.environ.get('PIVM_PI', 'rpi2')

ROLLING = """You are a study buddy. Running notes so far:
{notes}

The newest lecture/video transcript is on stdin. Update the notes for a tiny 55-column screen:
up to 8 short bullet lines of key points, then 'Terms:' with 1-line definitions, then 'Quiz:' with 2 questions.
Plain text, no markdown, every line under 55 characters. Output only the notes."""
FINAL = """The full transcript of a study session is on stdin (lecture/video audio, may have transcription errors).
Write Notion-style study notes in Markdown: '# <topic>', '## Summary' (one paragraph), '## Key points',
'## Terms', '## Quiz' (5 questions, answers in a collapsed list at the end). Then '## Sources': use web search to
find 3-6 reputable sources on the main topics (textbooks, papers, university or official docs), each as
'- [title](url): one line on why it helps'. Only list URLs you actually found. Output only the Markdown."""

ST = {'pomo': {'focus': 25, 'break': 5, 'long': 15, 'every': 4}, 'claude': True, 'course': '', 'courses': [], 'status': 'starting', 'msg': '', 'speaker': '', 'addr': '', 'level': 0.0, 'lines': [], 'notes': '', 'saved': [], 'cast': False}
casting = threading.Event()                       # set = stop the cast
seen = {'poll': None, 'busy': 0}
VERSION = '%d' % max(os.path.getmtime(os.path.join(HERE, f)) for f in (os.path.basename(__file__), 'sender.html')
                     if os.path.exists(os.path.join(HERE, f)))      # code + page date: a newer launch replaces an older copy


def log(msg):
    ST['msg'] = msg
    if sys.stdout: print(msg, flush=True)


def run(cmd, data=None, timeout=60):
    return subprocess.run(cmd, input=data, capture_output=True, text=True, encoding='utf-8', timeout=timeout, creationflags=QUIET)


def ssh(cmd, data=None):
    return run(['ssh', PI, cmd], data).stdout


def open_path(target):                             # file, folder or URL in the system's default app
    if os.name == 'nt': os.startfile(target)
    else: subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pi_act(word):                                  # what Claude is doing -> the Pi study cat's pose ('' = nothing)
    # ponytail: one status word, last writer wins; overlapping jobs (Notion + notes) can blank each other early
    threading.Thread(target=lambda: run(['ssh', '-o', 'ConnectTimeout=3', '-o', 'BatchMode=yes', PI,
                                         'mkdir -p /run/pivm && echo %s > /run/pivm/claude' % (word or '-')], timeout=15), daemon=True).start()


def claude(prompt, text, tools=None, act='think'):
    pi_act(act)
    try: r = run(['claude', '-p', prompt] + (['--allowedTools', tools] if tools else []), text, 900)
    except subprocess.TimeoutExpired: pi_act('dizzy'); return '(claude timed out)'
    pi_act('' if r.stdout.strip() else 'dizzy')
    return r.stdout.strip() or ('(claude failed: %s)' % r.stderr.strip()[:200])


def clean(name):                                   # safe folder / file name for something new (trimmed again after the cut)
    return re.sub(r'[<>:"/\\|?*#^\[\]]', '', name).strip(' .')[:60].strip(' .')


def existing(name):                                # an existing course / page name, exactly as on disk (never re-cleaned:
    name = str(name or '')                         # saved pages can be longer than 60 or end in a space); vpath keeps it in the vault
    if re.search(r'[/\\\0]', name) or name in ('.', '..'): raise ValueError('bad name')
    return name


def courses():
    os.makedirs(OUT, exist_ok=True)
    ST['courses'] = sorted(d for d in os.listdir(OUT) if os.path.isdir(os.path.join(OUT, d)) and not d.startswith('.'))
    ST['saved'] = sorted((f for f in os.listdir(os.path.join(OUT, ST['course'])) if f.endswith('.md') and f != ST['course'] + '.md'),
                         reverse=True)[:5] if ST['course'] and os.path.isdir(os.path.join(OUT, ST['course'])) else []


def set_course(name):
    ST['course'] = clean(name)
    if ST['course']: os.makedirs(os.path.join(OUT, ST['course']), exist_ok=True)
    cfg_set('course', ST['course']); courses()


CFG = threading.Lock()


def cfg():                                         # .pivm.json in the vault (gitignored): course + cached Notion page URLs
    try: return json.load(open(os.path.join(OUT, '.pivm.json'), encoding='utf-8'))
    except (OSError, ValueError): return {}


def cfg_set(key, value):
    with CFG:
        d = cfg(); d[key] = value
        json.dump(d, open(os.path.join(OUT, '.pivm.json'), 'w', encoding='utf-8'), indent=1)


def page(md, course, start, minutes, text):
    """Write one session page + link it from the course home page. Returns the path."""
    topic = next((l[2:].strip() for l in md.splitlines() if l.startswith('# ')), '') or 'Session'
    folder = os.path.join(OUT, course or 'Inbox'); os.makedirs(folder, exist_ok=True)
    name = '%s %s' % (start.strftime('%Y-%m-%d'), clean(topic))
    if os.path.exists(os.path.join(folder, name + '.md')): name += start.strftime(' %H%M')
    front = '---\ncourse: "%s"\ndate: %s\nstarted: "%s"\nminutes: %d\ntags: [study, %s]\n---\n\n' % (
        course or 'Inbox', start.strftime('%Y-%m-%d'), start.strftime('%H:%M'), minutes, re.sub(r'\W+', '-', (course or 'inbox').lower()).strip('-'))
    path = os.path.join(folder, name + '.md')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(front + md + '\n\n---\n## Transcript\n\n' + '\n\n'.join(text) + '\n')
    home = os.path.join(folder, os.path.basename(folder) + '.md')
    if not os.path.exists(home): open(home, 'w', encoding='utf-8').write('# %s\n\nSessions, newest last.\n\n' % os.path.basename(folder))
    open(home, 'a', encoding='utf-8').write('- [[%s]] · %d min\n' % (name, minutes))
    return path


def git_pull():                                     # sessions saved on the other OS (dual boot): rebase ours on top
    if not os.path.isdir(os.path.join(OUT, '.git')): return True
    try: r = run(['git', '-C', OUT, 'pull', '-q', '--rebase', '--autostash'], timeout=120)
    except subprocess.TimeoutExpired: log('vault pull timed out'); return False
    if r.returncode: run(['git', '-C', OUT, 'rebase', '--abort']); log('vault pull failed: %s' % r.stderr.strip()[:80])
    return r.returncode == 0


git_lock = threading.Lock()                         # one git run at a time (habit clicks + session saves)


def git_sync(msg):                                  # vault -> private GitHub repo, if set up (git init + remote)
    if not os.path.isdir(os.path.join(OUT, '.git')): return
    with git_lock:
        run(['git', '-C', OUT, 'add', '-A']); run(['git', '-C', OUT, 'commit', '-q', '-m', msg])
        git_pull(); pi_act('upload')
        r = run(['git', '-C', OUT, 'push', '-q'], timeout=120)
        pi_act('' if r.returncode == 0 else 'dizzy')
    log('pushed to GitHub' if r.returncode == 0 else 'saved (push failed: %s)' % r.stderr.strip()[:80])


def host():
    for line in run(['ssh', '-G', PI]).stdout.splitlines():
        if line.startswith('hostname '): return line.split()[1]


NOTION_ROOT_FIND = """Use the Notion tools. Search for the Notion page titled "{root}" and reply with only its URL, or NONE if there is none."""
NOTION_COURSE = """Use the Notion tools. Fetch the Notion page {root} and look at its child pages (do not use search: it lags).
If one is titled "{course}" (ignore case and spacing), that is the course page; otherwise create a child page titled "{course}"
under {root}. Then fetch the course page: if it has a child page titled "Transcripts" use it, otherwise create it under the course page.
Reply with exactly two lines: COURSE <course page URL> and TRANSCRIPTS <Transcripts page URL>."""
NOTION_NEW = """Use the Notion tools. Create an empty page titled "{title}" under the Notion page {parent}. Reply with only its URL."""
NOTION_ADD = """Use the Notion tools. Append the text on stdin to the very end of the Notion page {url} as plain paragraphs,
word for word. Change nothing else. Reply with only OK."""
NOTION_FINAL = """Use the Notion tools. The Markdown on stdin is the study notes of one session ({date}) of the course "{course}",
whose Notion page is {course_url}. The session's full transcript is the Notion page {transcript_url}.
1. Fetch the course page and look at its child pages (do not use search). "Transcripts" is not a topic page. Never edit or move
   any existing page except to append to a topic page as below.
2. Pick the topic page these notes belong to: an existing child page whose subject matches, else create a new child page of the
   course page with a short topic title (2-5 words, like an exam domain or chapter name). Split the notes over several topic
   pages only if the session clearly covered several separate topics.
3. Append the Markdown to the end of each chosen topic page exactly as given (it starts with its own dated heading; keep
   lists, tables, toggles and links), then a line "Transcript: " linking to the transcript page.
4. Rename the transcript page to "{date} <session topic>".
Reply with only the URLs of the topic pages you wrote to, one per line."""


def dated(md, date):
    """Notes -> one dated block for a topic page: '# Topic' becomes '## <date> · Topic', the other headings move down a level."""
    def head(m):
        n = len(m.group(1))
        return '## %s · %s' % (date, m.group(2)) if n == 1 else '#' * min(n + 1, 3) + ' ' + m.group(2)
    return re.sub(r'^(#+) +(.*)$', head, md, flags=re.M)


def url_of(text, prefix=''):
    m = re.search(prefix + r'\s*(' + URL_RE + ')', text)
    return m.group(1).rstrip('.,') if m else ''


def notion_course(course, fresh=False):
    """{'page': url, 'transcripts': url} for this course, cached in .pivm.json; None if Notion can't be reached."""
    n = cfg().get('notion', {})
    if n.get('root_name') != NOTION_ROOT: n = {'root_name': NOTION_ROOT}
    if not n.get('root'):
        n['root'] = url_of(NOTION_ROOT) or url_of(claude(NOTION_ROOT_FIND.format(root=NOTION_ROOT), '', NOTION_TOOLS, act='filing'))
        if not n['root']: return log('notion: no page "%s" found' % NOTION_ROOT)
    key = course.lower(); courses_ = n.setdefault('courses', {})
    if fresh or key not in courses_:
        out = claude(NOTION_COURSE.format(root=n['root'], course=course), '', NOTION_TOOLS, act='filing')
        page, tr = url_of(out, 'COURSE'), url_of(out, 'TRANSCRIPTS')
        if not (page and tr): return log('notion: could not find/create course "%s" (%s)' % (course, out[:100]))
        courses_[key] = {'page': page, 'transcripts': tr}
    cfg_set('notion', n)
    return courses_[key]


class Notion:
    """One session in Notion. Jobs run in order on their own thread, so the transcript reader never waits on them."""
    def __init__(self, course, start, text):
        self.course, self.start, self.text = course or 'Inbox', start, text
        self.url, self.done, self.jobs = '', 0, []
        self.wake = threading.Condition()
        threading.Thread(target=self.worker, daemon=True).start()

    def push(self, final=None):                # send the transcript lines not sent yet (+ the final notes)
        with self.wake:
            seen['busy'] += 1                   # keeps the app alive until Notion has it
            self.jobs.append((len(self.text), final)); self.wake.notify()

    def worker(self):
        while True:
            with self.wake:
                while not self.jobs: self.wake.wait()
                upto, final = self.jobs.pop(0)
            try: self.run(upto, final)
            except Exception as e: log('notion: %s' % e)
            finally: seen['busy'] -= 1

    def run(self, upto, final):
        c = notion_course(self.course)
        if not c: return
        if not self.url:
            title = self.start.strftime('%Y-%m-%d %H:%M') + ' session'
            self.url = url_of(claude(NOTION_NEW.format(title=title, parent=c['transcripts']), '', NOTION_TOOLS, act='filing'))
            if not self.url:                    # cached pages deleted or moved? look them up again
                c = notion_course(self.course, fresh=True)
                if c: self.url = url_of(claude(NOTION_NEW.format(title=title, parent=c['transcripts']), '', NOTION_TOOLS, act='filing'))
            if not self.url: return log('notion: could not create the transcript page')
            log('notion: transcript ' + self.url)
        while upto > self.done:                 # in chunks; unsent lines stay queued if one fails: the next push retries them
            end = self.done + 1
            while end < upto and len('\n\n'.join(self.text[self.done:end + 1])) <= CHUNK: end += 1
            out = claude(NOTION_ADD.format(url=self.url), '\n\n'.join(self.text[self.done:end]), NOTION_TOOLS, act='filing')
            if 'OK' not in out: return log('notion: transcript append failed (%s)' % out[:100])
            log('notion: +%d transcript lines' % (end - self.done)); self.done = end
        if final:
            out = claude(NOTION_FINAL.format(date=self.start.strftime('%Y-%m-%d'), course=self.course, course_url=c['page'],
                                             transcript_url=self.url), dated(final, self.start.strftime('%Y-%m-%d')), NOTION_TOOLS, act='filing')
            tops = re.findall(URL_RE, out)
            log('notion: notes filed on %d topic page(s)' % len(tops) if tops else 'notion: filing notes failed (%s)' % out[:100])


class Session:
    def __init__(self, conn):
        self.conn, self.text, self.notes, self.done_upto, self.alive = conn, [], '', 0, True
        self.start = datetime.datetime.now(); self.last = self.pushed = time.monotonic()
        ST['lines'] = self.text; ST['notes'] = ''
        self.notion = None                     # made on the first line while CLAUDE NOTES is on (Notion goes through Claude)
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):                      # transcript lines from the Pi; EOF = toggle went OFF
        seen['busy'] += 1
        try:
            for line in self.conn.makefile('r', encoding='utf-8', errors='replace'):
                if line.startswith('T '):
                    self.text.append(line[2:].strip()); log('> ' + line[2:].strip())
                    if NOTION_ROOT and ST['claude'] and not self.notion: self.notion = Notion(ST['course'], self.start, self.text); self.pushed = 0
                    if self.notion and ST['claude'] and time.monotonic() - self.pushed > NOTION_EVERY:
                        self.pushed = time.monotonic(); self.notion.push()      # first push makes the page
                    if time.monotonic() - self.last > EVERY: self.last = time.monotonic(); self.rolling()
        except OSError:
            pass
        self.alive = False
        try: self.final()
        finally: seen['busy'] -= 1

    def rolling(self):
        new = ' '.join(self.text[self.done_upto:]); self.done_upto = len(self.text)
        if not new or not ST['claude']: return
        log('asking Claude for notes...')
        self.notes = ST['notes'] = claude(ROLLING.format(notes=self.notes or '(none yet)'), new)
        ssh('cat > ' + NOTES, self.notes); log('notes updated')

    def final(self):
        if not self.text: ST['status'] = 'waiting'; log('session ended, nothing transcribed'); return
        if ST['claude']:
            ST['status'] = 'summarizing'; log('writing final notes + sources (takes a minute)...')
            md = claude(FINAL, '\n'.join(self.text), 'WebSearch WebFetch', act='research')
        else:                                   # Claude off: a transcript-only page, notes can be written later
            md = '# %s session %s\n\n_Notes not written yet (Claude was off). The transcript is below._' % (
                ST['course'] or 'Study', self.start.strftime('%H%M'))
        minutes = round((datetime.datetime.now() - self.start).total_seconds() / 60)
        path = page(md, ST['course'], self.start, minutes, self.text)
        if self.notion and ST['claude']: self.notion.push(md)
        ST['notes'] = md; ST['status'] = 'waiting'; courses()
        ssh('cat > ' + NOTES, md); log('saved ' + os.path.relpath(path, OUT))
        push_grass()
        with GIT: git_sync('%s: %s' % (ST['course'] or 'Inbox', os.path.basename(path)[:-3]))


# ---- stats: study time from the session pages + finished pomodoro rounds (Pi log), habits in .stats/habits.json
STATS = os.path.join(OUT, '.stats')                 # committed with the vault on the next sync
POMO_LOG = '/var/lib/pivm/pomo-log.jsonl'
pomo_seen = {'t': 0}


def jload(path, default):
    try: return json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError): return default


def jsave(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(data, open(path + '.new', 'w', encoding='utf-8'), indent=1); os.replace(path + '.new', path)


def sessions():
    """Every saved session page: {'start': datetime, 'min', 'course', 'title'} (pages without minutes: front matter are notes)."""
    out = []
    for c in os.listdir(OUT):
        if c.startswith('.') or not os.path.isdir(os.path.join(OUT, c)): continue
        for f in os.listdir(os.path.join(OUT, c)):
            if not f.endswith('.md'): continue
            try: head = open(os.path.join(OUT, c, f), encoding='utf-8').read(600)
            except OSError: continue
            m = re.match(r'---\n(.*?)\n---', head, re.S)
            get = lambda k: (re.search(r'^%s: "?([^"\n]*)' % k, m.group(1), re.M) or [None, ''])[1] if m else ''
            try: start = datetime.datetime.strptime('%s %s' % (get('date'), get('started') or '00:00'), '%Y-%m-%d %H:%M'); n = int(get('minutes'))
            except ValueError: continue
            out.append({'start': start, 'min': n, 'course': c, 'title': f[:-3][11:] if f[:4].isdigit() else f[:-3]})
    return sorted(out, key=lambda x: x['start'])


def pomos():
    """Finished focus rounds [{'t', 'min'}]: the Pi's log merged into a local copy, so stats work while the Pi is off."""
    path = os.path.join(STATS, 'pomodoro.jsonl')
    have = {}
    for line in (open(path, encoding='utf-8').read().splitlines() if os.path.exists(path) else []):
        try: d = json.loads(line); have[d['t']] = d
        except (ValueError, KeyError, TypeError): pass
    if time.monotonic() - pomo_seen['t'] > 30:      # ask the Pi at most every 30 s
        pomo_seen['t'] = time.monotonic()
        try:
            new = run(['ssh', '-o', 'ConnectTimeout=3', '-o', 'BatchMode=yes', PI, 'cat %s 2>/dev/null' % POMO_LOG], timeout=8).stdout
            n = len(have)
            for line in new.splitlines():
                try: d = json.loads(line); have[d['t']] = {'t': int(d['t']), 'min': int(d['min'])}
                except (ValueError, KeyError, TypeError): pass
            if len(have) != n:
                os.makedirs(STATS, exist_ok=True)
                open(path, 'w', encoding='utf-8').write(''.join(json.dumps(have[t]) + '\n' for t in sorted(have)))
        except (OSError, subprocess.SubprocessError): pass
    return [have[t] for t in sorted(have)]


def streaks(days, today):
    """days = set of ISO dates. (current streak, longest). Today not done yet doesn't break the current streak."""
    best = run_ = 0; prev = None
    for d in sorted(days):
        x = datetime.date.fromisoformat(d)
        run_ = run_ + 1 if prev and (x - prev).days == 1 else 1; best = max(best, run_); prev = x
    cur, x = 0, today if today.isoformat() in days else today - datetime.timedelta(days=1)
    while x.isoformat() in days: cur += 1; x -= datetime.timedelta(days=1)
    return cur, best


def stats():
    today = datetime.date.today()
    ss, ps = sessions(), pomos()
    iv = [(x['start'], x['start'] + datetime.timedelta(minutes=x['min'])) for x in ss]      # time spans; overlaps count once
    iv += [(datetime.datetime.fromtimestamp(p['t'] - p['min'] * 60), datetime.datetime.fromtimestamp(p['t'])) for p in ps]
    days, hours = {}, [0.0] * 24
    for a, b in sorted(iv):                           # split at hour edges: per-day minutes + time-of-day profile
        while a < b:
            edge = min(b, a.replace(minute=0, second=0, microsecond=0) + datetime.timedelta(hours=1))
            days.setdefault(a.date().isoformat(), []).append((a, edge)); a = edge
    tot = {}
    for d, spans in days.items():
        spans.sort(); end = None; m = 0.0
        for a, b in spans:
            if end and a < end: a = end
            if b > a: m += (b - a).total_seconds() / 60; hours[a.hour] += (b - a).total_seconds() / 60; end = b
            end = max(end or b, b)
        tot[d] = round(m)
    per = {}
    for x in ss: d = per.setdefault(x['start'].date().isoformat(), [0, 0]); d[0] += 1
    for p in ps: d = per.setdefault(datetime.date.fromtimestamp(p['t']).isoformat(), [0, 0]); d[1] += 1
    goal = int(cfg().get('goal', 60))
    studied = {d for d, m in tot.items() if m > 0}
    cur, best = streaks(studied, today)
    gcur, gbest = streaks({d for d, m in tot.items() if m >= goal}, today)
    courses_ = {}
    for x in ss: courses_[x['course']] = courses_.get(x['course'], 0) + x['min']
    week = sum(tot.get((today - datetime.timedelta(days=i)).isoformat(), 0) for i in range(7))
    h = jload(os.path.join(STATS, 'habits.json'), {'habits': [], 'done': {}})
    habits = [{'id': 'goal', 'name': 'Study %d min' % goal, 'auto': True, 'streak': gcur, 'best': gbest,
               'days': [(today - datetime.timedelta(days=i)).isoformat() for i in range(29, -1, -1)
                        if tot.get((today - datetime.timedelta(days=i)).isoformat(), 0) >= goal]}]
    for x in h['habits']:
        done = {d for d, ids in h['done'].items() if x['id'] in ids}
        c, b = streaks(done, today)
        habits.append({'id': x['id'], 'name': x['name'], 'auto': False, 'streak': c, 'best': b,
                       'days': sorted(d for d in done if (today - datetime.date.fromisoformat(d)).days < 30)})
    return {'today': today.isoformat(), 'goal': goal, 'days': {d: {'min': m, 'sessions': per.get(d, [0, 0])[0], 'pomos': per.get(d, [0, 0])[1]}
            for d, m in tot.items()}, 'hours': [round(x) for x in hours], 'courses': sorted(courses_.items(), key=lambda x: -x[1]),
            'tiles': {'today': tot.get(today.isoformat(), 0), 'week': week, 'streak': cur, 'best': best,
                      'total': sum(tot.values()), 'sessions': len(ss), 'pomos': len(ps),
                      'avg': round(sum(x['min'] for x in ss) / len(ss)) if ss else 0},
            'recent': [{'date': x['start'].strftime('%Y-%m-%d'), 'start': x['start'].strftime('%H:%M'), 'min': x['min'],
                        'course': x['course'], 'title': x['title']} for x in ss[-8:][::-1]], 'habits': habits}


def push_grass():                                   # last 49 days of study minutes -> the Pi home screen's grass square
    try:
        st = stats(); today = datetime.date.fromisoformat(st['today'])
        mins = [st['days'].get((today - datetime.timedelta(days=i)).isoformat(), {}).get('min', 0) for i in range(48, -1, -1)]
        ssh('mkdir -p /var/lib/pivm && cat > /var/lib/pivm/grass.json', json.dumps({'today': st['today'], 'goal': st['goal'], 'min': mins}))
    except Exception as e: log('grass: %s' % e)


def habit(a, d):
    path = os.path.join(STATS, 'habits.json'); h = jload(path, {'habits': [], 'done': {}})
    if a == 'habit_add':
        name = d.get('name', '').strip()[:40]
        if not name: raise ValueError('name the habit')
        h['habits'].append({'id': '%x' % int(time.time() * 1000), 'name': name})
    elif a == 'habit_del':
        h['habits'] = [x for x in h['habits'] if x['id'] != d.get('id')]
        h['done'] = {k: [i for i in v if i != d.get('id')] for k, v in h['done'].items()}
    elif a == 'habit_check':                         # toggle one day (today by default)
        day = datetime.date.fromisoformat(d.get('date') or datetime.date.today().isoformat()).isoformat()
        if day > datetime.date.today().isoformat() or not any(x['id'] == d.get('id') for x in h['habits']): raise ValueError('bad habit or day')
        ids = h['done'].setdefault(day, [])
        if d['id'] in ids: ids.remove(d['id'])
        else: ids.append(d['id'])
        h['done'] = {k: v for k, v in h['done'].items() if v}
    jsave(path, h)
    threading.Thread(target=git_sync, args=('habits',), daemon=True).start()   # push now: the other OS pulls it at startup
    return {}


# ---- library: courses = folders, pages = .md files. Every change is committed + pushed in the background.
GIT = threading.Lock()


def sync_bg(msg):
    def go():
        with GIT: git_sync(msg)
    threading.Thread(target=go, daemon=True).start()


def vpath(*parts):                                  # path inside the vault, never outside it
    base = os.path.realpath(OUT); p = os.path.realpath(os.path.join(base, *parts))
    if not p.startswith(base + os.sep) or any(not x for x in parts): raise ValueError('bad name')
    return p


def tree():
    out = []
    for c in sorted(d for d in os.listdir(OUT) if os.path.isdir(os.path.join(OUT, d)) and not d.startswith('.')):
        pages = [{'name': f[:-3], 'mtime': os.path.getmtime(os.path.join(OUT, c, f))}
                 for f in os.listdir(os.path.join(OUT, c)) if f.endswith('.md')]
        out.append({'course': c, 'pages': pages})
    return out


def relink(old, new):                               # [[old]] -> [[new]] everywhere, like Obsidian does on rename
    for root, dirs, files in os.walk(OUT):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in files:
            p = os.path.join(root, f)
            if not f.endswith('.md'): continue
            s = open(p, encoding='utf-8').read()
            t = s.replace('[[%s]]' % old, '[[%s]]' % new).replace('[[%s|' % old, '[[%s|' % new)
            if t != s: open(p, 'w', encoding='utf-8').write(t)


def home_link(course, name, add):                   # the "- [[page]]" line on <course>/<course>.md
    home = vpath(course, course + '.md')
    if add:
        if not os.path.exists(home): open(home, 'w', encoding='utf-8').write('# %s\n\nSessions, newest last.\n\n' % course)
        open(home, 'a', encoding='utf-8').write('- [[%s]]\n' % name)
    elif os.path.exists(home):
        lines = open(home, encoding='utf-8').readlines()
        open(home, 'w', encoding='utf-8').writelines(l for l in lines if '[[%s]]' % name not in l)


def act(a, d):
    c, p = existing(d.get('c', '')), existing(d.get('p', ''))
    if p and p == c and a in ('rename', 'move', 'delete'): raise ValueError('that is the course home page')
    if a == 'read': return {'text': open(vpath(c, p + '.md'), encoding='utf-8').read()}
    if a == 'save':
        open(vpath(c, p + '.md'), 'w', encoding='utf-8').write(d['text']); sync_bg('edit %s/%s' % (c, p)); return {}
    if a == 'new_course':
        n = clean(d.get('name', '')); os.makedirs(vpath(n), exist_ok=True)
        if not os.path.exists(vpath(n, n + '.md')): open(vpath(n, n + '.md'), 'w', encoding='utf-8').write('# %s\n\nSessions, newest last.\n\n' % n)
        sync_bg('new course %s' % n); return {'c': n}
    if a == 'rename_course':
        n = clean(d.get('name', ''))
        if os.path.exists(vpath(n)): raise ValueError('a course with that name exists')
        os.rename(vpath(c), vpath(n))
        if os.path.exists(vpath(n, c + '.md')): os.rename(vpath(n, c + '.md'), vpath(n, n + '.md'))
        relink(c, n)
        if ST['course'] == c: set_course(n)
        sync_bg('rename course %s -> %s' % (c, n)); return {'c': n}
    if a == 'new_page':
        t = clean(d.get('title', '')) or 'Untitled'; n = t; i = 2
        while os.path.exists(vpath(c, n + '.md')): n = '%s %d' % (t, i); i += 1
        open(vpath(c, n + '.md'), 'w', encoding='utf-8').write('---\ncourse: "%s"\ndate: %s\ntags: [study]\n---\n\n# %s\n\n' % (
            c, datetime.date.today().isoformat(), t))
        home_link(c, n, True); sync_bg('new page %s/%s' % (c, n)); return {'c': c, 'p': n}
    if a == 'rename':
        n = clean(d.get('title', ''))
        if os.path.exists(vpath(c, n + '.md')): raise ValueError('a page with that title exists')
        os.rename(vpath(c, p + '.md'), vpath(c, n + '.md')); relink(p, n)
        sync_bg('rename %s/%s -> %s' % (c, p, n)); return {'c': c, 'p': n}
    if a == 'move':
        to = clean(d.get('to', ''))
        if os.path.exists(vpath(to, p + '.md')): raise ValueError('that course already has a page with this title')
        act('new_course', {'name': to})
        s = open(vpath(c, p + '.md'), encoding='utf-8').read().replace('course: "%s"' % c, 'course: "%s"' % to, 1)
        open(vpath(to, p + '.md'), 'w', encoding='utf-8').write(s); os.remove(vpath(c, p + '.md'))
        home_link(c, p, False); home_link(to, p, True); sync_bg('move %s: %s -> %s' % (p, c, to)); return {'c': to, 'p': p}
    if a == 'delete':                                # into .trash (gitignored), like Obsidian
        os.makedirs(os.path.join(OUT, '.trash'), exist_ok=True)
        os.replace(vpath(c, p + '.md'), os.path.join(OUT, '.trash', '%s - %s %d.md' % (c, p, time.time())))
        home_link(c, p, False); sync_bg('delete %s/%s' % (c, p)); return {}
    if a == 'path': return {'path': vpath(c, p + '.md') if p else vpath(c) if c else os.path.realpath(OUT)}
    if a == 'open': open_path(vpath(c, p + '.md') if p else vpath(c) if c else OUT); return {}
    if a == 'github':
        url = run(['git', '-C', OUT, 'remote', 'get-url', 'origin']).stdout.strip()
        if url.startswith('https://'): open_path(url[:-4] if url.endswith('.git') else url)
        return {}
    if a == 'quit':                                  # a newer copy is taking over; never mid-session or with notes pending
        if ST['status'] in ('listening', 'summarizing') or seen['busy']: raise ValueError('busy')
        threading.Timer(0.3, os._exit, (0,)).start(); return {}
    if a.startswith('habit_'): return habit(a, d)
    if a == 'goal': cfg_set('goal', max(5, min(720, int(d.get('min', 60))))); return {}
    if a == 'course': set_course(d.get('name', '')); return {}
    if a == 'claude': ST['claude'] = not ST['claude']; cfg_set('claude', ST['claude']); return {}
    if a == 'pomo':                                  # pomodoro lengths -> the Pi (it picks them up within a second)
        plan = {k: max(1, min(12 if k == 'every' else 180, int(d.get(k, v)))) for k, v in ST['pomo'].items()}
        r = run(['ssh', PI, 'cat > %s.new && mv %s.new %s' % (POMO, POMO, POMO)], json.dumps(plan))
        if r.returncode: raise ValueError('Pi not reachable: ' + r.stderr.strip()[:80])
        ST['pomo'] = plan; log('pomodoro: %(focus)d min focus, %(break)d min break, %(long)d min long break every %(every)d' % plan)
        return {}
    if a == 'cast':                                  # toggle: stream the main screen to the Pi's PC Screen
        if ST['cast']: casting.set(); return {}
        casting.clear(); ST['cast'] = True
        def go():
            try: cast_screen.main(casting, log)
            except Exception as e: log('cast: %s' % e)
            ST['cast'] = False; log('cast: stopped')
        threading.Thread(target=go, daemon=True).start(); return {}
    raise ValueError('unknown action')


ASSET_TYPES = {'.mp4': 'video/mp4', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.txt': 'text/plain'}


def send_asset(h, root, rel):
    """GET /assets/<rel> from root, with byte ranges (video seeks and loops). False if there is no such file."""
    base = os.path.realpath(root); p = os.path.realpath(os.path.join(base, rel))
    if not p.startswith(base + os.sep) or not os.path.isfile(p): return False
    size = os.path.getsize(p); a, b = 0, size - 1
    m = re.match(r'bytes=(\d*)-(\d*)$', h.headers.get('Range', ''))
    if m and (m.group(1) or m.group(2)):
        if m.group(1): a = int(m.group(1)); b = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
        else: a = max(0, size - int(m.group(2)))
        if a > b: h.send_response(416); h.send_header('Content-Range', 'bytes */%d' % size); h.end_headers(); return True
        h.send_response(206); h.send_header('Content-Range', 'bytes %d-%d/%d' % (a, b, size))
    else: h.send_response(200)
    h.send_header('Content-Type', ASSET_TYPES.get(os.path.splitext(p)[1], 'application/octet-stream'))
    h.send_header('Content-Length', str(b - a + 1)); h.send_header('Accept-Ranges', 'bytes'); h.send_header('Cache-Control', 'max-age=86400')
    h.end_headers()
    try:
        with open(p, 'rb') as f:
            f.seek(a); left = b - a + 1
            while left > 0:
                chunk = f.read(min(1 << 16, left))
                if not chunk: break
                h.wfile.write(chunk); left -= len(chunk)
    except (BrokenPipeError, ConnectionResetError): pass      # the browser drops video requests it no longer needs
    return True


def ui():
    class H(http.server.BaseHTTPRequestHandler):
        def reply(self, body, ctype='application/json', code=200):
            self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Cache-Control', 'no-store')
            self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            seen['poll'] = time.monotonic()
            if self.path == '/state': self.reply(json.dumps(dict(ST, version=VERSION, busy=seen['busy'])).encode())
            elif self.path == '/api/tree': self.reply(json.dumps(tree()).encode())
            elif self.path == '/api/stats': self.reply(json.dumps(stats()).encode())
            elif self.path.startswith('/assets/') and send_asset(self, os.path.join(HERE, 'assets'), self.path[8:].split('?')[0]): pass
            elif self.path.startswith('/fx/'): ST['fx'] = self.path[4:44]; self.reply(b'ok', 'text/plain')
            else: self.reply(open(os.path.join(HERE, 'sender.html'), 'rb').read(), 'text/html; charset=utf-8')

        def do_POST(self):                          # changes: JSON body + custom header, so other web pages can't
            if self.headers.get('X-PIVM') != '1': return self.reply(b'{}', code=403)    # fire them at localhost
            try:
                d = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
                r = act(self.path.rsplit('/', 1)[-1], d); courses(); self.reply(json.dumps(r).encode())
            except (OSError, ValueError, KeyError) as e:
                self.reply(json.dumps({'error': str(e)}).encode(), code=400)

        def log_message(self, *a): pass
    class Srv(http.server.ThreadingHTTPServer):     # Windows reuse lets two copies share the port; Linux reuse only skips TIME_WAIT
        allow_reuse_address = os.name != 'nt'
    return Srv(('127.0.0.1', UI_PORT), H)


def window():
    url = 'http://127.0.0.1:%d' % UI_PORT
    if os.name == 'nt':
        apps = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe']
        prof = os.path.join(os.environ['LOCALAPPDATA'], 'PIVMStudy')
    else:                                           # any Chromium-family browser has --app; $PIVM_BROWSER picks one
        apps = [shutil.which(b) for b in (os.environ.get('PIVM_BROWSER', ''), 'chromium', 'google-chrome-stable', 'google-chrome',
                                          'brave', 'brave-browser', 'microsoft-edge-stable', 'vivaldi-stable') if b]
        prof = os.path.join(os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share'), 'PIVMStudy')
    for app in apps:
        if app and os.path.exists(app):             # own profile = own window
            return subprocess.Popen([app, '--app=' + url, '--window-size=820,600', '--user-data-dir=' + prof, '--no-first-run',
                                     '--no-default-browser-check'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    open_path(url)


def watchdog():                            # window closed (no polls for 10 s) and no notes pending -> quit
    while True:
        time.sleep(2)
        if seen['poll'] and time.monotonic() - seen['poll'] > 10 and not seen['busy']: os._exit(0)


def to_notion(path):
    """Send a saved session page (vault .md) to Notion like a live session: transcript page + notes on a topic page."""
    s = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n\n(.*)\n\n---\n## Transcript\n\n(.*)', s, re.S)
    if not m: return log('not a session page: ' + path)
    front, md, tr = m.groups()
    get = lambda k: (re.search(r'^%s: "?([^"\n]*)' % k, front, re.M) or [None, ''])[1]
    start = datetime.datetime.strptime('%s %s' % (get('date'), get('started') or '00:00'), '%Y-%m-%d %H:%M')
    n = Notion(get('course') or os.path.basename(os.path.dirname(path)), start, [l for l in tr.strip().split('\n\n') if l.strip()])
    log('notion: sending %s (%d lines)' % (os.path.basename(path), len(n.text)))
    n.push(md if '_Notes not written yet' not in md else None)
    while seen['busy']: time.sleep(1)


def take_over():
    import urllib.request
    base = 'http://127.0.0.1:%d' % UI_PORT
    try:
        old = json.load(urllib.request.urlopen(base + '/state', timeout=3))
        if old.get('version') == VERSION: return None
        urllib.request.urlopen(urllib.request.Request(base + '/api/quit', b'{}', {'X-PIVM': '1'}), timeout=3)
    except (OSError, ValueError):
        return None                                 # too old to ask, or busy: keep it
    for _ in range(20):
        time.sleep(0.25)
        try: return ui()
        except OSError: pass


def main():
    if sys.argv[1:2] == ['--to-notion']:        # python study_sender.py --to-notion <vault page.md>...
        for f in sys.argv[2:]: to_notion(f)
        return
    ST['course'] = cfg().get('course', '')
    ST['claude'] = cfg().get('claude', os.environ.get('PIVM_CLAUDE', '1') != '0')
    courses()
    try: srv = ui()
    except OSError:                                 # already running: an older copy hands over when it's idle, else show its window
        srv = take_over()
        if not srv: window(); return
    threading.Thread(target=srv.serve_forever, daemon=True).start(); window()
    threading.Thread(target=watchdog, daemon=True).start()
    log('syncing the vault...')
    with git_lock: pulled = git_pull()
    if pulled: courses()
    log('asking the Pi for the study token...')
    while True:                                     # Pi may still be booting / not on Wi-Fi yet: keep asking every 5 s
        try: r = run(['ssh', '-o', 'ConnectTimeout=5', '-o', 'BatchMode=yes', PI, 'cat /etc/pivm/study.token'], timeout=20)
        except subprocess.TimeoutExpired: r = None
        token = r.stdout.strip() if r else ''
        if token: break
        ST['status'] = 'error'
        log('Pi not reachable, retrying...' if not r or r.returncode == 255 else 'no token on the Pi: open Study on the PIVM menu once')
        time.sleep(5)
    threading.Thread(target=push_grass, daemon=True).start()   # Pi home screen grass, fresh at startup
    try: ST['pomo'].update(json.loads(ssh('cat %s 2>/dev/null' % POMO) or '{}'))
    except ValueError: pass
    ST['addr'] = addr = host(); spk = sc.default_speaker(); ST['speaker'] = spk.name
    # loopback = what the speakers play. Linux (PulseAudio/PipeWire): the default sink's "<sink id>.monitor" source
    mic = sc.get_microphone(str(spk.name) if os.name == 'nt' else spk.id + '.monitor', include_loopback=True)
    while True:
        if ST['status'] != 'summarizing': ST['status'] = 'waiting'
        try:
            conn = socket.create_connection((addr, PORT), 3)
        except OSError:
            if ST['status'] == 'waiting': ST['msg'] = 'flip toggle 1 ON and open Study on the Pi'
            time.sleep(3); continue
        conn.settimeout(None)                     # the 3 s was for connecting only: lines can be minutes apart
        conn.sendall(('%s\t%s\n' % (token, ST['course'])).encode())    # token + course (the Pi shows it)
        ST['status'] = 'listening'; log('connected, listening')
        s = Session(conn)
        try:
            with mic.recorder(samplerate=RATE, channels=1) as rec:
                while s.alive:
                    a = rec.record(numframes=RATE // 10)
                    ST['level'] = float(np.abs(a).mean())
                    conn.sendall((np.clip(a[:, 0], -1, 1) * 32767).astype('<i2').tobytes())
        except OSError:
            pass
        conn.close(); ST['level'] = 0.0           # the reader thread writes the final notes in the background


if __name__ == '__main__':
    main()
