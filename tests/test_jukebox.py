import datetime
import re
import time

import party

T = [f"spotify:track:t{i}" for i in range(8)]


def queue(client):
    return client.get("/api/queue").get_json()


# ---------- the party ----------
def test_party_starts_even_from_tv_sound(w):
    w.speaker.source = "x-sonos-htastream:X:spdif"
    r = w.start(T[0], T[1])
    assert "Party+started" in r.location and w.app.CFG["party_on"]
    assert w.speaker.state == "PLAYING" and w.speaker.mode == "REPEAT_ALL" and not w.speaker.tv


def test_party_from_an_empty_playlist_plays_the_first_song_added(w):
    w.speaker.source = "x-sonos-htastream:X:spdif"
    assert "ready" in w.start().location
    assert w.add(w.phone(), T[2]).get_json()["ok"]
    assert w.speaker.state == "PLAYING" and w.titles() == ["Take On Me"]


def test_tv_takes_over_then_play_and_skip_bring_the_party_back(w):
    w.start(T[0], T[1], T[2])
    for action in ("play", "next", "previous"):
        w.speaker.source = "x-sonos-htastream:X"
        w.fresh()
        assert queue(w.phone())["now"]["playing"] is False
        w.fresh()
        assert w.host.post("/admin/api/control", json={"action": action}).status_code == 200
        assert not w.speaker.tv


def test_tv_with_no_party_explains_itself(w):
    w.speaker.source = "x-sonos-htastream:X"
    r = w.host.post("/admin/api/control", json={"action": "pause"})
    assert r.status_code == 409 and "playing the TV" in r.get_json()["error"]


def test_sleeping_speaker_is_reported_and_costs_spotify_nothing(w):
    w.start(T[0])
    w.speaker.dead = True
    w.fresh()
    w.spotify.calls.clear()
    r = w.phone().get("/api/queue")
    assert r.status_code == 503 and "Lounge" in r.get_json()["error"] and not w.spotify.calls


def test_volume_cap_is_only_ever_a_cap(w):
    w.app.sonos.cap_volume("x", 25)
    assert w.speaker.volume == 25
    w.speaker.volume = 10
    w.app.sonos.cap_volume("x", 25)
    assert w.speaker.volume == 10


# ---------- adding and removing ----------
def test_add_goes_to_queue_and_playlist(w):
    w.start(T[0])
    assert w.add(w.phone(), T[1]).get_json() == {"ok": True, "warning": None}
    assert w.titles()[-1] == "Africa" and T[1] in w.spotify.playlist


def test_duplicates_are_spotted_even_as_another_version(w):
    w.start(T[0], T[7])
    p = w.phone()
    r = p.post("/api/add", json={"uri": "spotify:track:zz", "name": "Wonderwall", "artists": "Oasis"})
    assert r.status_code == 409
    assert p.post("/api/add", json={"uri": "spotify:track:zy", "name": "Wonderwall (Live)", "artists": "Oasis"}).status_code == 200


def test_hourly_limit_is_for_guests_not_the_host(w):
    w.app.CFG["max_per_hour"] = 1
    w.start(T[0])
    p = w.phone()
    assert w.add(p, T[1]).status_code == 200 and w.add(p, T[2]).status_code == 429
    w.app.recent_adds["127.0.0.1"] = [time.time()] * 50
    assert w.add(w.host, T[3]).status_code == 200


def test_only_your_own_songs_can_be_removed(w):
    w.start(T[0])
    mine, other = w.phone(), w.phone()
    w.add(mine, T[1])
    assert other.post("/api/remove", json={"uri": T[1]}).status_code == 403
    w.fresh()
    assert mine.post("/api/remove", json={"uri": T[1]}).get_json()["ok"]
    assert "Africa" not in w.titles() and T[1] not in w.spotify.playlist


