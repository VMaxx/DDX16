"""DarkDelve 64 monster lab: adjust the monsters' stats and see what they mean.

    python tools\\monster_lab.py

The table lists every monster in monsters\\. Pick one, move the sliders, and
the panel shows what the numbers do in a fight against the starting party.
"Save" writes the stats and colour back into the monster's file (run build.ps1
to put them in the game). Names and map letters are only shown: levels refer
to monsters by them, so change those in the file itself.

The fight numbers come from the game's code (src\\game.asm):
- a monster acts every speed + 0-15 frames (50 frames a second); next to the
  party, an action is an attack
- it hits 72 times in 100, for attack/2 + 1 to attack/2 + attack damage,
  less the hero's armour (at least 1)
- a hero hits it (DEX + 70 - defence) times in 100, for the weapon's damage
  + 0 to STR/2
"""
import glob
import json
import math
import os
import re
import sys
import tkinter as tk
from tkinter import messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from spritelib import read_monster  # noqa: E402

PAL = [(0x00, 0x00, 0x00), (0xff, 0xff, 0xff), (0x96, 0x28, 0x2e), (0x5b, 0xd6, 0xce),
       (0x9f, 0x2d, 0xad), (0x41, 0xb9, 0x36), (0x27, 0x24, 0xc4), (0xef, 0xf3, 0x47),
       (0x9f, 0x48, 0x15), (0x5e, 0x35, 0x00), (0xda, 0x5f, 0x66), (0x47, 0x47, 0x47),
       (0x78, 0x78, 0x78), (0x91, 0xff, 0x84), (0x68, 0x64, 0xff), (0xae, 0xae, 0xae)]
COLOUR_NAMES = ['black', 'white', 'red', 'cyan', 'purple', 'green', 'blue', 'yellow', 'orange',
                'brown', 'light red', 'dark grey', 'grey', 'light green', 'light blue', 'light grey']
STATS = (('hp', 'Hit points', 1, 255), ('attack', 'Attack', 0, 255), ('defence', 'Defence', 0, 255),
         ('speed', 'Speed', 1, 255), ('xp', 'Experience', 0, 255))
FPS = 50
MON_HIT = 0.72


def hexrgb(c):
    return '#%02x%02x%02x' % PAL[c]


# --- the starting party, from src\data.asm ----------------------------------------
def load_party():
    text = open(os.path.join(ROOT, 'src', 'data.asm'), encoding='utf-8').read()

    def row(lab):
        line = re.search(r'^%s\s+\.byte\s+([^;\n]+)' % lab, text, re.M).group(1)
        return [int(v) for v in line.split(',')]
    vals = row('it_val')
    hname = re.search(r'^hname\s+\.text\s+"([^"]*)"', text, re.M).group(1)
    names = [hname[k:k + 6].strip() for k in range(0, len(hname), 6)]
    heroes = []
    for k, (st, dx, wp) in enumerate(zip(row('hi_str'), row('hi_dex'), row('hi_weapon'))):
        heroes.append(dict(name=names[k] if k < len(names) else 'HERO %d' % (k + 1),
                           str=st, dex=dx, weapon=vals[wp], hp=row('hi_hp')[k]))
    return heroes


def load_usage():
    """monster name -> [(level, count)] from the last build"""
    try:
        b = json.load(open(os.path.join(ROOT, 'gen', 'budget.json')))
    except OSError:
        return {}
    use = {}
    for lv in b.get('levels', []):
        for name, n in (lv.get('kinds') or {}).items():
            use.setdefault(name, []).append((lv['level'], n))
    return use


def save_stats(path, vals):
    raw = open(path, 'rb').read()
    crlf = b'\r\n' in raw
    text = raw.decode('utf-8').replace('\r\n', '\n')
    for key, v in vals.items():
        text, n = re.subn(r'^%s:.*$' % key, '%-9s%d' % (key + ':', v), text, count=1, flags=re.M)
        assert n == 1, '%s: no "%s:" line' % (os.path.basename(path), key)
    open(path, 'wb').write((text.replace('\n', '\r\n') if crlf else text).encode('utf-8'))


