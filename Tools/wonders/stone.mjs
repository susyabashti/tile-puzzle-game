// How a kind of stone is cut and worn: see StoneMaterial in the game. `raw` is its colour before the wonder is finished.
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
