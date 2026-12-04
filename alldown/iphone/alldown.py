#!/usr/bin/env python3
"""Ey Pommes Alldown fürs iPhone – läuft in der kostenlosen App „a-Shell“ (App Store).

Einrichten (einmal, in a-Shell eintippen):
    curl -L https://eypommes.github.io/ey-pommes/alldown/iphone/alldown.py -o alldown.py && python3 alldown.py --einrichten
Benutzen:
    python3 alldown.py LINK                 bestes Video, WhatsApp-tauglich (H.264 + AAC)
    python3 alldown.py -q 720 LINK          höchstens 720p   (auch 1080, 480)
    python3 alldown.py -q ton LINK          nur den Ton (M4A)
    python3 alldown.py --kurzbefehl TEXT    für den Kurzbefehl „Mit Alldown laden“ (öffnet danach „Alldown sichern“)
    python3 alldown.py --update             Alldown + yt-dlp auf den neuesten Stand bringen
Fertige Dateien: Dateien-App › Auf meinem iPhone › a-Shell › Ey Pommes (je Plattform ein Ordner, das letzte Video
zusätzlich in „Zuletzt“ – dort holt es der Kurzbefehl „Alldown sichern“ ab).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote, urlparse

VERSION = "1.0"
QUELLE = "https://eypommes.github.io/ey-pommes/alldown/iphone/alldown.py"
DOKU = os.path.expanduser("~/Documents")
ZIEL = os.path.join(DOKU, "Ey Pommes")
ZULETZT = os.path.join(ZIEL, "Zuletzt")
SICHERN = "Alldown sichern"           # Name des zweiten Kurzbefehls
PLATTFORMEN = {"youtube.com": "YouTube", "youtu.be": "YouTube", "instagram.com": "Instagram", "tiktok.com": "TikTok"}
# JavaScript-Laufzeit für YouTube: in a-Shell „jsc“ (JavaScriptCore). Zum Testen am PC: ALLDOWN_JS="C:/…/node.exe"
JS_BEFEHL = os.environ.get("ALLDOWN_JS", "jsc")


def sag(*t):
    print(*t, flush=True)


# ---------------------------------------------------------------- Hilfen
def plattform(url):
    host = (urlparse(url).hostname or "").lower()
    for dom, name in PLATTFORMEN.items():
        if host == dom or host.endswith("." + dom):
            return name
    return "Sonstige"


def finde_link(text):
    m = re.search(r"https?://\S+", text or "")
    url = (m.group(0) if m else (text or "").strip()).rstrip(").,;!\"'»“”")
    if url and not url.startswith("http"):
        url = "https://" + url
    if plattform(url) == "Instagram":
        url = url.split("?")[0]
    return url


def sauber(name, laenge=90):
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name).strip(" .")
    return name[:laenge].rstrip(" .") or "Video"


def laeuft(*befehl, timeout=60):
    """Befehl ausführen → (ok, Ausgabe). In a-Shell laufen ffmpeg/jsc als eingebaute Befehle."""
    try:
        r = subprocess.run(list(befehl), capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout or "") + (r.stderr or "")
    except Exception as ex:
        return False, str(ex)


_DA = {}


def da(name):
    if name not in _DA:
        ok, aus = laeuft(name, "-version") if name in ("ffmpeg", "ffprobe") else (False, "")
        _DA[name] = ok or "ffmpeg version" in aus or "ffprobe version" in aus
    return _DA[name]


def js_da():
    if "js" not in _DA:
        _DA["js"] = js_auswerten("(function(){return JSON.stringify({ok:1+1})})()") == '{"ok":2}'
    return _DA["js"]


def js_auswerten(code):
    """Wertet einen JS-Ausdruck aus und gibt das Ergebnis (Text) zurück – über jsc (a-Shell) oder node (Test)."""
    skript = ("var __r=" + code + ";\nif(typeof print==='function'){print(__r)}else{console.log(__r)}\n")
    fd, pfad = tempfile.mkstemp(suffix=".js", dir=DOKU if os.path.isdir(DOKU) else None)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(skript)
        ok, aus = laeuft(JS_BEFEHL, pfad, timeout=180)
    finally:
        try:
            os.remove(pfad)
        except OSError:
            pass
    # letzte Zeile nehmen, die wie JSON aussieht (jsc gibt evtl. zusätzlich den Rückgabewert aus)
    for z in reversed(aus.strip().splitlines()):
        z = z.strip()
        if z.startswith("{"):
            return z
    return None


# ---------------------------------------------------------------- yt-dlp einbinden
def yt():
    try:
        import yt_dlp
    except ImportError:
        sag("yt-dlp fehlt noch. Bitte einmal einrichten:  python3 alldown.py --einrichten")
        sys.exit(1)
    return yt_dlp


def js_einbinden():
    """Eigene yt-dlp-JS-Laufzeit „ashell“, die Aufgaben über jsc löst (YouTube gibt sonst 403)."""
    try:
        from yt_dlp.extractor.youtube.jsc._builtin.ejs import EJSBaseJCP
        from yt_dlp.extractor.youtube.jsc.provider import register_preference, register_provider
        from yt_dlp.globals import supported_js_runtimes
        from yt_dlp.utils._jsruntime import JsRuntime, JsRuntimeInfo
    except Exception as ex:
        sag("  (JavaScript-Anbindung nicht möglich:", ex, ")")
        return False

    class AShellJsRuntime(JsRuntime):
        def _info(self):
            return JsRuntimeInfo("ashell", "jsc", "1", (1,), True)

    supported_js_runtimes.value["ashell"] = AShellJsRuntime

    @register_provider
    class AShellJCP(EJSBaseJCP):
        PROVIDER_NAME = "ashell"
        JS_RUNTIME_NAME = "ashell"

        def _run_js_runtime(self, stdin, /):
            code = ("(function(){let __aus=null;const console={log:(s)=>{__aus=s},warn(){},error(){},info(){},debug(){}};"
                    "try{eval(" + json.dumps(stdin) + ")}catch(e){return JSON.stringify({__fehler:String(e&&e.stack||e)})}"
                    "if(__aus){try{const o=JSON.parse(__aus);delete o.preprocessed_player;__aus=JSON.stringify(o)}catch(e){}}"
                    "return __aus;})()")
            return js_auswerten(code) or ""

    @register_preference(AShellJCP)
    def _vorzug(provider, requests):
        return 2000

    return True


class _Logger:
    def debug(self, m):
        pass

    def info(self, m):
        pass

    def warning(self, m):
        pass

    def error(self, m):
        pass   # Fehler zeigt main() einmal, kurz und auf Deutsch


def kurz(m):
    m = str(m).replace("ERROR: ", "").strip()
    k = m.lower()
    for muster, text in (
            (("empty media response", "login required", "cookies"), "Die Seite gibt dieses Video gerade nicht heraus (privat, nur mit Anmeldung oder kurz gesperrt). Bitte später nochmal versuchen."),
            (("private video",), "Das Video ist privat."),
            (("unsupported url",), "Dieser Link wird nicht unterstützt."),
            (("video unavailable",), "Das Video ist nicht (mehr) verfügbar."),
            (("sign in to confirm",), "YouTube verlangt hier eine Anmeldung (z. B. Altersprüfung) – das geht hier nicht."),
            (("requested format is not available", "http error 403"), "YouTube gibt das Video nicht heraus. Meist fehlt JavaScript (jsc) oder yt-dlp ist veraltet: python3 alldown.py --update"),
            (("getaddrinfo", "unable to resolve", "network is unreachable", "timed out"), "Keine Verbindung zum Internet."),
            (("no space left",), "Kein Speicherplatz mehr frei.")):
        if any(x in k for x in muster):
            return text
    return m[:300]


# ---------------------------------------------------------------- Prüfen + Umwandeln (ffprobe/ffmpeg)
def probe(pfad):
    ok, aus = laeuft("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", pfad)
    try:
        return json.loads(aus[aus.index("{"):]) if ok else None
    except ValueError:
        return None


def faststart(pfad):
    """moov vor mdat? (MP4-Kästen der obersten Ebene lesen)"""
    try:
        with open(pfad, "rb") as f:
            while True:
                kopf = f.read(8)
                if len(kopf) < 8:
                    return False
                n, typ = int.from_bytes(kopf[:4], "big"), kopf[4:]
                if n == 1:
                    n = int.from_bytes(f.read(8), "big") - 8
                if typ == b"moov":
                    return True
                if typ == b"mdat":
                    return False
                f.seek(n - 8, 1)
    except OSError:
        return False


def bitrate(hoehe):
    return "1500k" if hoehe <= 480 else "3000k" if hoehe <= 720 else "6000k" if hoehe <= 1080 else "12000k"


def ffmpeg_lauf(args, dauer, text):
    """ffmpeg mit Prozentanzeige (wenn a-Shell die Ausgabe laufend liefert), sonst einfach laufen lassen."""
    befehl = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1", "-nostats"] + args
    try:
        p = subprocess.Popen(befehl, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for z in p.stdout:
            if z.startswith("out_time_us=") and dauer:
                try:
                    pz = min(99, int(z.split("=")[1]) / 1e6 / dauer * 100)
                    print(f"\r  {text} … {pz:3.0f} %", end="", flush=True)
                except ValueError:
                    pass
        fehler = p.stderr.read()
        p.wait()
        print(f"\r  {text} … 100 %" if p.returncode == 0 else "", flush=True)
        return p.returncode == 0, fehler
    except Exception:
        sag(f"  {text} …")
        return laeuft(*befehl, timeout=3600)


def handy_tauglich(pfad, ton_only=False):
    """Prüft mit ffprobe und wandelt nur bei Bedarf um (H.264 High/Main/Baseline, yuv420p, AAC, faststart)."""
    if not da("ffprobe") or not da("ffmpeg"):
        return pfad
    info = probe(pfad)
    if not info:
        return pfad
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    dauer = float(info.get("format", {}).get("duration") or 0)
    basis, _ = os.path.splitext(pfad)
    if ton_only or not v:
        if a and a.get("codec_name") == "aac" and pfad.endswith(".m4a"):
            return pfad
        neu = basis + ".m4a"
        tmp = basis + ".handy-tmp.m4a"
        ok, fehler = ffmpeg_lauf(["-i", pfad, "-vn", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], dauer, "Ton umwandeln")
        if ok:
            os.remove(pfad)
            os.replace(tmp, neu)
            return neu
        sag("  Umwandeln ging nicht:", fehler[-200:])
        return pfad
    v_ok = (v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p"
            and (v.get("profile") or "") in ("High", "Main", "Baseline", "Constrained Baseline")
            and int(v.get("level") or 0) <= 42 and int(v.get("width") or 1) % 2 == 0 and int(v.get("height") or 1) % 2 == 0)
    a_ok = a is None or a.get("codec_name") == "aac"
    if v_ok and a_ok and pfad.endswith(".mp4") and faststart(pfad):
        sag("  Format passt schon (H.264 + AAC) ✓")
        return pfad
    neu = basis + ".mp4"
    tmp = basis + ".handy-tmp.mp4"
    ton = ["-c:a", "copy"] if a_ok else ["-c:a", "aac", "-b:a", "160k"]
    if v_ok:
        args = ["-i", pfad, "-map", "0:v:0", "-map", "0:a:0?", "-c:v", "copy", "-tag:v", "avc1"] + ton + ["-movflags", "+faststart", tmp]
        ok, fehler = ffmpeg_lauf(args, dauer, "Umpacken")
    else:
        h = min(int(v.get("width") or 0), int(v.get("height") or 0)) or 1080
        skal = ("scale=w='if(gt(iw,ih),min(1920,iw),min(1080,iw))':h=-2,scale=trunc(iw/2)*2:trunc(ih/2)*2")
        gemeinsam = ["-i", pfad, "-map", "0:v:0", "-map", "0:a:0?", "-vf", skal, "-pix_fmt", "yuv420p"]
        ok, fehler = ffmpeg_lauf(gemeinsam + ["-c:v", "h264_videotoolbox", "-b:v", bitrate(min(h, 1080)), "-profile:v", "high", "-tag:v", "avc1"]
                                 + ["-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp], dauer, "Handy-Format")
        if not ok:   # kein Hardware-Encoder (z. B. am PC) → libx264
            ok, fehler = ffmpeg_lauf(gemeinsam + ["-c:v", "libx264", "-preset", "fast", "-crf", "21", "-profile:v", "high", "-tag:v", "avc1"]
                                     + ["-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp], dauer, "Handy-Format")
    if ok and os.path.exists(tmp):
        os.remove(pfad)
        os.replace(tmp, neu)
        return neu
    if os.path.exists(tmp):
        os.remove(tmp)
    sag("  Umwandeln ging nicht – die Datei bleibt, wie sie ist.", (fehler or "")[-200:])
    return pfad


# ---------------------------------------------------------------- Laden
def format_spec(q, ffmpeg):
    if q == "ton":
        return "ba[acodec^=mp4a]/ba[ext=m4a]/ba/b"
    h = "" if q == "best" else f"[height<={q}]"
    hq = "" if q == "best" else f"[height<=?{q}]"
    v = "[vcodec~='^(avc1|h264)']"
    if not ffmpeg:   # ohne ffmpeg kein Zusammenfügen → nur fertige Dateien mit Bild + Ton
        return f"b{hq}[ext=mp4][vcodec^=?avc1][acodec^=?mp4a]/b{hq}[ext=mp4]/b{hq}/b"
    return "/".join((f"bv*{h}{v}+ba[acodec^=mp4a]", f"b{h}{v}", f"bv*{h}{v}+ba",
                     f"b{hq}[ext=mp4][vcodec^=?avc1][acodec^=?mp4a]", f"bv*{h}+ba", f"b{h}", "b"))


def laden(text, q="best"):
    yt_dlp = yt()
    url = finde_link(text)
    if not url.startswith("http"):
        raise SystemExit("Kein Link gefunden.")
    plat = plattform(url)
    ffmpeg = da("ffmpeg")
    js = js_da() and js_einbinden()
    sag(f"🍟 Ey Pommes Alldown {VERSION} – {plat}")
    if plat == "YouTube" and not js:
        sag("  Hinweis: ohne JavaScript (jsc) gibt YouTube oft keine Videos heraus.")
    ordner = os.path.join(ZIEL, plat)
    os.makedirs(ordner, exist_ok=True)
    stand = {"zeit": 0}

    def hook(d):
        if d.get("status") == "downloading" and time.time() - stand["zeit"] > 0.4:
            stand["zeit"] = time.time()
            tot = d.get("total_bytes") or d.get("total_bytes_estimate")
            got = d.get("downloaded_bytes") or 0
            mb = got / 1048576
            print(f"\r  Lade … {got / tot * 100:3.0f} %  ({mb:.1f} MB)   " if tot else f"\r  Lade … {mb:.1f} MB   ", end="", flush=True)
        elif d.get("status") == "finished":
            print("\r  Lade … 100 %                ", flush=True)

    opts = {"quiet": True, "no_warnings": True, "noplaylist": True, "logger": _Logger(), "progress_hooks": [hook],
            "format": format_spec(q, ffmpeg), "outtmpl": {"default": os.path.join(ordner, "%(title).90B [%(id)s].%(ext)s")},
            "restrictfilenames": False, "windowsfilenames": True, "retries": 5, "fragment_retries": 5,
            "concurrent_fragment_downloads": 4, "overwrites": True}
    if ffmpeg:
        opts["merge_output_format"] = None if q == "ton" else "mp4"
    else:
        opts["fixup"] = "never"
    if js:
        opts["js_runtimes"] = {"ashell": {}}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        if info.get("_type") == "playlist":
            info = next((e for e in info.get("entries") or [] if e), None) or {}
        pfad = (info.get("requested_downloads") or [{}])[0].get("filepath") or info.get("filepath")
    if not pfad or not os.path.exists(pfad):
        raise SystemExit("Download fehlgeschlagen.")
    pfad = handy_tauglich(pfad, ton_only=(q == "ton"))
    # schöner Name ohne [ID]
    titel = sauber(info.get("title") or info.get("id") or "Video")
    endung = os.path.splitext(pfad)[1]
    schoen = os.path.join(ordner, titel + endung)
    if os.path.abspath(schoen) != os.path.abspath(pfad):
        n = 1
        while os.path.exists(schoen):
            n += 1
            schoen = os.path.join(ordner, f"{titel} ({n}){endung}")
        os.replace(pfad, schoen)
        pfad = schoen
    # „Zuletzt“ enthält nur die letzte Datei (fester Link, kostet keinen Platz) – dort holt der Kurzbefehl sie ab
    os.makedirs(ZULETZT, exist_ok=True)
    for alt in os.listdir(ZULETZT):
        try:
            os.remove(os.path.join(ZULETZT, alt))
        except OSError:
            pass
    zl = os.path.join(ZULETZT, os.path.basename(pfad))
    try:
        os.link(pfad, zl)
    except OSError:
        shutil.copy2(pfad, zl)
    mb = os.path.getsize(pfad) / 1048576
    sag(f"✓ Fertig: Ey Pommes/{plat}/{os.path.basename(pfad)} ({mb:.1f} MB)")
    return pfad


# ---------------------------------------------------------------- Einrichten / Update
def pip(*pakete):
    for befehl in ([sys.executable, "-m", "pip"], ["pip"], ["pip3"]):
        ok, aus = laeuft(*befehl, "install", "--upgrade", *pakete, timeout=900)
        if ok:
            return True
    sag(aus[-400:])
    return False


def einrichten():
    sag(f"🍟 Ey Pommes Alldown {VERSION} einrichten")
    sag("[ 10 %] yt-dlp installieren/aktualisieren (dauert ein bis zwei Minuten) …")
    if not pip("yt-dlp", "yt-dlp-ejs"):
        sag("yt-dlp ließ sich nicht installieren. Internet an? Dann nochmal versuchen.")
        return
    sag("[ 70 %] Werkzeuge prüfen …")
    sag("  ffmpeg  (Zusammenfügen/Umwandeln):", "✓" if da("ffmpeg") else "✗ fehlt – Videos dann ohne Umwandeln")
    sag("  ffprobe (WhatsApp-Prüfung):       ", "✓" if da("ffprobe") else "✗ fehlt")
    sag("  jsc     (für YouTube):            ", "✓" if js_da() else "✗ fehlt – YouTube geht dann oft nicht")
    os.makedirs(ZIEL, exist_ok=True)
    sag("[100 %] Fertig! Test:  python3 alldown.py https://youtu.be/jNQXAC9IVRw")
    sag("Dann noch die zwei Kurzbefehle anlegen – Anleitung: https://eypommes.github.io/ey-pommes/alldown/#iphone")


def update():
    import urllib.request
    sag("[ 10 %] Alldown holen …")
    ziel = os.path.abspath(__file__)
    with urllib.request.urlopen(QUELLE, timeout=60) as r:
        neu = r.read()
    if b"Ey Pommes Alldown" not in neu:
        raise SystemExit("Update-Datei sieht falsch aus – abgebrochen.")
    with open(ziel + ".neu", "wb") as f:
        f.write(neu)
    os.replace(ziel + ".neu", ziel)
    m = re.search(rb'VERSION = "([^"]+)"', neu)
    sag(f"[ 40 %] Alldown {m.group(1).decode() if m else '?'} gespeichert")
    sag("[ 50 %] yt-dlp aktualisieren …")
    pip("yt-dlp", "yt-dlp-ejs")
    sag("[100 %] Alles aktuell.")


def kurzbefehl_sichern():
    """Öffnet den zweiten Kurzbefehl, der die Datei aus „Zuletzt“ teilt/sichert."""
    url = "shortcuts://run-shortcut?name=" + quote(SICHERN)
    ok, _ = laeuft("open", url, timeout=20)
    if not ok:
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception:
            pass


def main(argv):
    if not argv:
        sag(f"🍟 Ey Pommes Alldown {VERSION}")
        try:
            argv = [input("Link einfügen: ")]
        except EOFError:
            return
    if argv[0] in ("--version", "-v"):
        return sag(VERSION)
    if argv[0] == "--einrichten":
        return einrichten()
    if argv[0] == "--update":
        return update()
    if argv[0] in ("-h", "--hilfe", "--help"):
        return sag(__doc__)
    q, kurz, rest = "best", False, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "-q" and i + 1 < len(argv):
            q = argv[i + 1].lower().replace("p", "")
            q = "ton" if q in ("ton", "audio", "mp3", "m4a") else q if q in ("1080", "720", "480") else "best"
            i += 2
            continue
        if a == "--kurzbefehl":
            kurz = True
        else:
            rest.append(a)
        i += 1
    try:
        laden(" ".join(rest), q)
    except SystemExit as ex:
        sag("✗", ex)
        return
    except Exception as ex:
        sag("✗", kurz(ex))
        return
    if kurz:
        kurzbefehl_sichern()


if __name__ == "__main__":
    main(sys.argv[1:])