def test_rubbish_input_never_crashes_the_app(w):
    w.start(T[0])
    p = w.phone()
    for url in ("add", "remove", "vote", "react", "skip", "dedicate", "ask", "name", "client-log"):
        for kw in ({"json": [1]}, {"json": None}, {"data": "x"}, {"json": {"uri": 5, "name": 7, "e": [], "msg": {}, "q": 3}}):
            assert p.post(f"/api/{url}", **kw).status_code < 500, (url, kw)
    assert w.host.post("/admin/remove").status_code == 302


# ---------- Spotify having a bad day ----------
def test_songs_added_while_blocked_play_now_and_save_later(w):
    w.start(T[0])
    w.spotify.blocked.add("playlist")
    r = w.add(w.phone(), T[1]).get_json()
    assert r["ok"] and "later" in r["warning"] and w.titles()[-1] == "Africa"
    assert b"Waiting to be saved (1)" in w.host.get("/admin").data
    w.app.save_pending()
    assert T[1] not in w.spotify.playlist
    w.spotify.blocked.clear()
    w.app.BUSY["playlist"] = 0
    w.app.save_pending()
    assert w.spotify.playlist.count(T[1]) == 1 and not w.app.PENDING


def test_spotify_unreachable_mid_party_still_plays(w):
    w.start(T[0])
    w.spotify.fail = True
    assert w.add(w.phone(), T[1]).get_json()["ok"] and w.titles()[-1] == "Africa"


def test_unsaved_songs_are_included_when_the_party_restarts(w):
    w.start(T[0])
    w.spotify.blocked.add("playlist")
    w.add(w.phone(), T[1])
    w.start()
    assert w.titles() == ["Dancing Queen", "Africa"]


def test_playlist_block_leaves_search_alone_and_stops_asking(w):
    w.spotify.blocked.add("playlist")
    p = w.phone()
    for _ in range(10):
        assert p.get("/api/queue").status_code == 503
    assert len(w.spotify.calls) == 1
    assert p.get("/api/search?q=africa").get_json()["songs"]
    page = w.host.get("/admin").data.decode()
    assert "Nothing has been lost" in page and ">Empty.<" not in page


def test_open_pages_share_one_copy_of_the_playlist(w):
    for _ in range(50):
        w.phone().get("/api/queue")
    assert len(w.spotify.calls) == 1


def test_a_spotify_outage_doesnt_throw_the_login_away(w, monkeypatch):
    from conftest import Reply
    answer = {"r": Reply(503, {"error": "server_error"})}
    monkeypatch.setattr(w.app.requests, "post", lambda *a, **k: answer["r"])
    w.app.CFG.update(expires_at=0, playlist_id="p1")
    assert w.phone().get("/api/queue").status_code == 503 and w.app.CFG["refresh_token"] == "r"
    answer["r"] = Reply(400, {"error": "invalid_grant"})
    assert w.phone().get("/api/queue").status_code == 503 and w.app.CFG["refresh_token"] is None


def test_opening_an_album_twice_doesnt_double_it(w):
    p = w.phone()
    counts = [len(p.get("/api/album/abcdefghijkl").get_json()["tracks"]) for _ in range(3)]
    assert counts == [2, 2, 2]


# ---------- votes, skipping, reactions, dedications ----------
def test_votes_move_songs_up_and_are_used_up_when_played(w):
    w.start(T[0], T[1], T[2], T[6])
    a, b = w.phone(), w.phone()
    assert a.post("/api/vote", json={"uri": T[6]}).get_json()["voted"]
    assert w.titles()[1] == "Livin' On A Prayer"
    w.fresh()
    a.post("/api/vote", json={"uri": T[2]})
    b.post("/api/vote", json={"uri": T[2]})
    assert w.titles()[1:3] == ["Take On Me", "Livin' On A Prayer"]
    w.speaker.pos = 1
    w.fresh()
    w.app.track_song(w.app.sonos.now_playing("x"))
    assert w.app.META[T[2]]["votes"] == []
    assert a.post("/api/vote", json={"uri": T[0]}).status_code == 409  # already played


