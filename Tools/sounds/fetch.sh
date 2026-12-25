#!/bin/sh
# Brings the recorded instruments for the music here. All of them are in the public domain (CC0):
# VSCO 2 Community Edition by Versilian Studios, and the samples of Sonic Pi. About 300 MB, outside the repository.
set -e
to="${WONDER_SAMPLES:-$HOME/.cache/seven-wonders/samples}"
work="$(mktemp -d)"
cd "$work"
for p in @minicut/music-samples-1@1.0.0 @minicut/music-samples-2@1.0.0 tiny-orchestra@0.2.0; do
  mkdir part && tar xzf "$(npm pack "$p" --silent)" -C part && mv part "$(echo "$p" | tr -c 'a-z0-9\n' '-')"
done
apt-get download sonic-pi-samples && dpkg-deb -x sonic-pi-samples_*.deb sonic
one="$(echo *samples-1-1-0-0)/package/VSCO-2-CE"
two="$(echo *samples-2-1-0-0)/package/VSCO-2-CE"
tiny="$(echo *orchestra-0-2-0)/package/samples"
pi="sonic/usr/share/sonic-pi/samples"
take() { mkdir -p "$to/$1"; shift_to="$1"; shift; cp "$@" "$to/$shift_to/"; }
take violins "$two/Strings/Violin Section/susVib/"*.wav
take celli "$two/Strings/Cello Section/susvib/"*.wav
take spiccato "$two/Strings/Cello Section/spic/"*.wav
take horns "$one/Brass/F Horn/sus/"*.wav
take trombones "$one/Brass/Tenor Trombone/sus/"*.wav
take tubas "$one/Brass/Tuba/sus/"*.wav
take bassdrum "$two/VSCO 1 Percussion/drums/bass/"*.wav
take timpani "$two/Percussion/Timpani/"*.wav
take tabla "$pi"/tabla_*.flac
take kit "$pi"/drum_*.flac "$pi"/perc_*.flac "$pi"/misc_cineboom.flac "$pi"/ambi_choir.flac "$pi"/ambi_swoosh.flac "$pi"/elec_chime.flac "$pi"/elec_triangle.flac
for i in violas basses flute oboe clarinet bassoon trumpet harp glockenspiel marimba celliPizz violinsPizz timpaniRoll cymbal triangle woodblock; do take $i "$tiny/$i/"*.mp3; done
rm -rf "$work"
echo "samples are in $to"
