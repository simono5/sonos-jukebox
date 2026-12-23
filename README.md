# 🎵 Sonos Jukebox

**Turn your Sonos speakers into a party jukebox.** Guests scan a QR code, pick songs on their phones, and the music plays. They don't need an app, an account or your phone.

It runs on your own Unraid server, NAS, Raspberry Pi or Windows PC, using Spotify.

![The TV party screen at Christmas, with a guest's comment bouncing around the screen, what's up next and a QR code](docs/tv.jpg)

## Why you'll like it

- **Guests just scan and add.** Songs go straight into the Sonos queue, and 👍 votes move favourites up.
- **It looks great on the TV.** Now playing, what's next, and a QR code for joining in.
- **You stay in charge.** The party lock takes your speakers back if someone hijacks them from Spotify, AirPlay or the Sonos app.
- **It dresses up for the season**, from Christmas to Halloween, all by itself.
- **It's yours.** No subscription, no ads, and it runs at home.

![Three phone screens: what's playing with songs to add, up next with Bump buttons, and the party recap](docs/phone.jpg)

## Features

**For guests**
- Search songs, artists and albums, or tap one that was **loved at your last party** and it's in the queue.
- See what's **playing soon** and **how long until your song comes on**.
- Tap **👍 Bump** to vote a song up the queue. The most votes plays first.
- Send **emoji reactions** that float up the TV, with a live count for the song that's on.
- Leave a **comment** with your song. When it plays, the comment gets its moment on the TV, then bounces around the screen with your name on it, shrinking until it settles in the corner. The host sets how long it bounces. It dresses up for the season (snow and fairy lights at Christmas, slime at Halloween) and takes its colour from the album cover.
- A quick **picture guide** pops up the first time someone opens the jukebox. The **?** button brings it back.
- See the **party recap**: the song of the night and a chart of the crowd's favourites, ranked by emoji and votes, with an **Again** button to ask for them once more.

**For the host**
- Play, pause, skip and volume from the jukebox page. Only you see these.
- **Party lock**, volume cap, starting volume, guest PIN, family-friendly mode and a limit on songs per person.
- Let guests **vote to skip** a song, if you want to. You choose how many it takes.
- **Start a brand new party** wipes the slate clean: loved songs, recaps, votes and comments all go, and the playlist too if you like.
- Songs guests add are saved to a Spotify playlist, and you can save a whole party as its own playlist.
- A clear **log page** for when something isn't right.

**Seasonal looks**

Christmas, New Year, Valentine's Day, Pancake Day, St Patrick's Day, Easter, bank holidays, Halloween, Bonfire Night and birthdays, each with its own characters, colours and decorations. **Automatic** follows the UK calendar, or choose one yourself and add your own greeting. On New Year's Eve the TV gets a digital clock, counts down from ten, and at midnight the clock blows up into a minute of fireworks. **Rehearse midnight** on the admin page shows you what happens.

![Six of the seasonal looks on the TV screen](docs/looks.jpg)

**Song ideas from Claude (optional)**

Guests describe what they fancy, such as "80s songs everyone can sing", and [Claude](https://claude.com) suggests songs the jukebox then finds on Spotify. **Auto DJ** can also pick a song to suit your mood whenever the queue is about to run out. [How to turn it on](#turning-on-claude).

## What you need

- **Spotify Premium.** Spotify only lets Premium accounts use personal apps like this.
- **A free Spotify developer app.** The admin page walks you through making one, which takes about 5 minutes.
- **Sonos speakers** on the same network as the jukebox.
- Somewhere to run it: Unraid, anything else with Docker, or a Windows PC.

It's for personal, non-commercial use, in line with Spotify's developer terms.

## Install

### Unraid

1. Open the **Apps** tab and search for **sonos-jukebox**.
2. Click **Install**, then **Apply**.
3. On the Docker tab, click the jukebox icon, choose **WebUI**, and follow the [first-time setup](#first-time-setup).

### Docker

```
docker run -d --name sonos-jukebox --restart unless-stopped --network host \
  -e PORT=8185 -e TZ=Europe/London -v /path/to/jukebox-data:/data \
  ghcr.io/simono5/sonos-jukebox:latest
```

It must use **host networking**, or it can't find your speakers. Set `TZ` to your own time zone, so times and seasonal looks are right.

### Windows

1. Download **SonosJukebox-Setup.exe** from the [latest release](https://github.com/simono5/sonos-jukebox/releases/latest) and run it. Windows may say "Windows protected your PC" because the installer isn't code-signed: click **More info → Run anyway**.
2. The jukebox puts a record icon in the system tray and opens the admin page. Right-click the icon for the address, the party screen, restart and quit.
3. Keep the PC on and awake during the party.

The installer adds a firewall rule for private networks, so phones can reach the jukebox. If Windows has your network set to "Public", change it to "Private". Settings are kept in `%LOCALAPPDATA%\SonosJukebox`.

## First-time setup

Open `http://YOUR-SERVER-IP:8185/admin`, then:

1. **Choose an admin PIN.**
2. **Create a Spotify app** by following the steps on the page. Use the redirect URI `http://127.0.0.1:8888/callback`, tick **Web API**, and paste in the Client ID and Client secret.
3. **Log in to Spotify.** Afterwards your browser lands on a page that "can't be reached". That's expected: copy that page's address and paste it into the admin page.
4. **Pick a playlist**, or create one. It can be empty.
5. **Find your speakers**, choose the party room and press **🎉 Start from the playlist**. This replaces that room's queue.
6. **Open `/tv`** on a TV or laptop, and let guests scan the QR code.

For several rooms, group them in the Sonos app first, then choose any speaker in the group.

## Good to know

- **The queue and the playlist are different things.** The queue is what plays tonight. The playlist is the saved list in Spotify. Songs guests add go into both.
- **Guest Wi-Fi is the best protection for your speakers.** Put guests on a separate network that can only reach the jukebox's address and port. The party lock covers you if you don't.
- **Want to play something else yourself?** Turn off the party lock, or press **Stop party mode**.
- **Using the room's TV sound?** The party pauses while the TV is on. Press ▶ to bring the music back.

## Turning on Claude

1. Create an API key at [platform.claude.com](https://platform.claude.com) and add a little credit. This is paid for separately from a Claude subscription.
2. Paste the key into the Claude section of the admin page.

Only the words a guest types, or the Auto DJ mood you set, are sent to Claude. Your queue, playlist and anything else from Spotify never are. You can set a daily limit on the admin page, and each phone is limited to 20 questions an hour.

## Updating

Update it like any other container, or run the new Windows installer. Phones, the TV and the admin page refresh themselves within a few seconds.

## Privacy

Your settings, party history and log stay in the jukebox's own data folder. The jukebox talks to Spotify through your own developer app, to your speakers, and to Claude only if you turn it on. There's no tracking.

## If something goes wrong

Open **Log** at the top of the admin page. It shows speaker and Spotify problems, and any errors people saw. The same log is in `/data/logs/jukebox.log`.

Still stuck? [Open an issue](https://github.com/simono5/sonos-jukebox/issues) and include the log lines. PINs, keys and Spotify logins are blanked out, but guests' names and IP addresses aren't, so check it before you post.

## Container settings

| Variable | Default | What it does |
|---|---|---|
| `PORT` | `8185` | Web port |
| `MARKET` | `GB` | Country for Spotify results, such as `US` or `DE` |
| `TZ` | *(UTC)* | Your time zone. Unraid sets this for you |
| `ADMIN_PIN` | *(none)* | Fixes the admin PIN, instead of choosing it on the page |

Everything else is on the admin page.

## For developers

`pip install -r requirements.txt pytest`, then `python -m pytest tests`. The tests use stand-ins for Sonos, Spotify and Claude, so they don't need any accounts or speakers.