def test_skip_needs_enough_different_people(w):
    w.start(T[0], T[1])
    a, b = w.phone(), w.phone()
    assert a.post("/api/skip", json={"uri": T[0]}).status_code == 409  # off by default
    w.app.CFG["skip_votes"] = 2
    assert a.post("/api/skip", json={"uri": T[0]}).get_json()["skip"]["have"] == 1
    assert a.post("/api/skip", json={"uri": T[0]}).get_json()["skip"]["have"] == 0  # changed their mind
    a.post("/api/skip", json={"uri": T[0]})
    assert b.post("/api/skip", json={"uri": T[0]}).get_json()["skipped"] and w.speaker.pos == 1
    w.fresh()
    assert a.post("/api/skip", json={"uri": T[0]}).status_code == 409  # that one's over


def test_reactions_reach_the_tv_once_and_are_limited(w):
    w.start(T[0])
    tv, p = w.phone(), w.phone()
    last = tv.get("/api/pulse").get_json()["id"]
    assert p.post("/api/react", json={"e": "🔥"}).status_code == 200
    assert p.post("/api/react", json={"e": "<b>"}).status_code == 409
    d = tv.get(f"/api/pulse?after={last}").get_json()
    assert d["items"] == ["🔥"] and tv.get(f"/api/pulse?after={d['id']}").get_json()["items"] == []
    assert 429 in [p.post("/api/react", json={"e": "🔥"}).status_code for _ in range(15)]


def test_dedications(w):
    w.start(T[0])
    mine, other = w.phone(), w.phone()
    w.add(mine, T[1])
    assert other.post("/api/dedicate", json={"uri": T[1], "msg": "x"}).status_code == 403
    assert mine.post("/api/dedicate", json={"uri": T[1], "msg": "For <b>Mum</b>\n" + "x" * 200}).status_code == 200
    w.fresh()
    msg = queue(other)["upcoming"][0]["msg"]
    assert msg.startswith("For <b>Mum</b> x") and len(msg) == 80
    w.app.CFG["dedications"] = False
    w.fresh()
    assert queue(other)["upcoming"][0]["msg"] == ""


def test_messages_carry_the_senders_name_and_the_host_can_change_any(w):
    w.start(T[0], T[2])
    p = w.phone()
    w.add(p, T[1])
    r = p.post("/api/dedicate", json={"uri": T[1], "msg": "Hello", "from": "Sarah"}).get_json()
    assert r["name"] == "Sarah" and r["playing"] is False
    w.fresh()
    song = queue(p)["upcoming"][1]
    assert (song["msg"], song["msg_by"], song["by"]) == ("Hello", "Sarah", "Sarah")
    p.post("/api/name", json={"name": "Sal"})
    w.fresh()
    assert queue(p)["upcoming"][1]["msg_by"] == "Sal"
    assert p.post("/api/dedicate", json={"uri": T[2], "msg": "x"}).status_code == 403  # came from the playlist
    assert w.host.post("/api/dedicate", json={"uri": T[2], "msg": "Welcome!", "name": "Take On Me"}).status_code == 200
    w.host.post("/api/dedicate", json={"uri": T[1], "msg": ""})
    w.fresh()
    assert [s["msg"] for s in queue(p)["upcoming"]] == ["Welcome!", ""]


def test_a_message_is_shown_once_and_kept_in_the_recap(w):
    w.start(T[0], T[1])
    w.host.post("/api/dedicate", json={"uri": T[0], "msg": "For Mum", "from": "James"})
    now, first = time.time(), w.app.sonos.now_playing("x")
    w.app.track_song(first, now)
    w.app.track_song(first, now + 21)
    assert w.host.post("/api/dedicate", json={"uri": T[0], "msg": "For Mum & Dad"}).get_json()["playing"]
    w.speaker.pos = 1
    w.fresh()
    w.app.track_song(w.app.sonos.now_playing("x"), now + 60)
    assert w.app.META[T[0]]["msg"] == ""
    assert w.phone().get("/api/recap").get_json()["songs"][0]["msg"] == "For Mum & Dad"


