---
name: horror-story-video
description: Makes a finished 2D horror story video, an MP4 with captions, scary sounds and music, from a topic, a story, a script or a voice recording. Use it whenever someone asks for a horror video, a ghost story, a bhoot ki kahani, a scary animated Short, Reel or YouTube video. It draws everything itself, so it needs no image generator, no internet and nothing to install.
---

# Horror story video

You write a short story file in Python. The ready-made engine in `scripts/` draws the people and places, turns the light off, puts lamps, fog and glowing eyes in, adds captions and sound, and saves an MP4. Don't write your own drawing or animation code: everything you need is here.

`SKILL` below means the folder this file is in. Work in your own folder and leave `SKILL` as it is. The engine uses only numpy, scipy, Pillow, OpenCV and ffmpeg, which are already here, and it never goes online.

## Steps

1. **Story.** If you only got a topic, write the story yourself, don't ask. 9 to 12 scenes, 30 to 50 seconds, one spoken line of 3 to 10 words per scene. See "A story that scares" below. Write in the language the person used; Hinglish in Latin letters works best for captions, Hindi in Devanagari works too.
2. **Write `story.py`** with the building blocks below, 3 to 8 lines per scene. Read `SKILL/examples/raat_3_baje_ka_order.py` once first: it shows the light, the pace and the jump. There is no need to read the engine's code.
3. **Look before you film:** `python3 SKILL/scripts/make.py story.py stills stills.png`, then open `stills.png` and look at it. It shows three moments of every scene. Fix what is wrong (list below) and look again. Two rounds are normal.
4. **Film it:** `python3 SKILL/scripts/make.py story.py video NAME.mp4`. A 40-second film takes about 2 minutes. Give the person the MP4.
5. **Offer a voice** in one sentence: they record the lines on their phone, slowly and quietly, count to three after every line, and send the recording. Then list the lines, numbered, one per scene.

### What to look for in the stills
- You can still see what matters. If a face is lost in the dark, put a lamp near it or raise `s.dark(...)`.
- Nobody's face is under the caption, the title, a bubble or another character.
- Things stand on the ground or hang on something. A fire, a basket or a sign must not float by mistake (leave `y` out and it stands on the ground).
- Neighbouring scenes don't look alike: change the place, the light, the distance.
- The same character wears the same clothes in every scene.

### Adding a voice
The recording needs one line per scene, in order, with about three seconds of silence after each: ghost stories are read with pauses inside the lines too, so the gap between two lines has to be clearly longer. Then:
`python3 SKILL/scripts/make.py story.py video NAME.mp4 --voice recording.m4a`
Every scene is stretched or shortened to fit its line, and mouths move with the voice. Check that the printed scene lengths look right. If a line was cut in the wrong place, put `film.line_times = [(start, end), ...]` in the story file (seconds in the recording, one pair for every spoken scene) and make it again. If the caption is in another language than the voice, give the spoken words as `voice="..."` in that scene. `s.wait = .9` and `s.pause = 1` add seconds of quiet before and after the line of a scene: with a jump, let the picture come first and the line after it.

## A story that scares
- **Scene 1 is already wrong.** A strange order at 3 in the night, a rule nobody explains ("never open the last door"), a call from someone who is dead. Never "once upon a time".
- **Everyday things.** A phone, a lift, a hostel room, the last metro, a tiffin, a WhatsApp group. The closer to the viewer's own night, the better.
- **Small steps.** Each scene is a little more wrong than the one before. Show less than you know: an open door, a shadow, two eyes.
- **One jump,** at about two thirds, right after a quiet scene. More than one and nobody jumps.
- **The last line turns it round** or says it isn't over.
- **Make up your own story, ghost and names.** Don't retell a famous video, film or series.

## The story file

It starts straight away, with no imports:

```python
film = Film(title="The last lift", kicker="Based on nobody's story", music="dread")

s = film.scene("corridor", say="The lift stopped at *floor 13.*")
s.dark(.22, fog=.4).lamp(.5, .2, r=.5, flicker=.5)
man = s.add("man", x=.35, size=.34, mood="tired").do("phone")
s.sfx("bell", at="@floor")

s = film.scene("corridor", say="Our building has *twelve.*")
s.dark(.16).lamp(.5, .2, r=.4, flicker=.8)
who = s.add("ghost", x=.5, y=.455, size=.17)
s.glow(who, at="@twelve")
s.camera(zoom=1.4, x=.5, y=.4, at=.2, by=2.5)
s.sfx("whisper", at=.4)
```

