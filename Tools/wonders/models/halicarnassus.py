"""The Mausoleum at Halicarnassus: a tower of white marble on a high podium, the battle of Greeks and Amazons in gold on lapis, colossal statues, lions, a ring of Ionic columns, a pyramid of 24 steps and the golden four-horse chariot of Mausolus and Artemisia.
The seven levels of building (names of the meshes start with the number):
  1 court: three steps, paving, the stair, the plinths
  2 lower podium, its lapis band and the gate with its columns and doors
  3 upper podium, lapis panels, the great frieze (`3 battle`), cornice
  4 the hall: crimson chamber, the ring of columns (`4 column`), entablature
  5 the pyramid roof and the gold along its edge
  6 statues, lions and braziers
  7 the plinth on top, four horses, chariot, king and queen, the fires up there
Figures and beasts come from halicarnassus_figs.py (run `make` there first; it writes out/halicarnassus_*.npz)."""
from orn import *
FIG = HERE + '/out/halicarnassus_'; PZ = -.45  # the middle of the tower
RNG = np.random.default_rng(4); WARM = (1., .44, .13)
def sq(x, z=None, c=PZ): z = z or x; return [(x, c + z), (x, c - z), (-x, c - z), (-x, c + z)]
def at3(p, y): return [(x, y, z) for x, z in p]
SIDES = [(0, (0, 1)), (PI / 2, (1, 0)), (PI, (0, -1)), (-PI / 2, (-1, 0))]
def wall(t, half, u, out=0.): """A place on side t (turn), u along it, `out` in front."""; return half * math.sin(t) + out * math.sin(t) + u * math.cos(t), PZ + (half + out) * math.cos(t) - u * math.sin(t)
def ROSY(): return stuff('rosy', (.80, .60, .47), .36, 0., 'marble_01', 2.0, .8, .10, .02, .75, .3, worn=(.95, .85, .74), coat=.15, rounded=.012, dirt=(.45, .28, .16))
def BLUE(): return stuff('greymarble', (.42, .47, .56), .30, 0., 'marble_01', 1.8, .8, .08, .02, .7, .3, worn=(.72, .74, .78), coat=.3, rounded=.01, dirt=(.3, .25, .25))
def WHITE(): return stuff('statuary', (.93, .87, .77), .36, 0., bump=.06, fine=.02, hollow=.85, hollowsize=.10, sss=.08, coat=.12, dirt=(.42, .25, .13), tone=.06)
def course(o, half, y, h, n, deep=.34, bev=.016, gap=.010, shift=0., z=None):
    """One layer of blocks round a square."""
    hz = z or half
    for t, _ in SIDES:
        L = 2 * (half if abs(math.cos(t)) > .5 else hz) - (deep * 2 if abs(math.cos(t)) < .5 else 0); w = L / n; e = [-L / 2] + [-L / 2 + w * (i + (shift if 0 < i < n else 0)) for i in range(1, n)] + [L / 2]
        for a, b in zip(e, e[1:]):
            q = (a + b) / 2; out = -deep / 2 + RNG.uniform(-.003, .003); H = hz if abs(math.cos(t)) > .5 else half; x = (H + out) * math.sin(t) + q * math.cos(t); zz = PZ + (H + out) * math.cos(t) - q * math.sin(t); o.box((x, y + h / 2, zz), (b - a - gap, h - gap * .6, deep), bev, t)
def ionic_(h, r, stone, gold, n=20, steps=34):
    """A lighter Ionic column than orn.ionic: it stands here 28 times."""
    b = r * 1.05; cap = r * 1.5; stone.box((0, b * .16, 0), (r * 2.9, b * .32, r * 2.9), .01); stone.lathe([(r * 1.34, b * .32), (r * 1.45, b * .46), (r * 1.30, b * .60), (r * 1.13, b * .70), (r * 1.25, b * .84), (r * 1.06, b)], n=32); H = h - cap
    stone.lathe([(r * (1 - .15 * x ** 1.5), b + (H - b) * x) for x in (0, .5, 1)], n=n * 4, flute=flutes(n, .10, False), cap=False); q = r * .86; gold.lathe([(q * 1.02, H - .02), (q * 1.18, H + cap * .05), (q * 1.02, H + cap * .12)], n=28); stone.lathe([(q * 1.02, H + cap * .1), (q * 1.32, H + cap * .34), (q * 1.32, H + cap * .46)], n=28)
    for i in range(12): a = i * PI / 6; gold.ball((q * 1.26 * math.sin(a), H + cap * .25, q * 1.26 * math.cos(a)), (q * .14, q * .2, q * .14), 6)
    stone.box((0, H + cap * .62, 0), (q * 2.5, cap * .30, q * 2.2), .02); stone.box((0, H + cap * .90, 0), (q * 2.9, cap * .2, q * 2.9), .015); R = q * .74
    for s in (-1, 1):
        c = np.array([s * q * 1.34, H + cap * .36, 0]); a = np.linspace(0, 2.1 * 2 * PI, steps); k = R * np.exp(-.24 * a); stone.add(*(lambda p: (np.concatenate(p.v) @ np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float).T @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T * 1. + c, p.f))(Pile().lathe([(R * .84, -q * 1.16), (R * .70, 0), (R * .84, q * 1.16)], n=20))) if 0 else None
        for z in (-1, 1):
            P = np.stack([s * k * np.sin(a), k * np.cos(a), np.full(steps, z * q * 1.16)], -1) + c; stone.tube(P, np.maximum(.18 * k, .014 * R), 6); gold.ball(c + [0, 0, z * q * 1.2], R * .20, 8)
        m = 20; b_ = np.linspace(0, 2 * PI, m, endpoint=False); stone.add(np.concatenate([np.stack([R * f * np.cos(b_), R * f * np.sin(b_), np.full(m, z * q)], -1) + c for z, f in ((-1.12, .86), (0, .66), (1.12, .86))]), [[j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i] for j in range(2) for i in range(m)] + [list(range(m))[::-1], list(range(2 * m, 3 * m))])