def test_host_can_try_a_message(w):
    assert w.phone().get("/api/pulse").get_json()["trial"] is None
    w.host.post("/admin/api/try-message")
    assert w.phone().get("/api/pulse").get_json()["trial"]["msg"]


# ---------- recap ----------
def test_recap_counts_only_songs_that_really_played(w):
    w.start(T[0], T[1])
    now = time.time()
    np = w.app.sonos.now_playing("x")
    w.app.track_song(np, now)
    w.app.track_song(np, now + 5)
    assert not w.app.HISTORY.parties
    w.app.track_song(np, now + 21)
    w.app.track_song(np, now + 60)
    assert w.app.HISTORY.recap()["count"] == 1
    d = w.phone().get("/api/recap").get_json()
    assert d["day"] == "Tonight" and d["songs"][0]["name"] == "Dancing Queen" and "gid" not in d["songs"][0]
    assert w.phone().post("/admin/api/recap/save", json={"back": 0}).status_code == 403
    assert w.host.post("/admin/api/recap/save", json={"back": 0}).get_json()["ok"] and w.spotify.made[0][1:] == [T[0]]
    assert w.phone().get("/api/recap?back=9").get_json()["empty"] and w.phone().get("/recap").location.endswith("view=recap")


def test_favourites_are_ranked_by_emoji_and_can_be_asked_for_again(w):
    w.start(T[0], T[1], T[2])
    p, now = w.phone(), time.time()
    for i, taps in enumerate(["🔥", "🔥🔥❤️", ""]):
        w.speaker.pos = i
        w.fresh()
        np = w.app.sonos.now_playing("x")
        w.app.track_song(np, now + i * 100)
        w.app.track_song(np, now + i * 100 + 30)
        for e in taps:
            if e != "\ufe0f":
                assert p.post("/api/react", json={"e": "❤️" if e == "❤" else e}).status_code == 200
    favs = p.get("/api/recap").get_json()["favourites"]
    assert [f["name"] for f in favs] == ["Africa", "Dancing Queen"]
    assert favs[0]["emoji"] == [["🔥", 2], ["❤️", 1]]
    w.fresh()
    assert w.add(p, favs[0]["uri"]).get_json()["ok"] and w.titles()[-1] == "Africa"


def test_history_splits_parties_and_survives_a_restart(tmp_path):
    h = party.History(str(tmp_path / "h.json"))
    h.add({"uri": "a", "title": "A", "artists": "X", "gid": "1", "by": "Jo", "votes": 2}, 1000)
    h.add({"uri": "b", "title": "B", "artists": "X", "gid": "1", "by": "Jo"}, 1200)
    h.add({"uri": "c", "title": "C", "artists": "Y"}, 1200 + 5 * 3600)
    h = party.History(str(tmp_path / "h.json"))
    assert len(h.parties) == 2
    r = h.recap(1)
    assert r["dj"] == ("Jo", 2) and r["favourites"][0]["title"] == "A" and r["artist"] == ("X", 2)


# ---------- Claude ----------
def test_claude_gets_only_the_words_and_picks_originals(w):
    p = w.phone()
    assert p.post("/api/ask", json={"q": "happy songs"}).status_code == 404
    w.app.CFG["claude_key"] = "sk-ant-secret"
    songs = p.post("/api/ask", json={"q": "happy songs"}).get_json()["songs"]
    assert [s["uri"] for s in songs] == [T[0], T[4]]  # Pharrell's own, not the wind band; the made-up one is dropped
    assert w.claude.asked == ["happy songs"]
    p.post("/api/ask", json={"q": "Happy songs"})
    assert len(w.claude.asked) == 1  # remembered