**Numbers.** `x` and `y` run from 0 to 1 across and down the picture. `y` is where the feet stand; leave it out and they stand on the ground (about .69). Captions sit at about .77, the title in the top quarter. `size` is the height as a share of the picture. Times (`at`, `by`) are seconds from the start of the scene; `at` can also be `"40%"` or `"@word"`, the moment that caption word is spoken.

### Light, the most important part
- `s.dark(k=.30, c=(120, 140, 215), fog=0)`: how much of the room you still see without a lamp. .15 very dark, .30 dark, .50 a moonlit night. `fog` 0 to 1.
- `s.lamp(x, y, r=.35, c=(255, 178, 96), k=1.15, flicker=.10, at=0, until=99)`: a bulb, a candle, a phone, the moon. `r` is how far it reaches. `flicker` .5 and more is a dying bulb. `on=actor, dx=.1, dy=-.15` lets someone carry it. Moon: `c=(150, 180, 255), r=.7, k=.8, flicker=0`. Red: `c=(255, 70, 50)`.
- `s.eyes(x, y, size=.012, gap=.10, at=0)`: two eyes in the dark, in a window, a doorway, between trees.
- `s.glow(actor, at=0)`: an actor's own eyes light up.
- `actor.shade(.04)`: only a black shape is left of somebody.
- `s.bolt(at=1)`: lightning with thunder.

### Film and scenes
- `Film(title, kicker, size="9:16", music="dread", title_scenes=1)`. size: 9:16, 16:9, 1:1, 4:5. music: dread, tense, sad, none. `film.music_volume = .5` makes the music quieter, 1.5 louder.
- `film.scene(place, time="day", say="caption with *red words*", seconds=None, enter=None, voice=None)`. `enter="cut"` cuts hard; otherwise the light goes out and comes back.
- **Places made for the night:** haveli (an old mansion; `door=1` opens it, `lit=0` to 5 lights one window), corridor, metro (inside the coach; `door=1`, `board="LAST METRO"`), platform (`board=`), lift (`door=1`, `board="13"` is the floor on the display), highway (`board="DEHRADUN 13"` on the milestone), hospital (`door=1`, `board="WARD 13"`), bathroom (`mirror=1` puts a ghost into the mirror: show it without first), terrace (the roof with the water tank; `door=1`).
- **Other places:** bedroom, room, kitchen, village, forest, street (`signs=("CHAI", "KIRANA")`), city, classroom (`board="TEXT"`), office, shop, market, farm, river, mountains, snow, palace, stage, plain (`color="ink"`). Use `time="night"` wherever there is a window or a sky.

### Actors: `a = s.add(name, x=.5, y=None, size=None, mood="neutral", flip=False, ...)`
- **People:** man, woman, boy, girl, mother, father, grandfather, grandmother, student, schoolgirl, teacher, boss, office_worker, doctor, police, farmer, shopkeeper, chaiwala, delivery. Change anyone with `wear=` (shirt, tshirt, kurta, suit, saree, dress, uniform, hoodie, robe, vest, coat), `top= bottom= hair= hair_color= skin= beard=True moustache=True glasses=True kid=True old=True`.
- **Ghosts:** `ghost` (long wet hair over the face, an old white gown), `churail` (the same hair, a red saree), `dulhan` (a bride under her red veil), `dadi` (an old woman with the saree over her head). Or give anyone `hair="ghost"` or `hair="ghoonghat"`, `skin="ash"`, `wear="gown", top="#DAD6CE"`.
- **Their faces:** `mood="grin"` (a smile with far too many teeth), `"hollow"` (black holes for eyes, the mouth wide open), `"stare"` (tiny pupils, no feeling). A normal person who suddenly has one of these is scarier than any ghost.
- **For the jump, fill the picture:** `s.add("dadi", x=.5, y=1.16, size=1.1, mood="grin")`. Choose a ghost and a face that fit the story, not always the same one.
- **Animals:** dog, cat, cow, wolf, owl, crow, snake, mouse and more.
- **Things:** `python3 SKILL/scripts/make.py lists` prints all of them with their options, for example `phone(text="3:00")`, `door`, `clock(h=3, m=0)`, `lamp_post(on=True)`, `key`, `well`, `bed`, `chair`, `scooter(box_c="tomato", text="FOOD")`, `tree(kind="bare")`, `plate`.

