"""python tools/pictures.py: the preview of a link (1200x630) of the front page and of the 300 biggest towns: left 1956-57, right today. Two requests a town, two towns at a time"""
import io, json, math, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, "compartir"); os.makedirs(OUT, exist_ok=True)
W, H, FOOT = 1200, 630, 138
def font(size, w=800, d=72):
    f = ImageFont.truetype(os.path.join(HERE, "tools", "archivo.ttf"), size); f.set_variation_by_axes([w, d]); return f
def get(old, box):
    base, layer = ("https://www.ign.es/wms/pnoa-historico", "AMS_1956-1957") if old else ("https://www.ign.es/wms-inspire/pnoa-ma", "OI.OrthoimageCoverage")
    q = dict(service="WMS", request="GetMap", version="1.3.0", layers=layer, styles="", crs="EPSG:3857", format="image/jpeg", width=W, height=H - FOOT, bbox=",".join("%.2f" % v for v in box))
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(base + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "map-preview/1.0"}), timeout=60) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGB")
        except Exception as e:
            err = e; time.sleep(3 * (k + 1))
    raise err
def draw(t):   # Cartagena: the old photograph has the port in white, so its preview looks a little to the north
    slug, name, lon, lat, m = t; lat += {"cartagena": .0042}.get(slug, 0); dst = os.path.join(OUT, slug + ".jpg")
    if os.path.exists(dst) and "again" not in sys.argv: return slug, "there"
    x, y = lon * 20037508.342789244 / 180, math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137
    a = m * 1.15 / math.cos(math.radians(lat)) / 2; b = a * (H - FOOT) / W; box = (x - a, y - b, x + a, y + b); old, new = get(True, box), get(False, box)
    white = sum(old.convert("L").histogram()[253:]) / (W * (H - FOOT))
    if white > .5: return slug, "no old photograph"
    im = Image.new("RGB", (W, H), "#12110f"); im.paste(old.crop((0, 0, W // 2, H - FOOT)), (0, 0)); im.paste(new.crop((W // 2, 0, W, H - FOOT)), (W // 2, 0)); d = ImageDraw.Draw(im)
    d.rectangle((W // 2 - 3, 0, W // 2 + 2, H - FOOT), fill="#efe9dc"); f = font(56)
    for txt, right in (("1956-57", False), ("Hoy", True)):
        w = d.textlength(txt, f) + 40; x0 = W - w if right else 0; d.rectangle((x0, 0, x0 + w, 76), fill="#12110f"); d.text((x0 + 20, 39), txt, "#efe9dc", f, anchor="lm")
    size = 84; txt = name if slug != "1956" else "Tu calle hace 70 años"
    if "/" in txt and d.textlength(txt, font(56)) > W - 380: txt = txt.split("/")[0]   # two long names: the first, that it can be read
    while d.textlength(txt, font(size)) > W - 380 and size > 36: size -= 2
    d.text((30, H - FOOT / 2 + 2), txt, "#efe9dc", font(size), anchor="lm"); d.text((W - 30, H - FOOT / 2 - 12), "cesio.es/1956", "#ff5a3c", font(42), anchor="rm"); d.text((W - 30, H - 22), "Obra derivada de AMS 1956-1957 y PNOA, CC BY 4.0 scne.es", "#b9b1a1", font(17, 400, 80), anchor="rm")
    im.save(dst, quality=82, optimize=True, progressive=True); return slug, "drawn"
if __name__ == "__main__":
    big = json.load(open(os.path.join(HERE, "tools", "big.json"), encoding="utf8")); L = [["1956", "", -.1262, 38.5392, 1500]] + big
    only = [a for a in sys.argv[1:] if a != "again"]; L = [t for t in L if not only or t[0] in only]; bad = []
    with ThreadPoolExecutor(2) as p:
        for r in p.map(lambda t: draw(t), L):
            if r[1] == "no old photograph": bad.append(r[0])
    print(len(L), "pictures; without old photograph:", bad)