def test_auto_dj_adds_one_new_song_only_when_the_last_is_on(w):
    w.app.CFG.update(claude_key="k", autodj=True, autodj_mood="happy party")
    w.start(T[0], T[1])
    w.app.autodj()
    assert not w.claude.asked
    w.speaker.pos = 1
    w.fresh()
    w.app.autodj()
    assert w.claude.asked == ["happy party"]
    assert w.titles() == ["Dancing Queen", "Africa", 'Happy - From "Despicable Me 2"']  # Dancing Queen isn't repeated
    w.fresh()
    w.app.autodj()
    assert len(w.titles()) == 3 and T[4] not in w.spotify.playlist


def test_auto_dj_backs_off_when_claude_is_down(w):
    w.app.CFG.update(claude_key="k", autodj=True)
    w.start(T[0])
    w.claude.status = 500
    for _ in range(3):
        w.fresh()
        w.app.autodj()
    assert len(w.claude.asked) == 1


# ---------- getting in ----------
def test_pin_guessing_is_stopped_and_changing_it_logs_others_out(w):
    p = w.phone()
    for _ in range(8):
        p.post("/admin/login", data={"pin": "0000"})
    assert b"Too many" in p.post("/admin/login", data={"pin": "4321"}).data
    w.app.admin_tries.fails.clear()
    assert p.post("/admin/login", data={"pin": "4321"}).status_code == 302 and p.get("/admin").status_code == 200
    assert "match" in w.host.post("/admin/pin", data={"pin": "9999", "pin2": "9998"}).location
    w.host.post("/admin/pin", data={"pin": "9999", "pin2": "9999"})
    assert w.host.get("/admin").status_code == 200 and p.get("/admin").status_code == 302


def test_guest_pin(w):
    w.app.CFG["guest_pin"] = "12é4"
    p = w.phone()
    assert p.get("/api/search?q=x").status_code == 403 and p.get("/api/recap").status_code == 403
    assert "wrong" in p.post("/guest-pin", data={"pin": "nope"}).location
    p.post("/guest-pin", data={"pin": "12é4"})
    assert p.get("/api/search?q=africa").status_code == 200
    w.app.CFG["guest_pin"] = "new"
    assert p.get("/api/search?q=africa").status_code == 403


def test_admin_pages_need_admin(w):
    p = w.phone()
    for rule in w.app.app.url_map.iter_rules():
        if rule.rule.startswith("/admin") and rule.endpoint not in ("admin_login", "admin_logout"):
            for method in rule.methods & {"GET", "POST"}:
                assert p.open(rule.rule, method=method).status_code in (302, 403), rule.rule


def test_art_only_comes_from_speakers_and_spotify(w):
    ok = w.app._art_allowed
    assert ok("http://10.0.0.5:1400/getaa?s=1&u=x") and ok("https://i.scdn.co/image/abc")
    for bad in ("http://10.0.0.5:1400/reboot", "http://10.0.0.9:1400/getaa", "http://10.0.0.5:99999/getaa", "file:///etc/passwd",
                "https://evil-scdn.co/x", "http://192.168.1.1/"):
        assert not ok(bad), bad


# ---------- the rest ----------
def test_every_page_renders(w):
    w.app.CFG["claude_key"] = "k"
    w.start(T[0], T[1])
    for look in [""] + [t[0] for t in w.app.THEMES]:
        w.host.post("/admin/theme", data={"theme": look, "theme_message": "<script>x</script>"})
        for url in ("/", "/tv", "/admin", "/?view=recap", "/api/recap", "/admin/logs", "/admin/logs?all=1", "/admin/logs/download", "/qr.svg", "/manifest.webmanifest"):
            r = w.host.get(url)
            assert r.status_code == 200, url
            assert b"<script>x</script>" not in r.data


def test_settings_save_and_ignore_nonsense(w):
    w.host.post("/admin/settings", data={"skip_votes": "3", "dedications": "on", "max_volume": "abc", "start_volume": "500"})
    assert w.app.CFG["skip_votes"] == 3 and w.app.CFG["dedications"] and w.app.CFG["start_volume"] == 100 and w.app.CFG["max_volume"] == 0


