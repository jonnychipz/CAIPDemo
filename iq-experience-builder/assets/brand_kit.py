"""Find an organization's public brand colors and logo, so every demo looks like the organization it is built for.

Usage: python3 brand_kit.py --url https://www.example.com [--name "Organization"] [--logo-url URL] [--out work/brand]

Reads the organization's public home page (and up to four of its stylesheets), and Wikipedia's infobox logo when --name
is given and the site has no usable logo. Prints JSON with the proposed palette (primary, primaryDark, accent, each with
its white-text contrast), the logo file it saved (SVG, PNG, JPEG or WebP; SVG is sanitized: no scripts, event handlers or
external references) and where it came from, the color candidates and notes. Writes brand.json and the logo to --out.

Review the result: the palette must look like the organization's brand (compare it with the logo and the site). Then:
  python3 scaffold.py ... --brand-kit work/brand        (applies the palette and the logo)
or pass --brand "primary,primaryDark,accent" and --logo work/brand/logo.svg yourself. Only plain GET requests to public
pages are made. Use the organization's own public logo only; if none is found, the demo shows the monogram. For external
use, ask the organization's brand team for an approved logo file. Without network access (a host whose scripts can't reach
the web) it stops after the first request, writes nothing, exits with code 2 and says what to pass to scaffold.py instead."""
import argparse
import colorsys
import errno
import json
import os
import re
import socket
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
WIKI_UA = "MicrosoftIQExperienceBuilder/1.0 (brand helper)"
MAX_LOGO = 300_000
SVG_NS = "http://www.w3.org/2000/svg"
EDITOR_NS = "urn:brand-kit:undeclared:"  # stands in for prefixes an inline SVG uses without declaring; removed after parsing
SOCIAL = re.compile(r"facebook|twitter|linkedin|instagram|youtube|tiktok|pinterest|x-logo|social|search|menu|hamburger|close|chevron|arrow|caret", re.I)
# graphics that sit next to a logo but are not one: ratings, review stars, awards, badges, app-store buttons
NOT_LOGO = re.compile(r"\b(?:\d\s*-?\s*)?(?:stars?|rating|ratings|reviews?|award|awards|badge|badges|app-?store|google-?play|trustpilot|seal)\b", re.I)
TIMEOUT = 8  # seconds per request: short, so a host without network fails fast instead of hanging
NEUTRAL = "#3A4A5E,#26313F,#6B8FB3"  # the neutral palette for --brand when neither the site nor the user can supply colors
# errors that mean the network itself is unreachable (Windows socket codes and POSIX errno), not that one site answered badly
OFFLINE_CODES = {10013, 10050, 10051, 10060, 10061, 10064, 10065} | {getattr(errno, n) for n in (
    "ENETUNREACH", "EHOSTUNREACH", "ENETDOWN", "ECONNREFUSED", "ETIMEDOUT", "EACCES", "EPERM") if hasattr(errno, n)}


def get(url, limit=4_000_000, ua=UA, timeout=TIMEOUT):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit + 1)
        if len(data) > limit:
            raise ValueError(f"larger than {limit} bytes")
        return data, r.headers.get_content_type(), r.geturl()


def offline(e):
    """True when an error means scripts cannot reach the web at all (no name resolution, no route, refused, blocked or
    timed out), not that the site answered with an error (an HTTP status, a certificate problem) the other sources may avoid."""
    if isinstance(e, urllib.error.HTTPError):
        return False
    r = e.reason if isinstance(e, urllib.error.URLError) else e
    if isinstance(r, (socket.gaierror, TimeoutError, ConnectionRefusedError, PermissionError)):
        return True
    return isinstance(r, OSError) and bool({getattr(r, "winerror", None), r.errno} & OFFLINE_CODES)


def no_network(url, e):
    """Stop at once without network: say what failed and what to do instead, write nothing and exit 2."""
    reason = getattr(e, "reason", e)
    msg = (f"No network: brand_kit.py could not reach {url} ({reason}). Scripts here cannot use the web (Microsoft 365 Copilot Chat, "
           "for example, runs skill scripts without network access), so nothing else was tried and no brand.json was written. "
           "Find the organization's brand colors and public logo with your own web search or browser, or ask the user, then pass them "
           "on as --brand \"#primary,#primaryDark,#accent\" and --logo <file> (scaffold.py takes both). If neither works, use the neutral palette "
           f"--brand \"{NEUTRAL}\", keep the monogram and say so with the matching gap message.")
    print(json.dumps({"site": url, "offline": True, "palette": None, "brandArg": None, "logo": None, "logoSource": None,
                      "candidates": [], "notes": [msg]}, indent=1))
    print(msg, file=sys.stderr)
    sys.exit(2)