### Directing (all can be chained)
- Come and go: `enter("left")`, `exit("right")`, `hide(at)`, `show(at)` (someone is suddenly there, or gone), `pop()`
- Move: `walk(x)`, `run(x)`, `move(x, y, at=, by=)`, `grow(size)` (comes closer), `turn("left")`, `shake()`, `float()`
- Act: `feel(mood, at=1)` (a face that changes while nobody moves), `do(action)`, `look("left" or another actor)`, `says("text", by=2)`, `thinks("text")`
- Hold: `person.hold(thing, at=.5, until=2.0)`
- **Moods:** neutral, scared, shocked, crying, sad, tired, sleeping, thinking, sly, angry, happy, laughing, and for ghosts grin, hollow, stare.
- **Actions:** point, phone, call, open, give, stop, eat, cry, sit, sit_floor, stand, kneel, hold, run, think, hug, wave. `sit` is for a chair, a bench or a bed: add the thing first, then the person at the same `x` and on the ground (`s.add("chair", x=.5, size=.24)`, `s.add("man", x=.52, size=.38).do("sit")`); the seats in the metro are already there. Somebody who sits stays seated while the arms do something else (`.do("phone", at=1)`) and gets up with `stand` or `walk`. `sit_floor` is cross-legged.

### Extras for a scene
- `s.camera(zoom=1.4, x=.4, y=.5, at=1, by=2.5)`: go closer, slowly. `s.shake(at=1, by=.7, k=2.2, sound=None)` for the jump.
- `s.chat([("me", "Who is this?"), ("ai", "Turn around.")], name="Unknown")`: a phone with a chat. `s.card("TITLE", ["line", "*red line*"], "BUTTON")`: an app screen, a note, a missing poster.
- `s.words("3:33", y=.3, size=.12, at=.5)`: big letters. `s.weather("rain")`.
- `s.sfx(name, at=1)`: heartbeat, knock, creak, wind, whisper, riser, sting, howl, bell, slam, drip, thunder, tick, step, ding. **The jump** is `riser` in the quiet second before and `sting` exactly when it appears. Leave other scenes with one sound or none: quiet is scary too.

### A place that isn't in the lists
Draw it once and use it like the others. Layers from far to near; `b.w` is the width, `b.g` where feet stand (1330 of 1920), `b.m` a margin outside the picture:

```python
from papercut.places import place

@place
def tunnel(b):
    a = b.sheet(.5, 0, 0)          # how much it moves with the camera, 0 far to 1 near
    a.paper(rect(-b.m, -b.m, b.w + 2 * b.m, 1920 + 2 * b.m), "#5C6268", cut=0)
    a.paper(rect(330, 420, 420, b.g - 420), "#8A9198", lift=.4).text("NO EXIT", 540, 330, 70, "#FF8A3D")
    f = b.sheet(1.0, .1, .6)
    f.paper(rect(-b.m, b.g - 40, b.w + 2 * b.m, 2000), "#2E3136")
```

### Drawing something that isn't in the lists
Draw it as a `Cut` around (0, 0), about 300 units tall, later pieces on top, and add it like anything else:

```python
doll = (Cut().paper(ellipse(0, -60, 70, 90), "rose").paper(circle(0, -200, 70), "cream")
             .paper(circle(-24, -206, 12), "ink").paper(circle(24, -206, 12), "ink")
             .ink(curve((-26, -168), (0, -160), (26, -168)), "red", 6))
s.add(doll, x=.7, y=.69, size=.14)
```
Shapes: `blob(points)` (smooth), `P(points)` (corners), `circle(x, y, r)`, `ellipse(x, y, rx, ry)`, `rect(x, y, w, h)`, `rrect(x, y, w, h, r)`, `star(x, y, r)`, `ribbon(curve(points), width)`. Colours are names (red, tomato, orange, marigold, yellow, leaf, green, teal, sky, blue, navy, purple, pink, rose, brown, brick, sand, kraft, cream, white, ash, slate, black, gold, ink) or `#RRGGBB`.

## Please don't
- Keep it spooky, not cruel: no blood, no wounds, no killing on screen, nobody hurting themselves, no harm to children. Fear comes from what isn't shown.
- Don't use real crimes, real victims, real people, or ghosts from someone's film or series. Don't make fun of a religion or a community.
- If the person says it is for small children, offer a gentle, funny ghost instead.
- Don't promise views or money. If asked, say that the video is ready and the rest depends on the story.