def test_uk_seasons(w):
    D, s = datetime.date, w.app.season
    assert [str(w.app.easter(y)) for y in (2025, 2026, 2027, 2028)] == ["2025-04-20", "2026-04-05", "2027-03-28", "2028-04-16"]
    for day, look in {D(2026, 12, 25): "christmas", D(2026, 12, 31): "newyear", D(2027, 1, 3): "", D(2027, 2, 9): "pancake",
                      D(2027, 2, 14): "valentines", D(2027, 3, 17): "stpatricks", D(2027, 3, 28): "easter", D(2027, 5, 3): "summer",
                      D(2027, 8, 30): "summer", D(2027, 7, 1): "", D(2027, 10, 31): "halloween", D(2027, 11, 5): "bonfire"}.items():
        assert s(day) == look, day


def test_secrets_never_reach_the_log(w):
    w.app.CFG["claude_key"] = "sk-ant-very-secret"
    w.app.log.error("oops sk-ant-very-secret https://x/?code=abcdef&state=1")
    text = w.app.jukebox_log.full_text()
    assert "very-secret" not in text and "abcdef" not in text and re.search(r"oops \[hidden\]", text)


def test_artist_search_is_cheap_and_never_uses_the_artist_pages(w):
    d = w.phone().get("/api/search?q=abba").get_json()
    assert d["artist"]["name"] == "ABBA" and d["popular"][0]["name"] == "Dancing Queen"
    assert [len(d[k]) for k in ("albums", "singles", "compilations")] == [1, 1, 1]
    assert [p for _, p in w.spotify.calls] == ["/search"] * 3
    w.phone().get("/api/search?q=ABBA")
    assert len(w.spotify.calls) == 3


def test_one_kind_of_block_leaves_the_others_working(w):
    for area in ("artists", "albums", "playlist"):
        w.app.BUSY[area] = time.time() + 40000
    assert w.phone().get("/api/search?q=abba").get_json()["songs"] is not None
    assert "Opening albums" in w.phone().get("/api/album/abcdefghijkl").get_json()["error"]


def test_blocked_search_falls_back_to_songs_we_know(w):
    w.start(T[0])
    w.add(w.phone(), T[1])
    w.spotify.blocked.add("search")
    d = w.phone().get("/api/search?q=africa").get_json()
    assert d["songs"][0]["uri"] == T[1] and "slow down" in d["note"]
    assert w.phone().get("/api/search?q=wonderwall").status_code == 503


def test_voting_says_where_the_song_ended_up(w):
    w.start(T[0], T[1], T[2], T[6])
    r = w.phone().post("/api/vote", json={"uri": T[6]}).get_json()
    assert (r["voted"], r["moved"], r["place"]) == (True, True, 1)
    w.fresh()
    r = w.phone().post("/api/vote", json={"uri": T[2]}).get_json()
    assert (r["moved"], r["place"]) == (True, 2)
    w.fresh()
    r = w.phone().post("/api/vote", json={"uri": T[6]}).get_json()
    assert (r["moved"], r["place"]) == (False, 1)


def test_every_answer_carries_the_version(w):
    """Open pages compare this and reload themselves after an update."""
    for url in ("/", "/api/queue", "/api/pulse"):
        assert w.phone().get(url).headers["X-Jukebox"] == w.app.VERSION


def test_up_next_says_how_long_to_wait(w):
    w.start(T[0], T[1], T[2])
    w.speaker.items[1].resources[0].duration = "0:04:00"
    d = w.phone().get("/api/queue").get_json()
    assert [t["wait"] for t in d["upcoming"]] == [150, 390]  # 30 seconds into a 3 minute song, then a 4 minute one
    w.speaker.state = "PAUSED_PLAYBACK"
    w.fresh()
    assert w.phone().get("/api/queue").get_json()["upcoming"][0]["wait"] is None