# ---------- colors ----------
def norm(c):
    c = (c or "").strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", c)
    if m:
        h = m.group(1)
        return "#" + ("".join(x * 2 for x in h) if len(h) == 3 else h).upper()
    m = re.fullmatch(r"rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})(?:[\s,/]+[\d.%]+)?\s*\)", c)
    if m:
        r, g, b = (min(255, int(v)) for v in m.groups())
        return f"#{r:02X}{g:02X}{b:02X}"
    return None


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def hexof(r, g, b):
    return "#" + "".join(f"{max(0, min(255, round(v * 255))):02X}" for v in (r, g, b))


def hls(h):
    return colorsys.rgb_to_hls(*rgb(h))


def lum(h):
    def ch(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b="#FFFFFF"):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def with_l(h, light):
    hh, _, s = hls(h)
    return hexof(*colorsys.hls_to_rgb(hh, max(0.0, min(1.0, light)), s))


def readable(h, target):
    """Darken a color (same hue) until white text on it reaches the target contrast."""
    out = h
    _, light, _ = hls(h)
    while contrast(out) < target and light > 0.04:
        light -= 0.01
        out = with_l(h, light)
    return out


def brandish(h):
    _, light, s = hls(h)
    return 0.1 <= light <= 0.88 and s >= 0.28


def hue_gap(a, b):
    d = abs(hls(a)[0] - hls(b)[0]) * 360
    return min(d, 360 - d)


# ---------- logos ----------
def local(tag):
    return tag.rsplit("}", 1)[-1]


def clean_svg(data, fill=None):
    text = data.decode("utf-8", "replace") if isinstance(data, bytes) else data
    text = re.sub(r"<!DOCTYPE[^>]*(\[.*?\])?\s*>", "", text, flags=re.S | re.I)
    if "<svg" not in text[:4000].lower():
        raise ValueError("not an SVG")
    if not re.search(r"<svg[^>]*\sxmlns=", text, re.I):
        text = re.sub(r"<svg\b", f'<svg xmlns="{SVG_NS}"', text, count=1, flags=re.I)
    # inline SVG copied out of an HTML page often uses xlink: or editor prefixes (sketch:, inkscape:) it never declares
    declared = set(re.findall(r"\sxmlns:([A-Za-z_][\w.-]*)\s*=", text))
    used = set(re.findall(r"</?([A-Za-z_][\w.-]*):[A-Za-z_][\w.-]*", text)) | set(re.findall(r"\s([A-Za-z_][\w.-]*):[A-Za-z_][\w.-]*\s*=", text))
    missing = sorted(used - declared - {"xml", "xmlns"})
    if missing:
        decl = "".join(f' xmlns:{p}="{"http://www.w3.org/1999/xlink" if p == "xlink" else EDITOR_NS + p}"' for p in missing)
        text = re.sub(r"<svg\b", "<svg" + decl, text, count=1, flags=re.I)
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    root = ET.fromstring(text)
    if local(root.tag) != "svg":
        raise ValueError("root is not <svg>")
    banned = {"script", "foreignObject", "iframe", "object", "embed", "audio", "video", "animate", "set", "animateTransform", "animateMotion", "image"}
    for parent in list(root.iter()):
        for child in list(parent):
            if local(child.tag) in banned or child.tag.startswith("{" + EDITOR_NS):
                parent.remove(child)
    fills = 0
    for el in root.iter():
        for k in list(el.attrib):
            if k.startswith("{" + EDITOR_NS):
                del el.attrib[k]
                continue
            lk, v = local(k).lower(), el.attrib[k]
            if lk.startswith("on") or (lk == "href" and not v.startswith("#")) or re.search(r"url\(\s*['\"]?(?!#)", v) or "javascript:" in v.lower():
                del el.attrib[k]
            elif lk in ("fill", "stroke", "stop-color") and norm(v):
                fills += 1
        if local(el.tag) == "style" and el.text:
            el.text = re.sub(r"@import[^;]+;|url\(\s*['\"]?(?!#)[^)]*\)", "", el.text)
            fills += len(re.findall(r"(?:fill|stroke|stop-color)\s*:\s*#[0-9a-fA-F]{3,6}", el.text))
    w, h = root.attrib.get("width", ""), root.attrib.get("height", "")
    if "viewBox" not in root.attrib and re.fullmatch(r"[\d.]+(px)?", w) and re.fullmatch(r"[\d.]+(px)?", h):
        root.set("viewBox", f"0 0 {float(w.rstrip('px'))} {float(h.rstrip('px'))}")
    if "viewBox" not in root.attrib:
        raise ValueError("no viewBox or size")
    for k in ("width", "height", "class", "style", "aria-hidden", "focusable"):
        root.attrib.pop(k, None)
    recolored = False
    if not fills and fill:
        root.set("fill", fill)
        recolored = True
    out = ET.tostring(root, encoding="unicode")
    if not re.search(r"<(path|rect|circle|ellipse|polygon|polyline|text|g|use)\b", out):
        raise ValueError("no drawing")
    return out.encode("utf-8"), recolored


