# The seven buildings

Each wonder is a Python file that models it in Blender, with a list at its top of what belongs to which of the seven levels. `export.py` writes it as `out/NAME.glb`: every mesh once, with its colours and the shade in its hollows in its points. `node ../buildings.mjs` then cuts all seven into levels, makes the lighter versions for tablets and phones, and packs them into `App/Resources/Buildings.pack`. That takes about a minute.

## Once

```
pip install bpy numpy scipy scikit-image trimesh embreex numba rtree networkx mapbox_earcut shapely
pip download --no-deps anny==0.6.2    # unzip it and link its folder anny/data as data: the human body of MakeHuman (CC0)
bash textures.sh
python3 borrow.py boulder_01 horse_statue_01 island_tree_02 lion_head namaqualand_boulder_02 rock_07
mkdir -p out
```

The figures are made once and kept in `out`, in this order:

```
python3 robe.py sash && python3 robe.py himation out/himation.npz && python3 head.py                         # Zeus
python3 giza_king.py
python3 ephesus_figures.py all
python3 halicarnassus_figs.py make warrior lady queen elder lion horses frieze king small
python3 rhodes_body.py body.png && python3 rhodes_cloth.py kilt && python3 rhodes_cloth.py cloak && python3 rhodes_hair.py
python3 alexandria_figures.py
```

## Every time

```
python3 giza.py --view hero --light gold --w 560 --h 700 --s 12    # a picture in out; lights are day, gold, dusk and night
python3 export.py giza                                             # out/giza.glb, one or two minutes
cd .. && npm install && node --stack-size=4000 --max-old-space-size=9000 buildings.mjs
node look.mjs ../../App/Resources/Wonders.pack giza.jpg "region=giza&cam=done&hour=.3"   # what was packed, in the light of the game
```

The names of meshes decide their levels: see the table at the top of `buildings.mjs`. Only things under CC0 go into a model.