def test_the_emoji_count_is_for_the_song_thats_on(w):
    w.start(T[0], T[1])
    w.app.track_song(w.app.sonos.now_playing("10.0.0.5"))
    w.phone().post("/api/react", json={"e": "🔥"})
    assert w.phone().get("/api/queue").get_json()["now"]["emoji"] == {"🔥": 1}
    w.speaker.pos = 1
    w.fresh()
    assert w.phone().get("/api/queue").get_json()["now"]["emoji"] == {}


def test_loved_songs_come_from_every_party(w):
    song = lambda u, at, **k: w.app.HISTORY.add(dict({"uri": u, "title": u, "artists": "x", "image": ""}, **k), at)
    assert w.phone().get("/api/loved").get_json() == {"songs": [], "loved": False}
    song(T[0], 1000, emoji={"🔥": 9}, reactions=9)
    song(T[1], 1000 + 86400)
    song(T[2], 1300 + 86400, votes=1)
    song(T[1], 1600 + 86400)
    d = w.phone().get("/api/loved").get_json()
    assert [s["uri"] for s in d["songs"]] == [T[0], T[2], T[1]] and d["loved"]
    w.app.CFG["guest_pin"] = "99"
    assert w.phone().get("/api/loved").status_code == 403


def test_pages_are_small_and_files_are_kept(w):
    import gzip
    page = w.phone().get("/", headers={"Accept-Encoding": "gzip"})
    html = gzip.decompress(page.data).decode()
    assert page.headers["Content-Encoding"] == "gzip" and "</html>" in html and page.headers["Cache-Control"] == "no-cache"
    link = re.search(r"/static/guest\.js\?v=\w{10}", html)[0]
    for _ in range(2):  # the second one comes from memory
        js = w.phone().get(link, headers={"Accept-Encoding": "gzip"})
        assert "immutable" in js.headers["Cache-Control"] and b"function search" in gzip.decompress(js.data)
    assert b"function search" in w.phone().get(link).data  # and for anything that can't unpack it
    assert "immutable" not in w.phone().get("/static/guest.js").headers.get("Cache-Control", "")


def test_admin_page_copes_with_awkward_names(w):
    w.app.CFG.update(room_name="Dad's \"den\"", playlist_name="Rock 'n' Roll </script>")
    w.spotify.playlist = [T[0]]
    for on in (False, True):
        w.app.CFG["party_on"] = on
        page = w.host.get("/admin").get_data(as_text=True)
        assert "Dad\\u0027s" in page and "Roll </script>" not in page


def test_clear_all_songs_empties_the_queue_and_the_playlist(w):
    w.start(T[0], T[1])
    assert "cleared" in w.host.post("/admin/clear").location
    assert w.titles() == [] and w.phone().get("/api/queue").get_json()["upcoming"] == []
    assert w.add(w.phone(), T[2]).get_json()["ok"]  # and the next song starts the music
    assert w.titles() == ["Take On Me"] and w.speaker.state == "PLAYING"


def test_clear_leaves_the_speaker_alone_when_no_party_is_on(w):
    w.start(T[0], T[1])
    w.host.post("/admin/party/stop")
    w.host.post("/admin/clear")
    assert len(w.titles()) == 2


def test_clear_does_not_touch_the_tv(w):
    w.start(T[0])
    w.speaker.source = "x-sonos-htastream:X:spdif"
    w.host.post("/admin/clear")
    assert w.titles() == [] and w.speaker.tv


def test_clear_says_so_when_spotify_wont(w):
    w.start(T[0])
    w.spotify.blocked.add("playlist")
    assert "wouldn" in w.host.post("/admin/clear").location and w.titles() == []


def test_comment_time_is_set_by_the_host(w):
    for sent, kept in (("45", 45), ("0", 0), ("9999", 300), ("abc", 300)):
        w.host.post("/admin/settings", data={"comment_secs": sent})
        assert w.app.CFG["comment_secs"] == kept
    w.host.post("/admin/settings", data={"skip_votes": "1"})
    assert w.app.CFG["comment_secs"] == 300
    w.start(T[0])
    assert w.phone().get("/api/queue").get_json()["comment_secs"] == 300


