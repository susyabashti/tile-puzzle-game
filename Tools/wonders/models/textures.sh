# Skies and surfaces from Poly Haven (CC0), into tex/
cd "$(dirname "$0")" && mkdir -p tex && cd tex
f(){ [ -s $2 ] || curl -sfL --retry 3 -o $2 $1 || echo miss $2; }
H=https://dl.polyhaven.org/file/ph-assets
for h in qwantani_sunset_puresky kloofendal_48d_partly_cloudy_puresky belfast_sunset_puresky qwantani_dusk_2_puresky qwantani_moon_noon_puresky industrial_sunset_puresky; do f $H/HDRIs/hdr/2k/${h}_2k.hdr $h.hdr & done
for t in marble_01 sandstone_blocks_08 red_sandstone_wall clay_roof_tiles_02 black_walnut_veneer_01 rough_linen white_sandstone_blocks_02 marble_cliff_01 coast_sand_01 aerial_rocks_02 brick_wall_006 coast_sand_rocks_02; do for m in diff nor_gl rough; do f $H/Textures/jpg/2k/$t/${t}_${m}_2k.jpg ${t}_$m.jpg & done; wait; done; wait