def four(o, name, mat, angle=35):
    """What was made for the front side only, set on all four sides of the tower."""
    v = np.concatenate(o.v) - np.array([0, 0, PZ]); return copies(mesh(name, v, o.f, mat, True, angle), [((0, 0, PZ), t, 1) for t, _ in SIDES])
def figure(name, places, cast=None, level='6'):
    """A figure from the yard in many places. cast: {part: material} overrides."""
    z = np.load(FIG + name + '.npz'); M = dict(marble=WHITE, gold=GOLD, crimson=CRIMSON, lapis=LAPIS); M.update(cast or {})
    for m in sorted(x[:-2] for x in z.files if x.endswith('_v')): copies(mesh(f'{level} {name} {m}', z[m + '_v'], z[m + '_f'], M[m](), angle=55), places)
# ================================================================ 1
Y1 = .48; LOW, TIER, UP, EAVE = 3.18, 2.20, 2.70, 2.46  # half widths: lower and upper podium; heights follow
def court():
    st, bl, g = Pile(), Pile(), Pile()
    for i, h in enumerate((4.55, 4.22, 3.89)):
        course(st, h, i * .16, .16, 9 - i, .5, .014, z=h)
    n = 12; s = 2 * 3.5 / n
    for i in range(n):
        for j in range(n): 
            x, z = -3.5 + (i + .5) * s, PZ - 3.5 + (j + .5) * s
            if max(abs(x), abs(z - PZ)) > 2.9: (bl if (i + j) % 2 else st).box((x, Y1 - .045, z), (s - .01, .10, s - .01), .006)
    # the stair that runs up to the gate, between two blocks that carry the great lions
    for i in range(6): y = Y1 - .0 - i * .08; zz = PZ + 3.89 + i * .20; [st.box((-1.12 + (k + .5) * .56, y - .08 + (-.0), zz + .0), (.55, .16, .44), .012) for k in range(4)]
    for s_ in (-1, 1):
        x = s_ * 1.72; z = PZ + 4.42; st.box((x, .07, z), (1.12, .14, 1.72), .02); st.box((x, .36, z), (.96, .46, 1.56), .015); st.box((x, .645, z), (1.10, .11, 1.70), .025); g.sweep([(0, 0), (.022, .005), (.022, .035), (0, .04)], [(x + a * .48, .55, z + b * .78) for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))], True); bl.box((x, .345, z + .78), (.74, .28, .03), .01); bl.box((x + s_ * .48, .345, z), (.03, .28, 1.3), .01)
        meander(g, (x - .34, z + .795), (x + .34, z + .795), .27, .15, t=.018, normal=(0, 1)); meander(g, (x + s_ * .495, z - .6), (x + s_ * .495, z + .6), .27, .15, t=.018, normal=(s_, 0))
    st.make('1 steps', MARBLE()); bl.make('1 paving', BLUE()); g.make('1 gold', GOLD())
# ================================================================ 2
def anthemion(g, t, half, a, b, y, s, n):
    """Palmettes and lilies by turns along a side."""
    for i in range(n): u = a + (b - a) * (i + .5) / n; x, z = wall(t, half, u, .0); q = PAL if i % 2 else PAL2; g.moved(q, (x, y, z), t, s)
PAL, PAL2 = Pile(), Pile()
def light_palmette(o, n, long):
    for i in range(n): a = (i - (n - 1) / 2) / max(n - 1, 1) * 2.5; L = (.82 - .30 * abs(a) / 1.25) * long; t = np.linspace(0, 1, 5); o.tube(np.stack([np.sin(a) * L * t + .15 * np.sign(a) * t ** 2 * abs(a), np.cos(a) * L * t + .12 - .1 * t ** 2 * abs(a), .05 + .07 * np.sin(PI * t)], -1), .078 * np.sin(PI * np.clip(t * .8 + .2, 0, 1)) ** .8 + .004, 5, side=(0, 0, 1), flat=.6)
    for h in (-1, 1): k = np.linspace(0, 2.6 * PI, 13); rr = .17 * np.exp(-.17 * k); o.tube(np.stack([h * (.22 - rr * np.cos(k)), .06 + rr * np.sin(k), np.full(13, .04)], -1), np.maximum(rr * .24, .018), 4)
light_palmette(PAL, 7, 1.); light_palmette(PAL2, 3, .92)
def lower():
    st, ro, g, lp = (Pile() for _ in range(4)); y = Y1; L = LOW
    st.sweep([(0, 0), (.20, 0), (.20, .12), (.17, .15), (.17, .17), (.19, .20), (.17, .24), (.10, .26), (.06, .33), (0, .34)], at3(sq(L), y), True); g.sweep([(.06, .318), (.085, .325), (.085, .345), (.0, .36)], at3(sq(L), y), True); hs = .345; yy = y + .34
    for i in range(3): course(st if i != 1 else ro, L, yy + i * hs, hs, 7, shift=(i % 2) * .5 - .0 if i % 2 else 0, bev=.022, gap=.006)
    yy += 3 * hs; lp.box((0, yy + .20, PZ), (2 * L - .03, .40, 2 * L - .03)); g.sweep([(0, 0), (.03, .005), (.04, .03), (.03, .05), (0, .055)], at3(sq(L - .01), yy), True)
    q = Pile(); anthemion(q, 0, L - .012, -L + .03, L - .03, yy + .055, .30, 22); four(q, '2 palmettes', GOLD())
    c = yy + .40; st.sweep([(-.02, 0), (.04, 0), (.05, .03), (.10, .06), (.10, .09), (.26, .11), (.26, .18), (.29, .21), (.30, .25), (0, .26)], at3(sq(L), c - .01), True); g.sweep([(.255, .115), (.275, .12), (.275, .165), (.255, .17)], at3(sq(L), c - .01), True); dentils(st, sq(L), c + .045, .045, .085, True); st.box((0, c + .10, PZ), (2 * L, .28, 2 * L), .01); top = c + .25; print('ledge at', round(top, 3))
    for n_, p, m in (('stone', st, MARBLE()), ('rose', ro, ROSY()), ('gold', g, GOLD()), ('lapis', lp, LAPIS())): p.make('2 ' + n_, m)
    return top