def _last_party(w):
    w.start(T[0])
    w.add(w.phone(), T[1])
    w.phone().post("/api/vote", json={"uri": T[1]})
    w.app.HISTORY.add({"uri": T[0], "title": "x", "artists": "y", "image": "", "reactions": 3})
    assert w.phone().get("/api/loved").get_json()["songs"]


def test_a_brand_new_party_forgets_the_last_one(w):
    _last_party(w)
    before = w.phone().get("/api/queue").get_json()["party_id"]
    assert "Brand" in w.host.post("/admin/party/new", data={"empty_playlist": "on"}).location
    assert w.titles() == [] and w.spotify.playlist == [] and not w.app.META and w.app.CFG["party_on"]
    assert w.phone().get("/api/loved").get_json()["songs"] == [] and w.phone().get("/api/recap").get_json() == {"empty": True}
    assert w.app.party.History(w.app.HISTORY.path).parties == []  # still gone after a restart
    assert len(w.app.party.History(w.app.HISTORY.path + ".old").parties) == 1  # but there's a spare copy
    assert w.phone().get("/api/queue").get_json()["party_id"] != before
    assert w.add(w.phone(), T[2]).get_json()["ok"] and w.titles() == ["Take On Me"] and w.speaker.state == "PLAYING"


def test_a_brand_new_party_can_keep_the_playlist(w):
    _last_party(w)
    w.host.post("/admin/party/new")
    w.fresh()
    assert w.spotify.playlist == [T[0], T[1]] and len(w.titles()) == 2 and w.speaker.state == "PLAYING"
    assert w.phone().get("/api/loved").get_json()["songs"] == [] and w.phone().get("/api/queue").get_json()["upcoming"][0]["votes"] == 0


def test_a_brand_new_party_changes_nothing_if_spotify_says_no(w):
    _last_party(w)
    w.spotify.blocked.add("playlist")
    assert "nothing" in w.host.post("/admin/party/new", data={"empty_playlist": "on"}).location
    assert len(w.titles()) == 2 and w.phone().get("/api/loved").get_json()["songs"]


def test_only_the_host_can_start_a_brand_new_party(w):
    _last_party(w)
    w.phone().post("/admin/party/new", data={"empty_playlist": "on"})
    assert w.phone().get("/api/loved").get_json()["songs"]


def test_the_guide_has_its_pictures(w):
    page = w.phone().get("/").get_data(as_text=True)
    pics = re.findall(r"/static/guide/\w+\.webp\?v=\w{10}", page)
    assert len(pics) == 5 and all(len(w.phone().get(p).data) > 2000 for p in pics)


def test_guests_through_a_tunnel_have_their_own_limits(w):
    w.app.CFG.update(max_per_hour=1)
    w.start(T[0])
    a, b = w.phone(), w.phone()
    for c in (a, b):
        c.environ_base["HTTP_CF_RAY"] = "x"
        c.get("/")
    assert w.add(a, T[1]).status_code == 200 and w.add(b, T[2]).status_code == 200
    assert w.add(a, T[3]).status_code == 429
    c, d = w.phone(), w.phone()  # on the Wi-Fi it still goes by address, so clearing cookies doesn't help
    assert w.add(c, T[4]).status_code == 200 and w.add(d, T[5]).status_code == 429


def test_only_the_host_sees_links_to_admin_and_the_tv(w):
    for pin in ("", "99"):  # on the PIN page as well
        w.app.CFG["guest_pin"] = pin
        page = w.phone().get("/").get_data(as_text=True)
        assert 'href="/admin' not in page and 'href="/tv' not in page
    page = w.host.get("/").get_data(as_text=True)
    assert 'href="/admin' in page and 'href="/tv' in page