# --- the window ---------------------------------------------------------------
class Lab(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('DarkDelve 64 monster lab')
        self.resizable(False, False)
        self.party = load_party()
        self.usage = load_usage()
        self.mons = [read_monster(p) for p in sorted(glob.glob(os.path.join(ROOT, 'monsters', '*.txt')))]
        self.paths = sorted(glob.glob(os.path.join(ROOT, 'monsters', '*.txt')))
        self.edits = {}                         # index -> stats not yet saved
        self.cur = 0
        self.loading = False

        # the table
        left = ttk.Frame(self, padding=8)
        left.grid(row=0, column=0, sticky='ns')
        cols = ('name', 'hp', 'attack', 'defence', 'speed', 'xp', 'levels')
        self.tree = ttk.Treeview(left, columns=cols, show='headings', height=20, selectmode='browse')
        for c, w in zip(cols, (90, 40, 50, 55, 50, 40, 90)):
            self.tree.heading(c, text=c.upper() if c != 'name' else 'MONSTER',
                              command=lambda c=c: self.sort(c))
            self.tree.column(c, width=w, anchor='w' if c in ('name', 'levels') else 'e')
        self.tree.pack(fill='y', expand=True)
        self.tree.bind('<<TreeviewSelect>>', lambda e: self.pick())
        ttk.Label(left, text='Click a heading to sort. * = not saved yet.  Levels: from the last build.',
                  foreground='#666').pack(anchor='w', pady=(4, 0))
        self.sort_key, self.sort_rev = None, False

        # the editor
        right = ttk.Frame(self, padding=8)
        right.grid(row=0, column=1, sticky='n')
        top = ttk.Frame(right)
        top.grid(row=0, column=0, columnspan=3, sticky='w')
        self.canvas = tk.Canvas(top, width=24 * 2 * 4, height=21 * 2 * 3, bg='#202028', highlightthickness=0)
        self.canvas.grid(row=0, column=0, rowspan=4, padx=(0, 12))
        self.title_var = tk.StringVar()
        ttk.Label(top, textvariable=self.title_var, font=('Segoe UI', 14, 'bold')).grid(row=0, column=1, sticky='w')
        self.file_var = tk.StringVar()
        ttk.Label(top, textvariable=self.file_var, foreground='#666').grid(row=1, column=1, sticky='w')
        ttk.Label(top, text='Colour').grid(row=2, column=1, sticky='sw')
        self.colour = ttk.Combobox(top, state='readonly', width=16,
                                   values=['%d %s' % (k, n) for k, n in enumerate(COLOUR_NAMES)])
        self.colour.grid(row=3, column=1, sticky='nw')
        self.colour.bind('<<ComboboxSelected>>', lambda e: self.changed())

        self.vars = {}
        for r, (key, text, lo, hi) in enumerate(STATS, 1):
            ttk.Label(right, text=text).grid(row=r, column=0, sticky='w')
            v = tk.IntVar()
            self.vars[key] = v
            tk.Scale(right, from_=lo, to=hi, orient='horizontal', length=330, variable=v,
                     command=lambda _v: self.changed()).grid(row=r, column=1)
            sp = ttk.Spinbox(right, from_=lo, to=hi, width=5, textvariable=v, command=self.changed)
            sp.grid(row=r, column=2, padx=4)
            sp.bind('<KeyRelease>', lambda e: self.changed())

        box = ttk.LabelFrame(right, text='In a fight', padding=8)
        box.grid(row=6, column=0, columnspan=3, sticky='ew', pady=(8, 0))
        self.fight = tk.Text(box, width=62, height=14, wrap='word', relief='flat',
                             background=self.cget('background'), font=('Segoe UI', 9))
        self.fight.pack()
        self.fight.tag_configure('b', font=('Segoe UI', 9, 'bold'))

        btns = ttk.Frame(right)
        btns.grid(row=7, column=0, columnspan=3, pady=8, sticky='w')
        ttk.Button(btns, text='Save to monster file', command=self.save).pack(side='left', padx=3)
        ttk.Button(btns, text='Save all changed', command=self.save_all).pack(side='left', padx=3)
        ttk.Button(btns, text='Undo changes', command=self.undo).pack(side='left', padx=3)
        self.status = tk.StringVar(value='Changes stay here until you save them.')
        ttk.Label(right, textvariable=self.status).grid(row=8, column=0, columnspan=3, sticky='w')

        self.protocol('WM_DELETE_WINDOW', self.close)
        self.fill_table()
        self.tree.selection_set('0')

    # --- data
    def stats(self, i):
        m = self.mons[i]
        return self.edits.get(i) or {k: m[k] for k in ('colour', 'hp', 'attack', 'defence', 'speed', 'xp')}

    def fill_table(self):
        sel = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        order = list(range(len(self.mons)))
        if self.sort_key:
            def key(i):
                if self.sort_key == 'name':
                    return self.mons[i]['name']
                if self.sort_key == 'levels':
                    return [lv for lv, _ in self.usage.get(self.mons[i]['name'], [])] or [99]
                return self.stats(i)[self.sort_key]
            order.sort(key=key, reverse=self.sort_rev)
        for i in order:
            s, m = self.stats(i), self.mons[i]
            lv = ' '.join(str(lv) for lv, _ in self.usage.get(m['name'], [])) or '-'
            self.tree.insert('', 'end', iid=str(i), values=(
                m['name'] + (' *' if i in self.edits else ''), s['hp'], s['attack'], s['defence'],
                s['speed'], s['xp'], lv))
        if sel:
            self.tree.selection_set(sel)

    def sort(self, col):
        self.sort_rev = not self.sort_rev if self.sort_key == col else col != 'name' and col != 'levels'
        self.sort_key = col
        self.fill_table()

    # --- editing
    def pick(self):
        sel = self.tree.selection()
        if not sel:
            return
        self.cur = int(sel[0])
        m, s = self.mons[self.cur], self.stats(self.cur)
        self.loading = True
        for k, *_ in STATS:
            self.vars[k].set(s[k])
        self.colour.current(s['colour'])
        self.loading = False
        self.title_var.set('%s   (map letter %s)' % (m['name'], m['letter']))
        self.file_var.set('monsters\\' + m['file'])
        self.draw()
        self.explain()

    def read_form(self):
        out = {'colour': self.colour.current()}
        for k, _, lo, hi in STATS:
            try:
                v = int(self.vars[k].get())
            except (tk.TclError, ValueError):
                return None
            if not lo <= v <= hi:
                return None
            out[k] = v
        return out

    def changed(self):
        if self.loading:
            return
        vals = self.read_form()
        if vals is None:
            self.status.set('Each stat is a whole number: hit points and speed 1-255, the rest 0-255.')
            return
        m = self.mons[self.cur]
        orig = {k: m[k] for k in vals}
        if vals == orig:
            self.edits.pop(self.cur, None)
        else:
            self.edits[self.cur] = vals
        name = m['name'] + (' *' if self.cur in self.edits else '')
        self.tree.item(str(self.cur), values=(name, vals['hp'], vals['attack'], vals['defence'],
                                              vals['speed'], vals['xp'], self.tree.item(str(self.cur))['values'][6]))
        self.status.set('%d monster(s) changed, not saved.' % len(self.edits) if self.edits
                        else 'No unsaved changes.')
        self.draw()
        self.explain()

    def draw(self):
        c = self.canvas
        c.delete('all')
        m, s = self.mons[self.cur], self.stats(self.cur)
        col = {'k': hexrgb(0), 'c': hexrgb(s['colour']), 'w': hexrgb(1)}
        pw, ph = 8, 6                           # a multicolour pixel, drawn tall as up close
        for y, row in enumerate(m['pic']):
            for x, ch in enumerate(row):
                if ch != '.':
                    c.create_rectangle(x * pw, y * ph, x * pw + pw, y * ph + ph, fill=col[ch], width=0)

    def explain(self):
        s = self.read_form() or self.stats(self.cur)
        t = self.fight
        t.configure(state='normal')
        t.delete('1.0', 'end')
        atk, hp, df, spd = s['attack'], s['hp'], s['defence'], s['speed']
        acts = FPS / (spd + 7.5)
        lo, hi = atk // 2 + 1, atk // 2 + max(atk, 1)
        avg = (lo + hi) / 2
        t.insert('end', 'It acts ', '', 'about every %.1f s' % (1 / acts), 'b',
                 ' (%d-%d frames). Next to the party each action is an attack.\n' % (spd, spd + 15))
        t.insert('end', 'Its attacks hit 72% of the time for ', '', '%d-%d damage' % (lo, hi), 'b',
                 ', less the hero\'s armour (at least 1): about ', '',
                 '%.1f damage a second' % (acts * MON_HIT * avg), 'b', ' against no armour.\n', '')
        best = max(self.party, key=lambda h: h['hp'])
        t.insert('end', 'That takes %s (%d HP, unarmoured) down in about %d s.\n\n'
                 % (best['name'], best['hp'], math.ceil(best['hp'] / max(0.01, acts * MON_HIT * avg))))
        t.insert('end', 'The starting heroes against it (%d HP):\n' % hp, 'b')
        for h in self.party:
            chance = max(0, min(100, h['dex'] + 70 - df))
            dlo, dhi = h['weapon'], h['weapon'] + h['str'] // 2
            hits = math.ceil(hp / ((dlo + dhi) / 2))
            n = math.ceil(hits * 100 / chance) if chance else 0
            swings = ('about %d swing%s' % (n, 's' * (n != 1))) if chance else 'it cannot hit it'
            t.insert('end', '  %-7s hits %d%%, %d-%d damage: %d hit%s to kill, %s\n'
                     % (h['name'], chance, dlo, dhi, hits, 's' * (hits != 1), swings))
        if df >= 70:
            t.insert('end', 'Defence 70 or more: heroes with low DEX barely hit it.\n')
        use = self.usage.get(self.mons[self.cur]['name'])
        t.insert('end', '\nWorth %d experience. ' % s['xp'])
        t.insert('end', ('On levels: ' + ', '.join('%d (%d)' % u for u in use) + '.') if use
                 else 'On no level (in the last build).')
        t.configure(state='disabled')

    def save_one(self, i):
        save_stats(self.paths[i], self.edits[i])
        self.mons[i].update(self.edits.pop(i))

    def save(self):
        if self.cur not in self.edits:
            self.status.set('Nothing to save for %s.' % self.mons[self.cur]['name'])
            return
        self.save_one(self.cur)
        self.fill_table()
        self.status.set('Saved %s. Run build.ps1 to put it in the game.' % self.mons[self.cur]['file'])

    def save_all(self):
        n = len(self.edits)
        for i in list(self.edits):
            self.save_one(i)
        self.fill_table()
        self.status.set('Saved %d monster file(s). Run build.ps1 to put them in the game.' % n)

    def undo(self):
        self.edits.pop(self.cur, None)
        self.fill_table()
        self.pick()
        self.status.set('Back to the saved stats.')

    def close(self):
        if self.edits and not messagebox.askyesno(
                'Unsaved changes', '%d monster(s) have changes that are not saved. Close anyway?'
                % len(self.edits)):
            return
        self.destroy()


if __name__ == '__main__':
    Lab().mainloop()