def gate():
    """A porch of four columns before double doors of bronze and gold."""
    st, g, lp, cr, br = (Pile() for _ in range(5)); z0 = PZ + LOW; y = Y1; H = 1.84; W = 1.02; zc = z0 + .62; cs, cg = Pile(), Pile(); ionic_(H, .105, cs, cg); a, b = cs.make('2 gate column', MARBLE()), cg.make('2 gate column gold', GOLD()); pl = [((x, y, zc), 0, 1) for x in (-W, -.62, .62, W)] + [((s * W, y, z0 + .16), 0, 1) for s in (-1, 1)]; copies(a, pl); copies(b, pl)
    e = y + H; st.box((0, e + .09, z0 + .37), (2 * W + .26, .18, .76), .012); g.box((0, e + .195, z0 + .37), (2 * W + .30, .03, .80), .008); lp.box((0, e + .32, z0 + .37), (2 * W + .24, .23, .74)); [rosette(g, (x, e + .325, z0 + .745), .085, 0, 8) for x in np.linspace(-W + .05, W - .05, 9)]; st.sweep(cornice(.16, .17), [(W + .12, e + .43, z0), (W + .12, e + .43, z0 + .74), (-W - .12, e + .43, z0 + .74), (-W - .12, e + .43, z0)][::-1]) ; st.box((0, e + .515, z0 + .37), (2 * W + .26, .17, .76)); r = e + .60; hw = W + .30; ph = .62
    g.sweep([(.155, .14), (.175, .145), (.175, .175), (.15, .18)], [(W + .12, e + .43, z0), (W + .12, e + .43, z0 + .74), (-W - .12, e + .43, z0 + .74), (-W - .12, e + .43, z0)][::-1])
    st.plate([(-hw, 0), (hw, 0), (0, ph)], .80, (0, r, z0 - .1)); lp.plate([(-hw + .34, .0), (hw - .34, .0), (0, ph - .15)], .02, (0, r + .045, z0 + .70))
    for s in (-1, 1): LL = math.hypot(hw, ph); an = math.atan2(ph, hw); R = np.array([[math.cos(an), s * math.sin(an), 0], [-s * math.sin(an), math.cos(an), 0], [0, 0, 1]]); st.moved(Pile().box((0, .05, 0), (LL + .06, .09, 1.06), .015), (s * hw / 2, r + ph / 2, z0 + .36), R); g.moved(Pile().box((0, .105, .50), (LL + .08, .035, .06), .01), (s * hw / 2, r + ph / 2, z0 + .36), R)
    c = (0, r + .20, z0 + .72); g.ball(c, (.085, .085, .05), 14); [g.tube([np.array(c) + np.array([math.sin(k) * q, math.cos(k) * q, .01]) for q in (.1, .13, .165 if j % 2 else .205)], [.016, .014, .002], 6) for j, k in enumerate(np.linspace(0, 2 * PI, 20, endpoint=False))]
    for s in (-1, 1): [g.moved(PAL, (s * (.36 + .22 * i), r + .05, z0 + .71), 0, .27 - .08 * i) for i in range(2)]
    palmette(g, (0, r + ph + .09, z0 + .72), .52, 0, 9); [palmette(g, (s * (hw - .04), r + .06, z0 + .74), .34, 0, 7) for s in (-1, 1)]
    # the doors
    dw, dh = .46, 1.56; [st.box((s * (dw + .08), y + dh / 2, z0 + .05), (.16, dh, .14), .012) for s in (-1, 1)]; st.box((0, y + dh + .07, z0 + .06), (2 * dw + .44, .15, .18), .012); [g.box((s * (dw + .008), y + dh / 2, z0 + .125), (.02, dh, .02), .004) for s in (-1, 1)]; cr.box((0, y + 1.0, z0 + .012), (2 * W + .1, 1.66, .02))
    for s in (-1, 1):
        x = s * dw / 2; br.box((x, y + .60, z0 + .07), (dw - .012, 1.20, .07), .008); [g.box((x + q * (dw / 2 - .035), y + .60, z0 + .11), (.035, 1.18, .022), .006) for q in (-1, 1)]
        for j in range(5): g.box((x, y + .03 + j * .285, z0 + .11), (dw - .03, .035, .022), .006)
        for j in range(4): (rosette if j != 2 else palmette)(g, (x, y + .172 + j * .285 - (.10 if j == 2 else 0), z0 + .10), .10 if j != 2 else .22, 0, 8 if j != 2 else 7)
        [g.ball((x + q * (dw / 2 - .035), y + .03 + j * .285, z0 + .128), .016, 6) for q in (-1, 1) for j in range(5)]
    # a gold lattice over the doors with the light of the lamps behind it
    lit = Pile().box((0, y + 1.385, z0 + .05), (2 * dw, .33, .02)).make('2 gate light', stuff('lamplight', (1., .5, .2), 1., emit=(1., .42, .10), glow=3.2, hollow=0, bump=0)); [g.tube([(u - .0, y + 1.225, z0 + .10), (u + v, y + 1.545, z0 + .10)], .010, 6) for u in np.linspace(-dw + .0, dw - .15, 6) for v in (.15, -.0)]; g.box((0, y + 1.215, z0 + .10), (2 * dw, .035, .05), .006)
    for n_, p, m in (('stone', st, MARBLE()), ('gold', g, GOLD()), ('lapis', lp, LAPIS()), ('crimson', cr, CRIMSON()), ('bronze', br, stuff('doorbronze', (.16, .085, .045), .32, 1., bump=.2, fine=.02, hollow=.6))): p.make('2 gate ' + n_, m)
