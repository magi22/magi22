"""Découpe le haut d'une vraie page en couches (structure, design, images, textes) pour la scène « anatomie » de pro.html.
Usage (depuis SCRAPPING) : uv run python couches.py [url] — écrit couches/<nom>.webp (fond transparent).
wiicode.org refuse les navigateurs automatiques (pare-feu LWS) : la page par défaut est l'accueil de Dëkkël."""
import asyncio
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter
from playwright.async_api import async_playwright

ICI = Path(__file__).parent / "couches"
URL = sys.argv[1] if len(sys.argv) > 1 else "https://dekkel-site.vercel.app/"
MEDIAS = "img, picture, video, canvas, svg, iframe"
TRANSPARENT = "html, body { background: transparent !important; }"
COUCHES = {
    # le squelette : chaque boîte de la page en trait fin, rien d'autre
    "structure": TRANSPARENT + "*, *::before, *::after { color: transparent !important; background: none !important; "
                 "border-color: transparent !important; box-shadow: none !important; text-shadow: none !important; "
                 "outline: 1.5px solid rgba(37, 99, 235, .7) !important; outline-offset: -1px; } "
                 f"{MEDIAS} {{ opacity: 0 !important; }}",
    # le design : formes, boutons, typographie dessinée, sans texte ni photo ni grand fond (retiré par GRANDS)
    "design": TRANSPARENT + "*, *::before, *::after { color: transparent !important; text-shadow: none !important; } "
              f"{MEDIAS} {{ opacity: 0 !important; }}",
    # les images seules
    "images": TRANSPARENT + "*, *::before, *::after { color: transparent !important; background-color: transparent !important; "
              "border-color: transparent !important; box-shadow: none !important; text-shadow: none !important; outline: none !important; }",
    # les textes seuls : ce que lisent Google et les IA
    "textes": TRANSPARENT + "*, *::before, *::after { background: none !important; border-color: transparent !important; "
              f"box-shadow: none !important; }} {MEDIAS} {{ opacity: 0 !important; }}",
}
# fonds en url() = images ; dégradés = design
TRI = """(garder) => { for (const el of document.querySelectorAll('*')) { const b = getComputedStyle(el).backgroundImage;
  if (b === 'none') continue; const photo = b.includes('url(');
  if ((garder === 'images') !== photo || garder === 'design' && photo) el.style.setProperty('background-image', 'none', 'important'); } }"""


# les fonds qui couvrent presque toute la page (section, ciel, nuages) sortent du design : il ne reste que les formes
GRANDS = """() => { const aire = innerWidth * innerHeight;
  for (const el of document.querySelectorAll('body *')) { const r = el.getBoundingClientRect();
    if (r.width * r.height > 0.45 * aire) { el.style.setProperty('background', 'none', 'important'); el.setAttribute('data-grand', ''); } }
  document.head.insertAdjacentHTML('beforeend', '<style>[data-grand]::before, [data-grand]::after { background: none !important; }</style>'); }"""


def relief(png: Path):
    """Ombre douce sous les éléments clairs (lettres, boutons, textes blancs) : lisibles aussi sur le fond blanc de GitHub."""
    im = Image.open(png).convert("RGBA")
    a = im.getchannel("A")
    ombre = Image.new("RGBA", im.size, (6, 12, 28, 0))
    ombre.putalpha(ImageChops.multiply(a.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, v * 2)), Image.new("L", im.size, 120)))
    fond = Image.new("RGBA", im.size, (0, 0, 0, 0))
    fond.alpha_composite(ombre, (0, 3))
    fond.alpha_composite(im)
    fond.save(png)


async def main():
    ICI.mkdir(exist_ok=True)
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        pg = await nav.new_page(viewport={"width": 1280, "height": 800}, reduced_motion="reduce", color_scheme="light")
        await pg.goto(URL, wait_until="load", timeout=90_000)
        await pg.wait_for_timeout(7000)
        await pg.evaluate("window.scrollTo(0, 0)")
        await pg.add_style_tag(content="*, *::before, *::after { animation-play-state: paused !important; transition: none !important; caret-color: transparent !important; }")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=str(ICI / "page.png"))
        for nom, css in COUCHES.items():
            await pg.reload(wait_until="load")
            await pg.wait_for_timeout(7000)
            await pg.evaluate("window.scrollTo(0, 0)")
            await pg.add_style_tag(content="*, *::before, *::after { animation-play-state: paused !important; transition: none !important; }")
            await pg.add_style_tag(content=css)
            if nom in ("design", "images"):
                await pg.evaluate(TRI, nom)
            if nom == "design":
                await pg.evaluate(GRANDS)
            await pg.wait_for_timeout(600)
            await pg.screenshot(path=str(ICI / f"{nom}.png"), omit_background=True)
            print(nom, "ok")
        await nav.close()
    for nom in ("design", "textes"):
        relief(ICI / f"{nom}.png")
    for png in ICI.glob("*.png"):   # WebP : dix fois plus léger dans le dépôt, Three.js le lit pareil
        Image.open(png).save(png.with_suffix(".webp"), quality=90, method=6)
        png.unlink()


asyncio.run(main())
