// What a wonder is made of: a list of pieces, each belonging to one of the seven levels, in the order in which they are laid.
import { dice } from './math.mjs';

/// How a kind of stone is cut and worn: see StoneMaterial in the game. `raw` is its colour before the wonder is finished.
export const STUFF = {
  limestone: { scale: 2.0, bump: 1.0, dust: .30, rough: 1, tone: .65, pits: 1, raw: [.80, .64, .45] },
  marble: { scale: 1.6, bump: .35, dust: .10, rough: .62, tone: .30, pits: .35, raw: [.74, .66, .54] },
  brick: { scale: 3.2, bump: 1.1, dust: .30, rough: 1, tone: .75, pits: 1, raw: [.60, .40, .25] },
  glaze: { scale: 2.4, bump: .25, dust: .04, rough: .30, tone: .25, pits: .15, raw: [.50, .34, .22] },
  tile: { scale: 3.0, bump: .7, dust: .15, rough: .9, tone: .6, pits: .8, raw: [.50, .24, .12] },
  rock: { scale: 1.1, bump: 1.6, dust: .20, rough: 1, tone: 1, pits: 1, raw: [.58, .47, .34] },
  shade: { scale: 1.0, bump: .3, dust: 0, rough: 1, tone: .3, pits: .3, raw: [.045, .030, .022] },
};
export const STUFFS = Object.keys(STUFF);

export class Plan {
  constructor(name, { top, half, front, seed = 7 }) { Object.assign(this, { name, top, half, front, pieces: [], fires: [], stage: 0, d: dice(seed) }); }
  /// Everything put down from here on belongs to level `n` of this wonder.
  level(n) { this.stage = n; return this; }
  /// A flame that burns from this level on, `size` high.
  fire(at, size) { this.fires.push({ stage: this.stage, at, size }); return this; }
  /// A statue that rises in `n` courses, from the share `a` of its height to the share `b`.
  flow(shape, at, size, n, { a = 0, b = 1, last = false, ...look } = {}) { for (let i = 0; i < n; i++) this.put(shape, at, size, { ...look, part: [a + (b - a) * i / n, a + (b - a) * (i + 1) / n], last: last && i === n - 1 }); return this; }
  /// `at` is where the shape's own origin goes. Stone takes a `stuff` and a colour; painted shapes carry their own colours.
  /// `part`: this piece is one course of a statue, from `part[0]` to `part[1]` of its height, instead of a thing of its own.
  put(shape, at, size = 1, { turn = 0, stuff = null, tint = [1, 1, 1], vary = .5, jitter = 0, part = null, last = false } = {}) {
    const s = Array.isArray(size) ? size : [size, size, size], t = Array.isArray(turn) ? turn : [0, turn, 0], v = this.d.roll(), k = 1 + (v - .5) * jitter, w = (this.d.roll() - .5) * jitter * .25;
    this.pieces.push({ stage: this.stage, shape, at, size: s, turn: t, stuff, tint: [tint[0] * k * (1 + w), tint[1] * k, tint[2] * k * (1 - w)], vary: vary === .5 ? this.d.roll() : vary, part, last });
    return this;
  }
}