# ================================================================ 3
def upper(y):
    st, g, lp, ro, cr3 = (Pile() for _ in range(5)); L = UP
    st.sweep([(0, 0), (.09, 0), (.09, .07), (.05, .10), (.05, .12), (0, .15)], at3(sq(L), y), True); [course(st if i % 2 == 0 else ro, L, y + .02 + i * .37, .37, 6, shift=.5 * (i % 2), bev=.018, gap=.006) for i in range(4)]; w0, w1 = y + .20, y + 1.44
    for t, _ in SIDES:  # lapis panels behind the statues, gold frames, pilasters between
        us = stands(t); 
        for u in us: x, z = wall(t, L, u, .004); lp.box((x, (w0 + w1) / 2, z), (.56, w1 - w0, .03), .004, t); [g.box((wall(t, L, u + s * .285, .018)[0], (w0 + w1) / 2, wall(t, L, u + s * .285, .018)[1]), (.028, w1 - w0 + .03, .034), .006, t) for s in (-1, 1)]; [g.box((x, h, z), (.60, .028, .06), .006, t) for h in (w0, w1)]
    for s in (-1, 1): shield(g, cr3, (s * .86, y + 1.02, PZ + L + .005), .27)
    f = y + 1.50; g.sweep([(0, 0), (.035, .006), (.045, .03), (.035, .055), (0, .06)], at3(sq(L - .005), f), True); lp.box((0, f + .34, PZ), (2 * L - .04, .64, 2 * L - .04)); c = f + .665; g.sweep([(0, 0), (.03, .005), (.04, .025), (.03, .045), (0, .05)], at3(sq(L - .005), c - .03), True)
    NB = 5; k = 2 * L / NB; s = k / 3.56
    for i, pick in ((0, (0, 2)), (1, (1, 3))):
        z_ = np.load(FIG + f'battle{i}.npz'); pl = []
        for n_, (t, _) in enumerate(SIDES):
            for j in range(NB):
                if (j + n_) % 2 == i: x, z = wall(t, L - .02, -L + (j + .5) * k, .0); pl.append(((x, f + .062, z), t, (s * (1 if (j // 2) % 2 == 0 else -1), s, s * .9)))
        vs = [z_[q] for q in z_.files if q.endswith('_v')]; fs = [z_[q] for q in z_.files if q.endswith('_f')]; copies(mesh(f'3 battle {i}', vs[0], fs[0], GOLD(), angle=60), pl)
    st.sweep([(-.02, 0), (.04, 0), (.05, .03), (.09, .05), (.09, .08), (.24, .10), (.24, .17), (.27, .20), (.28, .24), (0, .25)], at3(sq(L), c + .01), True); g.sweep([(.235, .105), (.255, .11), (.255, .155), (.235, .16)], at3(sq(L), c + .01), True); dentils(st, sq(L), c + .065, .042, .075, True); st.box((0, c + .12, PZ), (2 * L, .25, 2 * L)); top = c + .255
    for i, q in enumerate((2.56, 2.42)): course(st, q, top - .01 + i * .11, .115, 6, .5, .010); st.box((0, top + .10, PZ), (4.6, .2, 4.6))
    for n_, p, m in (('stone', st, MARBLE()), ('rose', ro, ROSY()), ('gold', g, GOLD()), ('crimson', cr3, CRIMSON()), ('lapis', lp, LAPIS())): p.make('3 ' + n_, m)
    print('floor of the hall', round(top + .215, 3)); return top + .215
def stands(t): return [-2.28, -1.56, 1.56, 2.28] if t == 0 else [-2.2, -1.1, 0, 1.1, 2.2]
# ================================================================ 4
NC, RC = 8, 2.24
def ring(half, n): u = np.linspace(-half, half, n); return [(x, z) for x in u for z in u if max(abs(x), abs(z)) > half - 1e-6]
def hall(y):
    H = 2.28; cs, cg = Pile(), Pile(); ionic_(H, .118, cs, cg); pl = [((x, y, PZ + z), 0 if abs(z) > RC - .01 else PI / 2, 1) for x, z in ring(RC, NC)]; copies(cs.make('4 column', MARBLE()), pl); copies(cg.make('4 column gold', GOLD()), pl)
    st, g, lp, cr = (Pile() for _ in range(4)); C = 1.62; cr.box((0, y + H / 2, PZ), (2 * C, H, 2 * C), .01); st.sweep([(0, 0), (.06, 0), (.06, .14), (.03, .18), (0, .19)], at3(sq(C), y), True); g.sweep([(0, 0), (.03, .01), (.03, .04), (0, .05)], at3(sq(C), y + .19), True); g.sweep([(0, 0), (.05, .03), (.05, .07), (0, .08)], at3(sq(C), y + H - .36), True)
    G4 = Pile()
    for t, nn in SIDES[:1]:
        g_ = g; g = G4; a, b = wall(t, C, -C + .1, .002), wall(t, C, C - .1, .002); meander(g, a, b, y + H - .26, .18, t=.02, normal=nn)
        for i in range(NC - 1): u = (i - (NC - 2) / 2) * 2 * RC / (NC - 1); x, z = wall(t, C, u, .0); rosette(g, (x, y + H - .62, z), .13, t, 8) if abs(u) < C else None; 
        for i in range(NC): u = (i - (NC - 1) / 2) * 2 * RC / (NC - 1); x, z = wall(t, C, u, .01); g.box((x, y + 1.05, z), (.05, 1.75, .03), .008, t) if abs(u) < C else None
        g = g_
    st.box((0, y + H - .02, PZ), (2 * RC + .1, .05, 2 * RC + .1))
    # entablature
    e = y + H; L = RC + .15
    for i, h in enumerate((.085, .09, .095)): st.box((0, e + (0, .085, .175)[i] + h / 2, PZ), (2 * (L + i * .018), h, 2 * (L + i * .018)), .005)
    L += .036; g.sweep([(0, 0), (.02, .004), (.03, .02), (.02, .036), (0, .04)], at3(sq(L), e + .268), True); lp.box((0, e + .43, PZ), (2 * L - .01, .27, 2 * L - .01))
    anthemion(G4, 0, L - .006, -L + .02, L - .02, e + .315, .245, 20); four(G4, '4 gold of a side', GOLD())
    g.sweep([(0, 0), (.02, .004), (.03, .02), (.02, .036), (0, .04)], at3(sq(L), e + .555), True); dentils(st, sq(L), e + .64, .052, .10, True); st.box((0, e + .68, PZ), (2 * L, .19, 2 * L)); st.sweep([(.0, 0), (.12, 0), (.13, .03), (.30, .05), (.30, .13), (.33, .16), (.36, .20), (.37, .25), (0, .26)], at3(sq(L), e + .69), True); g.sweep([(.295, .055), (.315, .06), (.315, .115), (.295, .12)], at3(sq(L), e + .69), True); g.sweep([(.355, .215), (.385, .22), (.385, .255), (.35, .265)], at3(sq(L), e + .69), True); st.box((0, e + .82, PZ), (2 * L + .1, .24, 2 * L + .1))
    for n_, p, m in (('stone', st, MARBLE()), ('gold', g, GOLD()), ('lapis', lp, LAPIS()), ('crimson', cr, stuff('chamber', (.40, .028, .022), .42, bump=.2, fine=.015, hollow=.6, tone=.25, coat=.2))): p.make('4 ' + n_, m)
    print('eaves', round(e + .94, 3)); return e + .94, L + .37
# ================================================================ 5
def EAVES(g, y, L):
    q = Pile()
    for i in range(11): u = (i - 5) * 2 * (L - .30) / 11; x, z = wall(0, L - .06, u); q.moved(PAL if i % 2 == 0 else PAL2, (x, y - .01, z), 0, .36 if i % 2 == 0 else .30)
    four(q, '5 palmettes', GOLD()); return g
def roof(y, L):
    st, g, ro = Pile(), Pile(), Pile(); n = 24; h = .084; a, b = L - .22, 1.40
    for i in range(n):
        q = a + (b - a) * i / (n - 1); m = max(3, round(2 * q / .78)); course(ro if i % 4 in (2, 3) else st, q, y + i * h, h, m, min(.36, q), .010, .007, shift=.5 * (i % 2)); 
        if i % 4 == 3: g.sweep([(-.01, h - .034), (.012, h - .034), (.012, h + .002), (-.01, h + .004)], at3(sq(q), y + i * h), True)
    st.box((0, y + n * h / 2, PZ), (2 * b - .05, n * h - .01, 2 * b - .05)); [st.box((0, y + h * (i + .5), PZ), (2 * (a + (b - a) * i / (n - 1)) - .5, h * .98, 2 * (a + (b - a) * i / (n - 1)) - .5)) for i in range(n)]
    # gold along the eaves: palmettes, the big ones on the corners
    [palmette(g, (sx * (L - .10), y, PZ + sz * (L - .10)), .74, math.atan2(sx, sz), 9) for sx in (-1, 1) for sz in (-1, 1)]
    st.make('5 pyramid', MARBLE()); ro.make('5 pyramid rose', ROSY()); g = EAVES(g, y, L); g.make('5 gold', GOLD()); return y + n * h, b
# ================================================================ 6
def company(ledge, hall_y, eave, L):
    """Everyone who stands guard."""
    who = ['warrior', 'lady', 'elder', 'queen']; P = {k: [] for k in who}; order = {0: 'warrior lady queen warrior', 1: 'elder lady warrior queen elder', 2: 'warrior queen elder lady warrior', 3: 'elder queen warrior lady elder'}; st, g = Pile(), Pile(); s = 1.42 / 1.80
    for k, (t, _) in enumerate(SIDES):
        for u, n in zip(stands(t), order[k].split()): x, z = wall(t, UP, u, .25); st.box((x, ledge + .07, z), (.54, .16, .42), .016, t); g.sweep([(0, 0), (.012, .003), (.012, .022), (0, .025)], [(x + a * .27 * math.cos(t) + b * .21 * math.sin(t), ledge + .10, z - a * .27 * math.sin(t) + b * .21 * math.cos(t)) for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))], True); P[n].append(((x, ledge + .15, z), t + RNG.uniform(-.1, .1), s))
    for n in who: figure(n, P[n])
    P = {k: [] for k in who}; d = 2 * RC / (NC - 1)
    for k, (t, _) in enumerate(SIDES):
        for i in range(NC - 1): u = (i - (NC - 2) / 2) * d; x, z = wall(t, RC - .05, u); st.box((x, hall_y + .09, z), (.36, .18, .34), .012, t); P[who[(i * 1 + k) % 4]].append(((x, hall_y + .18, z), t, .66))
    for n in who: figure(n + 's', P[n])
    z = PZ + 4.42; figure('lion', [((s * 1.72, .70, z + .16), -s * .10, .98) for s in (-1, 1)])
    small = [((s * 3.52, Y1, PZ + 3.52), s * .25, .62) for s in (-1, 1)] + [((s * 3.60, Y1 - .0, PZ + q), s * PI / 2, .58) for s in (-1, 1) for q in (-2.6, -.6, 1.4)]; st.make('6 plinths', MARBLE()); g.make('6 plinth gold', GOLD()); figure('lions', small)
    G = Pile(); fires = []
    for s in (-1, 1): tripod(G, (s * 2.62, .0 + Y1 - .16 * 2, PZ + 4.36), 1.42, .36); fires.append((s * 2.62, Y1 - .32 + 1.28, PZ + 4.36, .72, 90)); 
    G.make('6 braziers', GOLD()); return fires
# ================================================================ 7
def chariot(y):
    """The team of four, the car with its sun, Mausolus and Artemisia."""
    st, g, lp, cr = (Pile() for _ in range(4)); b, d = 1.58, 1.46; y -= .04; st.box((0, y + .05, PZ), (2 * b + .1, .10, 2 * d + .1), .02); lp.box((0, y + .24, PZ), (2 * b - .12, .30, 2 * d - .12)); st.box((0, y + .41, PZ), (2 * b + .12, .09, 2 * d + .12), .02); st.sweep([(-.1, .0), (.0, .0), (.05, .05), (0, .06)], at3(sq(b - .02, d - .02), y + .31), True)
    path = lambda q: [(b - .06 + q, PZ + d - .06 + q), (b - .06 + q, PZ - d + .06 - q), (-b + .06 - q, PZ - d + .06 - q), (-b + .06 - q, PZ + d - .06 + q)]; g.sweep([(0, 0), (.02, .005), (.03, .03), (0, .04)], at3(path(0), y + .10), True); g.sweep([(.0, 0), (.02, 0), (.02, .03), (0, .03)], at3(path(.12), y + .405), True)
    for t, nn in SIDES: w = b - .06 if abs(math.cos(t)) > .5 else d - .06; f = (d if abs(math.cos(t)) > .5 else b) - .06; A_ = lambda u: (f * math.sin(t) + u * math.cos(t), PZ + f * math.cos(t) - u * math.sin(t)); [rosette(g, (A_(u)[0], y + .235, A_(u)[1]), .105, t, 10) for u in np.linspace(-w + .2, w - .2, 7)]
    Y = y + .455; s = .86; keep = {o: len(o.v) for o in (g, lp, cr)}; was = {o.name for o in bpy.data.objects}
    for n, pl in (('horse0', [(-.43, .0, -.15), (1.12, -.08, .30)]), ('horse1', [(.43, .03, .15), (-1.12, -.08, -.30)])): figure(n, [((x, Y - .055 * s, PZ + .36 + z), t, s) for x, z, t in pl], dict(gold=GOLD), '7')
    # the car: a curved breastwork with a sun, two wheels of eight spokes, a pole
    cz = PZ - .66; LIFT = .14; fl = Y + .30 + LIFT; lp.box((0, Y + .085, PZ - .88), (1.75, .17, 1.05), .02); g.sweep([(0, 0), (.02, .004), (.02, .03), (0, .035)], [(x, Y + .13, PZ - .88 + z) for x, z in ((.875, .525), (.875, -.525), (-.875, -.525), (-.875, .525))], True); a = np.linspace(-2.15, 2.15, 49); rx, rz = .47, .40; hgt = .50 + .13 * np.cos(a * 1.4) ** 2 * (np.abs(a) < 1.15) - .12 * sst(1.2, 2.15, np.abs(a)); F = lambda h, o: np.stack([(rx + o) * np.sin(a), fl + h * hgt, cz + (rz + o) * np.cos(a)], -1); n = 49; i = [[j * n + k, j * n + k + 1, (j + 1) * n + k + 1, (j + 1) * n + k] for j in range(4) for k in range(n - 1)]
    lay = np.linspace(0, 1, 5); g.add(np.concatenate([F(h, .03 * math.sin(h * PI)) for h in lay]), i); g.add(np.concatenate([F(h, -.02) for h in lay]), [q[::-1] for q in i]); g.tube(F(1, .0), .026, 8); g.tube(F(0, .01), .030, 8); g.tube(F(.86, .03), .010, 6); g.tube(F(.14, .03), .010, 6); [g.ball(F(1, 0)[k], .042, 10) for k in (0, -1)]
    lp.add(np.concatenate([F(h, .036 * math.sin(h * PI) + .004) for h in np.linspace(.2, .8, 4)]), i[:3 * (n - 1)])
    for k in (24, 10, 38): p = F(.5, .045)[k]; rosette(g, p, .15 if k == 24 else .12, a[k], 12)
    for k in (17, 31, 4, 44): p = F(.22, .04)[k]; g.moved(PAL, p, a[k], .26)
    g.box((0, fl - .02, cz - .08), (.86, .05, .74), .02); 
    for s_ in (-1, 1):
        R = .36; x = s_ * .58; c = np.array([x, Y + R + .01 + LIFT, cz - .05]); t = np.linspace(0, 2 * PI, 49); ring_ = lambda r: np.stack([np.full(49, 0.), r * np.sin(t), r * np.cos(t)], -1) + c; g.tube(ring_(R), .036, 8); g.tube(ring_(R - .065), .016, 6); [g.ball(ring_(R + .03)[k], .022, 6) for k in range(0, 48, 3)]
        for k in range(8): q = k * PI / 4; v = np.array([0, math.sin(q), math.cos(q)]); m = np.linspace(.06, R - .03, 7); g.tube(c + np.outer(m, v), .020 + .014 * np.sin(np.linspace(0, PI, 7)) ** 2 - .006 * np.cos(np.linspace(0, 4 * PI, 7)), 6)
        h = Pile(); h.lathe([(.085, -.06), (.10, -.03), (.085, .0), (.06, .05), (.075, .07), (.05, .11), (.01, .13)], n=18); Rx = np.array([[0, s_, 0], [0, 0, 1.], [1., 0, 0]]); g.moved(h, c, np.array([[0, s_, 0], [1., 0, 0], [0, 0, -s_ * 1.]]).T if 0 else np.array([[0, s_ * 1., 0], [0, 0, 1.], [s_ * 1., 0, 0]]))
    g.tube([(-.55, Y + .37 + LIFT, cz - .05), (.55, Y + .37 + LIFT, cz - .05)], .035, 8); g.tube([(0, fl, cz + .35), (0, fl + .05, cz + .6), (0, Y + .62, PZ + .25), (0, Y + .80, PZ + .55)], .026, 8); g.tube([(-.55, Y + .78, PZ + .45), (-.3, Y + .84, PZ + .48), (0, Y + .80, PZ + .50), (.3, Y + .84, PZ + .48), (.55, Y + .78, PZ + .45)], .022, 8)
    S = .70; ky = fl + .04; figure('king', [((-.19, ky, cz + .0), .0, S)], dict(marble=WHITE), '7'); figure('queen', [((.22, ky, cz - .06), .0, S)], dict(marble=WHITE), '7')
    for hand, hx in (((.224, 1.15, .454), (.50, 1.26)), ((-.176, 1.211, .488), (-.50, -1.26))):  # the reins
        p0 = np.array([-.19, ky, cz]) + np.array(hand) * S
        for x in hx: p1 = np.array([x * .97, Y + 1.10, PZ + .62 - .1 * (abs(x) > .5)]); t = np.linspace(0, 1, 14)[:, None]; q = p0 + (p1 - p0) * t - np.array([0, .10, 0]) * np.sin(PI * t); cr.tube(q, .009, 5)
    K = 1.26; grow = lambda v: (np.asarray(v) - [0, Y, PZ]) * K + [0, Y, PZ]
    for o in (g, lp, cr): o.v = [x if i < keep[o] else grow(x) for i, x in enumerate(o.v)]
    for o in list(bpy.data.objects):
        if o.name.startswith('7 ') and o.name not in was: m = np.array(o.matrix_world); o.matrix_world = Matrix((np.array(Matrix.Translation(up((0, Y, PZ)))) @ np.diag([K, K, K, 1]) @ np.array(Matrix.Translation(-Vector(up((0, Y, PZ))))) @ m).tolist())
    G = Pile(); fires = []
    for sx in (-1, 1): G.lathe([(.07, 0), (.10, .03), (.03, .07), (.03, .14), (.13, .20), (.17, .27), (.15, .27), (.02, .22)], (sx * (b - .05), Y, PZ + d - .05 - .0), 24); fires.append((sx * (b - .05), Y + .22, PZ + d - .05, .36, 26))
    G.make('7 fire bowls', GOLD())
    for n_, p, m in (('stone', st, MARBLE()), ('gold', g, GOLD()), ('lapis', lp, LAPIS()), ('reins', cr, CRIMSON())): p.make('7 ' + n_, m)
    return fires
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def glow(fires, hall_y, kind):
    stuff('flame', (1, .3, .03), 1., emit=(1., .17, .008), glow=2.8 if kind == 'night' else 1.5, hollow=0, bump=0); rng = np.random.default_rng(3); night = kind == 'night'; k = 2.3 if night else .45
    for i, (x, y, z, h, p) in enumerate(fires): flame((x, y, z), h, rng, 'flame'); lamp((x, y + h * .8, z + .05), p * k * (.8 if p < 50 else 1), WARM, .18)
    q = {'night': 64., 'dusk': 30.}.get(kind, 7.)  # lamps between the columns and the chamber
    for t, _ in SIDES: [lamp((*wall(t, 1.9, u)[:1], hall_y + 1.55, wall(t, 1.9, u)[1]), q, (1., .46, .13), .12) for u in (-1.3, 0, 1.3)]
    lamp((0, Y1 + 1.5, PZ + LOW + .42), 30 if night else 4, WARM, .1)
    if night:
        for t, _ in SIDES[:2] + SIDES[3:]:  # bowls of oil on the ledge light the great statues from below
            for u in ((-1.92, 1.92) if t == 0 else (-1.65, -.55, .55, 1.65)): x, z = wall(t, UP, u, .44); lamp((x, 2.72, z), 11, WARM, .08)
        for t, _ in SIDES[:2] + SIDES[3:]: [lamp((wall(t, 2.9, u)[0], 9.5, wall(t, 2.9, u)[1]), 9, WARM, .3) for u in (-1.7, 0, 1.7)]
        n = N(bpy.context.scene.world); bg = n.n['Background']; c = bg.inputs[0].links[0].from_socket; n.to(bg.inputs[0], n.mix(1., c, (.28, .50, 1.25), 'MULTIPLY'))
        r = np.random.default_rng(1); d = r.normal(size=(1500, 3)); d[:, 1] = np.abs(d[:, 1]) * .8 + .03; d /= np.linalg.norm(d, axis=1)[:, None]; w = .11 + .26 * r.random(1500) ** 6; O = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1.]]); V = (d[:, None] * 420 + O[None] * w[:, None, None]).reshape(-1, 3); T = np.array([[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]); mesh('stars', V, (np.arange(1500)[:, None, None] * 4 + T[None]).reshape(-1, 3), stuff('star', (0, 0, 0), 1., emit=(.75, .85, 1.), glow=5., hollow=0, bump=0), smooth=False)
def setting():
    def hgt(x, z): r = np.hypot(x, z * .9); far = np.clip((r - 9) / 22, 0, 1); return -.03 + (fbm(x, z, 6., 5) - .5) * .5 * np.clip((r - 7.5) / 5, 0, 1) - 4.5 * sst(-13, -26, z + 2. * np.sin(x * .2)) + 7 * sst(20, 46, np.abs(x)) * fbm(x + 50, z, 18, 2) * sst(-60, -20, z)
    ground(hgt, sward('field', (.13, .17, .045), (.3, .27, .1)), 80, 320, -60, 40); g = lambda x, z: float(hgt(np.array([float(x)]), np.array([float(z)]))[0])
    sea = stuff('sea', (.012, .06, .10), .10, 0., bump=.5, fine=.6, hollow=0, coat=.5, tone=.3); x, z = 400., -700.; mesh('sea', [[-x, -1.3, z], [x, -1.3, z], [x, -1.3, -12], [-x, -1.3, -12]], [[0, 3, 2, 1]], sea)
    hx, hz = np.meshgrid(np.linspace(-330, 330, 260), np.linspace(-420, -230, 60)); e = np.exp(-((hz + 320) / 45) ** 2); hy = -4 + 62 * e * (fbm(hx, hz, 120, 9) ** 1.6) * (.25 + .75 * sst(20, 170, np.abs(hx + 20))); i = np.arange(hx.size).reshape(hx.shape); mesh('headland', np.stack([hx, hy, hz], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), stuff('haze', (.16, .17, .22), 1., hollow=0, bump=0, tone=.3))
    P = Pile(); r = np.random.default_rng(3)
    for j in range(20):
        for k in range(5): P.box(((k - 2) * .78 + r.uniform(-.02, .02), -.045, PZ + 5.1 + j * .78), (.765, .12, .765), .02)
    P.make('way', stuff('pave', (.52, .42, .30), .6, 0., 'marble_01', 1.5, .8, .2, .03, .7, .3, worn=(.7, .6, .46), dirt=(.3, .25, .12)))
    q = cypress(6.5, 1); pl = []
    for x, z, s in [(-6.6, -6.2, .95), (-8.0, -7.6, 1.15), (6.6, -6.4, .9), (8.0, -7.8, 1.15), (-9.6, -6.6, 1.0), (9.8, -6.6, 1.05), (-12.6, -7, 1.2), (13, -7.5, 1.2), (-5.3, -8.6, .8), (5.4, -8.8, .8)] + [(x_, r.uniform(-12, -8), r.uniform(.8, 1.2)) for x_ in list(np.linspace(-40, -14, 12)) + list(np.linspace(14, 40, 12))]: pl.append(((x, g(x, z) - .1, z), r.random() * 6, s))
    copies(q, pl)
def build(look='', land=True, kind='gold'):
    court(); y = lower(); gate(); h = upper(y); e, L = hall(h); top, b = roof(e, L); print('top of the steps', round(top, 2)); f = company(y, h, e, L); f += chariot(top)
    obs = [o for o in bpy.data.objects if o.type == 'MESH']; tri = lambda m: sum(len(p.vertices) - 2 for p in m.polygons) if len(m.polygons) < 4000 or True else 0; c = {m.name: tri(m) for m in {o.data for o in obs}}; print('triangles with all copies', sum(c[o.data.name] for o in obs), 'of different meshes', sum(c.values())); tops = [max((o.matrix_world @ Vector(v))[2] for v in o.bound_box) for o in obs]; print('height', round(max(tops), 2)); T = {}; [T.__setitem__(o.data.name, T.get(o.data.name, 0) + c[o.data.name]) for o in obs]; print({k: v // 1000 for k, v in sorted(T.items(), key=lambda q: -q[1])[:22]})
    glow(f, h, kind)
    if land: setting()
SKY = dict(gold=dict(sky='kloofendal_48d_partly_cloudy_puresky', strength=.60, turn=120, sun=(-54, 23), tint=(1., .57, .25), power=5.8, exposure=.08), sun2=dict(turn=20), night=dict(sun=(-58, 38), power=1.0, tint=(.36, .55, 1.), strength=.16, exposure=.45))
VIEWS = dict(front=((-3.4, 3.0, 28.5), (0, 6.35, 0), 29.5), hero=((-7.6, 1.5, 15.2), (.15, 6.35, 0), 42), top=((-1.5, 11.6, 8.6), (0, 11.55, PZ), 33), frieze=((-3.9, 2.6, 7.2), (-.9, 3.05, 2.2), 30))
if __name__ == '__main__':
    import argparse; a = argparse.ArgumentParser(); a.add_argument('--view', default='hero'); a.add_argument('--light', default='gold'); a.add_argument('--w', type=int, default=560); a.add_argument('--h', type=int, default=700); a.add_argument('--s', type=int, default=12); a.add_argument('--look', default=''); a.add_argument('--bare', action='store_true'); a.add_argument('--out', default=''); a.add_argument('--sky', default=''); o = a.parse_args()
    start(); light(o.light, **SKY.get(o.sky or o.light, {})); build(o.look, not o.bare, o.light)
    for v in o.view.split(','): camera(*VIEWS[v]); f = o.out or f'out/halicarnassus-{v}-{o.light}.png'; picture(f, o.w, o.h, o.s); bloom(f)
