# Fonts

Two variable fonts, drawn in Python. Try them at [kealjones.com/fonts](https://kealjones.com/fonts/).

## [Skate](skate/)

![SKATE and its alphabet twice: curved on blue, straight cuts in yellow on black](skate/preview.png)

All caps, built like a skate park: a slab on top of every stem, a ramp at its foot, and a flat top wherever a half pipe ends. It started as a design school project. Lowercase keys type the same capitals. Letters only so far, no numbers or punctuation.

| Slider | Tag | From | To |
| --- | --- | --- | --- |
| Edge | `EDGE` | 0, quarter pipes | 100, launch ramps |

`ss01` swaps in a T with longer arms, which is easier to read at small sizes.

## [Spiffy](spiffy/)

![SPIFFY with its winking face, a few weights and widths, every letter, and three posters set in it](spiffy/preview.png)

1920s-ish, based on the lettering of the Kealin.it logo: corners that stick out are soft, corners that cut in are sharp, and waists are low. Capitals, lowercase, numbers and punctuation. No accents yet.

| Slider | Tag | From | To |
| --- | --- | --- | --- |
| Weight | `wght` | 1 | 1000 |
| Width | `wdth` | 50 | 150 |
| Wonk | `WONK` | 0, level (the default) | 1, nothing is quite level |
| Flare | `FLAR` | -100, wide at the bottom | 100, wide at the top |

Extras:

- `!D` types the winking face from the logo
- 3 to 14 underscores after a word draw a stroke back under it
- `ss01` pointy A, `ss02` narrow O C G Q S @ (they are perfect circles otherwise), `salt` both

## On a web page

```css
@font-face { font-family: Skate; src: url(Skate.ttf); }
@font-face { font-family: Spiffy; src: url(Spiffy.ttf); font-weight: 1 1000; font-stretch: 50% 150%; }

h1 { font-family: Skate; font-variation-settings: 'EDGE' 100; }
h2 { font-family: Spiffy; font-weight: 800; font-stretch: 75%; font-variation-settings: 'FLAR' 60; }
```

## Changing them

```sh
pip install -r requirements.txt

cd skate
python3 build.py                          # Skate.ttf

cd ../spiffy
python3 build.py .                        # Spiffy.ttf, about 20 seconds
python3 check.py Spiffy.ttf               # stray holes, touching letters and kinks, about a minute and a half
python3 parts.py .                        # Letter-parts.html, what the parts of letters are called
python3 trolley.py                        # trolley.webp, the painted background of film.svg (needs numpy and opencv-python)
python3 poster.py                         # poster.svg, soda.svg, mother.svg and film.svg, the posters on the specimen page

cd ..
python3 icons.py                          # the favicons
npm i playwright && node preview.cjs      # the pictures in this README, and the phone icons
```

Skate's letters are in `G` in `skate/build.py`, with the rules they follow at the top of the file. Spiffy's are functions in `spiffy/shapes.py`, one per letter. The specimen pages are plain HTML that load the font, with what they share in `specimen.css` and `specimen.js`.

## License

[SIL Open Font License 1.1](LICENSE), for the fonts and the code that builds them. Use them for anything, change them, and keep the copyright notice with them. The one thing nobody can do is sell the fonts by themselves.

Mackie, the little computer in `spiffy/mackie.svg` and on the poster, is not part of that. He is © Keal Jones, all rights reserved.

Neither is the drawing of Oswald the Lucky Rabbit in `spiffy/oswald.svg` and on the film card, which is © Keal Jones too. Oswald himself first appeared in 1927, in a cartoon called *Trolley Troubles* that is now in the public domain in the US. This is a fan's drawing and has nothing to do with Disney.
