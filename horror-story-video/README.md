# Horror story videos with Claude

One free file. You give Claude one line, and it gives you back a finished 2D horror video (MP4) with captions, scary sounds and music. You can add your own voice.

Nothing to install. No image generator. Works with Shorts and Reels (9:16) and with long videos (16:9).

## How to use it

1. Download **horror-story-video.zip**. Don't unzip it.
2. Open Claude (claude.ai or the app) and start a new chat.
3. Press **+**, add the ZIP file, and write one line, for example:
   `Use this file to make a horror video: the last metro at night. Captions in Hinglish.`
4. Wait a few minutes. Claude writes the story, checks its pictures and gives you the MP4.
5. Want changes? Just say so: `make the ghost come closer`, `more fog in scene 3`, `change the ending`.

### Your own voice
Record the lines on your phone, slowly and quietly, and **count to three after every line**. Add the recording to the same chat and write: `Use this voice.`

### Keep it in Claude for good
On the web open **claude.ai/plugins**, press **Add**, choose **Upload plugin** and pick the ZIP. After that you don't need to add the file again: just ask for a horror video.

## Good to know
- Claude must be allowed to make files. If it says it can't, open **Settings > Capabilities** and turn on **Code execution and file creation** (some accounts call it *Create and edit files*).
- Making a video uses your plan's limit. If Claude says the limit is reached, continue later in the same chat.
- Make up your own ghosts and stories. Don't copy a famous video, and don't use real people or real crimes.
- Horror is not for small children. When you upload, say that the video is not made for kids.

## What is inside
A small animation engine in Python: people, four kinds of ghosts, animals, more than 30 places (an old mansion, the last metro, a lift, a hospital, a highway, a bathroom mirror, a terrace and more), lamps, fog, glowing eyes, lightning, captions, music and sounds. Everything is drawn and played by code on Claude's side; it goes to no website and needs no key. The example story is in `examples/`.

Free to use, also for videos that earn money (MIT licence). The three fonts are under the SIL Open Font License.