def svg_colors(svg):
    t = svg.decode("utf-8", "replace") if isinstance(svg, bytes) else svg
    cols = [norm(m) for m in re.findall(r"(?:fill|stroke|stop-color)\s*[:=]\s*[\"']?\s*(#[0-9a-fA-F]{3,6}|rgba?\([^)]*\))", t)]
    return [c for c in cols if c]


def png_colors(data, limit=6):
    """The main colors of a PNG logo (8-bit, non-interlaced), with their share of the opaque pixels."""
    import zlib
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return []
    i, idat, plte, hdr = 8, b"", None, None
    while i + 8 <= len(data):
        ln, typ = struct.unpack(">I", data[i:i + 4])[0], data[i + 4:i + 8]
        body = data[i + 8:i + 8 + ln]
        i += 12 + ln
        if typ == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", body)
        elif typ == b"PLTE":
            plte = body
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
    if not hdr:
        return []
    w, h, bd, ct, _, _, inter = hdr
    if bd != 8 or inter or ct not in (0, 2, 3, 4, 6) or w * h > 1_000_000:
        return []
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    raw, stride, pos, prev, counts, seen = zlib.decompress(idat), w * bpp, 0, bytearray(w * bpp), {}, 0
    step = max(1, (w * h) // 40000)
    for y in range(h):
        f, line = raw[pos], bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b, c = prev[x], (prev[x - bpp] if x >= bpp else 0)
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else (b if pb <= pc else c))) & 255
        prev = line
        for x in range(0, w, step):
            o = x * bpp
            if ct == 6:
                r, g, bl, al = line[o:o + 4]
            elif ct == 2:
                (r, g, bl), al = line[o:o + 3], 255
            elif ct == 3 and plte:
                k = line[o] * 3
                (r, g, bl), al = plte[k:k + 3], 255
            elif ct == 4:
                r = g = bl = line[o]
                al = line[o + 1]
            else:
                r = g = bl = line[o]
                al = 255
            if al < 128:
                continue
            seen += 1
            key = (r >> 3, g >> 3, bl >> 3)
            e = counts.setdefault(key, [0, 0, 0, 0])
            e[0] += 1; e[1] += r; e[2] += g; e[3] += bl
    out = []
    for n, rs, gs, bs in sorted(counts.values(), key=lambda v: -v[0]):
        c = f"#{round(rs / n):02X}{round(gs / n):02X}{round(bs / n):02X}"
        if brandish(c):
            out.append((c, n / max(1, seen)))
    return out[:limit]


