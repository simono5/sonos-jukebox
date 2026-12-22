# 🎵 Sonos Jukebox

A party jukebox for **Sonos** and **Spotify**, self-hosted on your home network.

Guests scan a QR code and add songs from their phone's browser. They don't need an app or a Spotify account. Songs go straight into your Sonos queue, guests vote songs up, and a TV party screen shows what's playing.

## What it does

**For guests**
- Search Spotify by song, artist or album as you type. Artist results show popular songs, albums, compilations and singles you can tap into.
- Tap **Add**. The song goes straight into the Sonos queue.
- **Up next** shows what's coming. Tap 👍 on songs you want, and songs with more votes play sooner.
- Enter your name once, so everyone sees "added by Sarah". Remove your own songs if you change your mind.
- Add it to your phone's home screen like an app.

**For the host (admin)**
- Play, pause, skip, ±15 seconds and volume from the jukebox page. Only the admin sees these.
- **TV party screen** (`/tv`): now playing, up next and a QR code for guests to join. It pops up a message whenever someone adds a song.
- **Party lock**: if a guest plays something else on the party speakers with Spotify, AirPlay or the Sonos app, the jukebox takes them back within seconds. It also keeps grouped speakers together.
- Volume cap, family-friendly mode (blocks explicit songs), a per-person hourly limit, duplicate blocking and an optional guest PIN.
- Every song added is also saved to a Spotify playlist, as a record of the night.

## What you need

- **Spotify Premium.** Spotify only lets Premium accounts use personal apps like this.
- **A free Spotify developer app.** The admin page walks you through making one in about 5 minutes.
- **Sonos speakers** on the same network as the server. Without Sonos it still works as a shared Spotify playlist.
- A server that runs Docker, such as Unraid, a NAS or a Raspberry Pi. It must use **host networking** so it can find the Sonos speakers.

This is for personal, non-commercial use, in line with Spotify's developer terms.

## Install on Unraid

1. Open the Unraid terminal and run this once to download the template:
   ```
   wget -O /boot/config/plugins/dockerMan/templates-user/my-sonos-jukebox.xml \
     https://raw.githubusercontent.com/simono5/sonos-jukebox/main/unraid/sonos-jukebox.xml
   ```
2. Go to **Docker** → **Add Container**, choose **sonos-jukebox** from the template list, then press **Apply**.
3. Click the jukebox icon in the Docker tab, then **WebUI**, and follow the setup below.

## Install with Docker (anything else)

```
docker run -d --name sonos-jukebox --restart unless-stopped --network host \
  -e PORT=8185 -v /path/to/jukebox-data:/data \
  ghcr.io/simono5/sonos-jukebox:latest
```

## Install on Windows

1. Download **SonosJukebox-Setup.exe** from the [latest release](https://github.com/simono5/sonos-jukebox/releases/latest) and run it.
   Windows may say "Windows protected your PC" because the installer isn't code-signed: click **More info → Run anyway**.
2. The jukebox starts with a record icon in the system tray (bottom right) and opens the admin page. Right-click the icon for the jukebox address, the party screen, restart and quit.
3. Keep the PC switched on and awake during the party. Settings are kept in `%LOCALAPPDATA%\SonosJukebox`.

The installer adds a Windows Firewall rule (private networks only) so phones can reach the jukebox and it can find your speakers. If your network is set to "Public" in Windows, change it to "Private".

## First-time setup

Open `http://YOUR-SERVER-IP:8185/admin`.

1. **Choose an admin PIN.**
2. **Spotify:** follow the steps on the page to create a Spotify app at developer.spotify.com/dashboard. Use the redirect URI `http://127.0.0.1:8888/callback` and tick **Web API**. Paste in the Client ID and Client secret.
3. **Log in to Spotify.** After approving, your browser lands on a page that "can't be reached". That's expected: copy that page's address and paste it back into the admin page.
4. **Pick or create the playlist.**
5. **Find your Sonos speakers**, choose the party room, and press **🎉 Start the party**. This replaces that room's queue with the playlist.
6. Open `/tv` on a TV or laptop, and guests scan the QR code.

To use several speakers, group them in the Sonos app first, then choose any speaker in the group as the party room.

## Tips

- **Guest Wi-Fi is the best protection.** Put guests on a separate guest network that can only reach the jukebox's address and port, so their phones can't see your speakers at all. The party lock covers you if you don't.
- **If you want to play something else yourself,** turn off the party lock in Settings, or press **Stop party mode**.
- **Your data stays at home.** Everything is stored in the `/data` folder on your own server. Nothing is sent anywhere except Spotify, using your own developer app.

## Party extras

- **Reactions:** guests tap an emoji and it floats up the TV screen.
- **Dedications:** add a few words to your own song, and they show on the TV when it plays.
- **Skip votes:** let guests skip a song when enough of them agree. Off until you set how many it takes.
- **Party recap:** what was played, who was DJ of the night and the crowd favourite. The host can save it all as a Spotify playlist.
- **Auto DJ:** with Claude switched on, it adds a song that suits your mood whenever the queue is about to run out.
- **New Year's Eve:** the party screen counts down to midnight, with fireworks. Try it with *Rehearse midnight* on the admin page.

## Seasonal looks

The jukebox and the TV screen can dress up for New Year, Valentine's Day, Pancake Day, St Patrick's Day, Easter, bank holidays, Halloween, Bonfire Night, Christmas and birthdays, with their own colours, characters and decorations. **Automatic** follows the UK calendar, or pick one on the admin page. You can add your own greeting and switch the movement off.

## Claude song ideas (optional)

Guests can describe what they fancy ("80s songs everyone can sing", "that one from the end of Dirty Dancing") and [Claude](https://claude.com) suggests songs, which the jukebox then finds on Spotify. To turn it on, make an API key at [platform.claude.com](https://platform.claude.com), add some credit, and paste the key into the admin page. API use is paid for separately from a Claude subscription. Only the words the guest types are sent to Claude, never your queue, playlist or anything else from Spotify. There's a daily limit on the admin page and a limit of 20 an hour for each phone.

## If something goes wrong

Open **Log** at the top of the admin page. It shows the errors people were shown, speaker and Spotify problems, and errors from guests' browsers. **Everything** adds normal events such as songs added and parties started. The same log is in `/data/logs/jukebox.log` and `docker logs`. It includes guests' names and IP addresses, so check it before you post it anywhere. PINs, keys and Spotify logins are blanked out.

## Settings

| Variable | Default | What it does |
|---|---|---|
| `PORT` | `8185` | Web port (host networking) |
| `MARKET` | `GB` | Country for Spotify search results |
| `ADMIN_PIN` | *(none)* | Optional: fix the admin PIN instead of choosing it on the page |

## For developers

`pip install -r requirements.txt pytest`, then `python -m pytest tests`. The tests use stand-ins for Sonos, Spotify and Claude, so they need no accounts or speakers.