def raster_size(data, kind):
    try:
        if kind == "png" and data[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", data[16:24])
        if kind == "jpeg":
            i = 2
            while i < len(data) - 9:
                if data[i] != 0xFF:
                    i += 1
                    continue
                mk, ln = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
                if mk in (0xC0, 0xC1, 0xC2, 0xC3):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return w, h
                i += 2 + ln
        if kind == "webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            c = data[12:16]
            if c == b"VP8X":
                return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
            if c == b"VP8 ":
                w, h = struct.unpack("<HH", data[26:30])
                return w & 0x3FFF, h & 0x3FFF
            if c == b"VP8L":
                b = int.from_bytes(data[21:25], "little")
                return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
    except Exception:
        pass
    return None


def kind_of(data, ctype, url):
    u = url.lower().split("?")[0]
    if "svg" in ctype or u.endswith(".svg") or data[:200].lstrip().lower().startswith((b"<svg", b"<?xml")):
        return "svg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def attrs(tag):
    return {k.lower(): v for k, v in re.findall(r"([\w:-]+)\s*=\s*[\"']([^\"']*)[\"']", tag)}


def candidates(html, base, name):
    """Logo candidates in the page, best first: (score, kind, value, how)."""
    out, n = [], len(html) or 1
    words = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", name or "")]

    def named(t):
        t = t.lower()
        return bool(words) and any(w in t for w in words)
    for m in re.finditer(r"<svg\b[^>]*>.*?</svg>", html, re.S | re.I):
        tag, ctx = m.group(0)[:600], html[max(0, m.start() - 500):m.start()]
        if SOCIAL.search(tag[:300]) or len(m.group(0)) > 250_000:
            continue
        if NOT_LOGO.search(tag[:400]) and not re.search(r"logo", tag[:400], re.I):
            continue
        near = ctx[-350:]
        score = (10 if re.search(r"logo", tag[:300] + near, re.I) else 0) + (4 if named(tag[:400] + near[-200:]) else 0)
        if score:
            score += 2 if m.start() < n * 0.3 else 0
            out.append((score, "inline", m.group(0), "inline SVG on the home page"))
    for m in re.finditer(r"<img\b[^>]*>", html, re.I):
        a = attrs(m.group(0))
        src = a.get("src") or a.get("data-src") or (a.get("srcset", "").split(",")[0].split(" ")[0])
        if not src or src.startswith("data:") and "svg" not in src[:30]:
            continue
        blob = " ".join([src, a.get("alt", ""), a.get("class", ""), a.get("id", "")])
        ctx = html[max(0, m.start() - 300):m.start()]
        if SOCIAL.search(blob) or (NOT_LOGO.search(blob) and not re.search(r"logo", blob, re.I)):
            continue
        score = (9 if re.search(r"logo", blob + ctx[-200:], re.I) else 0) + (4 if named(a.get("alt", "") + " " + src) else 0)
        if score:
            score += {"svg": 3, "png": 2, "webp": 1}.get(src.lower().split("?")[0].rsplit(".", 1)[-1], 0) + (2 if m.start() < n * 0.3 else 0)
            out.append((score, "url", urllib.parse.urljoin(base, src), "logo image on the home page"))
    for m in re.finditer(r"<meta\b[^>]*>", html, re.I):
        a = attrs(m.group(0))
        if a.get("property", a.get("name", "")).lower() in ("og:image", "twitter:image") and re.search(r"logo", a.get("content", ""), re.I):
            out.append((8, "url", urllib.parse.urljoin(base, a["content"]), "logo image named in the page metadata"))
    for m in re.finditer(r"<link\b[^>]*>", html, re.I):
        a = attrs(m.group(0))
        rel, href = a.get("rel", "").lower(), a.get("href")
        if not href:
            continue
        if "apple-touch-icon" in rel:
            out.append((6, "url", urllib.parse.urljoin(base, href), "apple-touch-icon"))
        elif "icon" in rel and (a.get("type", "").endswith("svg+xml") or href.lower().split("?")[0].endswith(".svg")):
            out.append((5, "url", urllib.parse.urljoin(base, href), "SVG site icon"))
        elif "icon" in rel and href.lower().split("?")[0].endswith(".png"):
            sz = max([int(x) for x in re.findall(r"(\d+)x\d+", a.get("sizes", ""))] or [0])
            if sz >= 96:
                out.append((4, "url", urllib.parse.urljoin(base, href), f"PNG site icon {sz}px"))
    return sorted(out, key=lambda x: -x[0])


def wiki_logo(name):
    api = "https://en.wikipedia.org/w/api.php?"
    js = json.loads(get(api + urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": name, "format": "json", "srlimit": 1}), ua=WIKI_UA)[0])
    hits = js.get("query", {}).get("search", [])
    if not hits:
        return None
    title = hits[0]["title"]
    wt = json.loads(get(api + urllib.parse.urlencode({"action": "parse", "page": title, "prop": "wikitext", "section": 0, "format": "json"}), ua=WIKI_UA)[0])
    text = wt.get("parse", {}).get("wikitext", {}).get("*", "")
    m = re.search(r"\|\s*logo\s*=\s*(?:\[\[)?(?:File:|Image:)?\s*([^\]|\n}]+?\.(?:svg|png|jpe?g|webp))", text, re.I)
    if not m:
        return None
    fname = m.group(1).strip()
    info = json.loads(get(api + urllib.parse.urlencode({"action": "query", "titles": "File:" + fname, "prop": "imageinfo", "iiprop": "url|mime|size", "format": "json"}), ua=WIKI_UA)[0])
    pages = list(info.get("query", {}).get("pages", {}).values())
    ii = (pages[0].get("imageinfo") or [{}])[0] if pages else {}
    return (ii.get("url"), f"Wikipedia infobox logo for {title} ({fname})") if ii.get("url") else None


def fetch_logo(value, how, primary, ua=UA):
    if value.startswith("<svg"):
        data, src = value.encode("utf-8"), how
    else:
        data, ctype, final = get(value, limit=1_500_000, ua=ua)
        k = kind_of(data, ctype, final)
        if not k:
            raise ValueError(f"not a supported image ({ctype})")
        if k != "svg":
            size = raster_size(data, k)
            if len(data) > MAX_LOGO:
                raise ValueError(f"{len(data)} bytes; larger than {MAX_LOGO}")
            if not size or min(size) < 40:
                raise ValueError(f"too small ({size})")
            return data, k, f"{how}: {final}", False
        src = f"{how}: {final}"
    svg, recolored = clean_svg(data, fill=primary)
    if len(svg) > MAX_LOGO:
        raise ValueError("SVG larger than 300 KB")
    return svg, "svg", src, recolored


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True, help="the organization's public home page")
    ap.add_argument("--name", help="the organization's name (Wikipedia fallback for the logo)")
    ap.add_argument("--logo-url", help="a specific public logo URL to use instead of searching")
    ap.add_argument("--out", default="brand")
    a = ap.parse_args()
    url = a.url if re.match(r"https?://", a.url) else "https://" + a.url
    notes, cands, page = [], {}, ""

    def add(c, w, src):
        c = norm(c)
        if c and brandish(c):
            near = next((k for k in cands if sum((x - y) ** 2 for x, y in zip(rgb(k), rgb(c))) < 0.004), None)
            c = near or c
            e = cands.setdefault(c, {"score": 0.0, "sources": []})
            e["score"] += w
            if src not in e["sources"]:
                e["sources"].append(src)
    try:
        raw, _, final = get(url)
        page = raw.decode("utf-8", "replace")
        url = final
    except Exception as e:
        if offline(e):
            no_network(url, e)
        notes.append(f"Could not read {url}: {e}. Pass --logo-url, or set the colors from public brand guidelines.")
    for tag in re.findall(r"<meta\b[^>]*>", page, re.I):
        t = attrs(tag)
        if t.get("name", "").lower() in ("theme-color", "msapplication-tilecolor"):
            add(t.get("content"), 6, "theme-color")
    for tag in re.findall(r"<link\b[^>]*>", page, re.I):
        t = attrs(tag)
        if "mask-icon" in t.get("rel", "").lower() and t.get("color"):
            add(t["color"], 6, "mask-icon")
    css = re.findall(r"<style\b[^>]*>(.*?)</style>", page, re.S | re.I)
    sheets = [urllib.parse.urljoin(url, attrs(t).get("href", "")) for t in re.findall(r"<link\b[^>]*rel=[\"'][^\"']*stylesheet[^\"']*[\"'][^>]*>", page, re.I)]
    sheets = list(dict.fromkeys(x for x in sheets if x and "fonts." not in x))
    sheets.sort(key=lambda x: 0 if re.search(r"token|theme|brand|variable|color|palette", x, re.I) else 1)
    for s in sheets[:6]:
        try:
            css.append(get(s, limit=2_500_000)[0].decode("utf-8", "replace"))
        except Exception:
            pass
    text = "\n".join(css)
    state = re.compile(r"success|warning|error|danger|info|alert|focus|hover|active|pressed|disabled|visited|contrast|shadow|overlay|neutral|gray|grey|stone|steel|inverse|subtle|light", re.I)
    for var, val in re.findall(r"--([\w-]*(?:primary|brand|main|accent)[\w-]*)\s*:\s*(#[0-9a-fA-F]{3,6}|rgba?\([^)]*\))", text, re.I):
        if not state.search(var):
            # a site's secondary or tertiary brand colors are accents, not the brand: they must not outvote the logo
            add(val, 1.5 if re.search(r"secondary|tertiary|quaternary|alternate", var, re.I) else 4, f"CSS --{var}")
    freq = {}
    for c in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\(\s*\d{1,3}[\s,]+\d{1,3}[\s,]+\d{1,3}[^)]*\)", text):
        c = norm(c)
        if c and brandish(c):
            freq[c] = freq.get(c, 0) + 1
    top = max(freq.values()) if freq else 1
    for c, k in sorted(freq.items(), key=lambda x: -x[1])[:12]:
        add(c, 3.0 * k / top, "stylesheets")

    logo, logo_kind, logo_src, recolored = None, None, None, False
    tried = [(99, "url", a.logo_url, "logo URL given")] if a.logo_url else candidates(page, url, a.name)
    prim_guess = max(cands.items(), key=lambda x: x[1]["score"])[0] if cands else None
    for _, kind, value, how in tried[:8]:
        try:
            logo, logo_kind, logo_src, recolored = fetch_logo(value, how, prim_guess)
            break
        except Exception as e:
            notes.append(f"Skipped a logo candidate ({how}): {e}")
    if not logo and a.name and not a.logo_url:
        try:
            w = wiki_logo(a.name)
            if w:
                logo, logo_kind, logo_src, recolored = fetch_logo(w[0], w[1], prim_guess, ua=WIKI_UA)
        except Exception as e:
            notes.append(f"Wikipedia logo lookup failed: {e}")
    if logo and logo_kind == "svg":
        for c in dict.fromkeys(svg_colors(logo)):
            add(c, 8, "logo")
    elif logo and logo_kind == "png":
        for c, share in png_colors(logo):
            add(c, 4 + 10 * share, "logo")

    # on a tie, a color the logo itself uses wins
    ranked = sorted(cands.items(), key=lambda x: (-round(x[1]["score"], 3), 0 if "logo" in x[1]["sources"] else 1))
    palette = None
    if ranked:
        base, top = ranked[0][0], ranked[0][1]["score"]
        primary = readable(base, 3.2)
        darker = next((c for c, v in ranked[1:] if hue_gap(c, base) <= 22 and hls(c)[1] <= hls(primary)[1] - 0.08 and v["score"] >= 0.08 * top), None)
        dark = readable(darker or with_l(primary, hls(primary)[1] - 0.12), 4.8)
        acc = next((c for c, v in ranked[1:] if hue_gap(c, base) >= 25 and v["score"] >= 0.05 * top), None) or with_l(base, min(0.72, hls(base)[1] + 0.2))
        palette = {"primary": primary, "primaryDark": dark, "accent": acc, "contrast": {"primary": round(contrast(primary), 2), "primaryDark": round(contrast(dark), 2)}}
        if primary != base:
            notes.append(f"Darkened the brand color {base} to {primary} so white text on it is readable (3:1 or more).")
    else:
        notes.append("No brand color found on the site. Set --brand from the organization's public brand guidelines.")
    if recolored:
        notes.append("The site's SVG takes its color from CSS, so the saved logo is filled with the primary color.")
    os.makedirs(a.out, exist_ok=True)
    logo_path = None
    if logo:
        logo_path = os.path.join(a.out, "logo." + {"jpeg": "jpg"}.get(logo_kind, logo_kind))
        open(logo_path, "wb").write(logo)
    else:
        notes.append("No usable logo found: the demo shows the monogram. Pass --logo-url with the organization's public logo, or ask its brand team for one.")
    result = {"site": url, "palette": palette, "brandArg": ",".join(palette[k] for k in ("primary", "primaryDark", "accent")) if palette else None,
              "logo": logo_path, "logoSource": logo_src, "candidates": [{"color": c, "score": round(v["score"], 2), "from": v["sources"]} for c, v in ranked[:8]], "notes": notes}
    json.dump(result, open(os.path.join(a.out, "brand.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
