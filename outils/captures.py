"""Captures d'écran des sites en ligne pour le CV GitHub.

Deux formats :
  - « long » (par défaut) : bureau 1280 px, les 2 400 premiers pixels de la page, réduits en 640 × 1200 (la carte du site
    fait défiler la page comme un visiteur) → outils/captures/<domaine>-long.jpg
  - « mobile » : téléphone 390 px, les 1 600 premiers pixels, pour le téléphone de la bannière → <domaine>-mobile.jpg
Lancer avec un Python qui a Playwright, par exemple depuis SCRAPPING :
  uv run python "<chemin>/outils/captures.py" [long|mobile] [domaine ...]
Aucune bannière de cookies n'est acceptée : elles sont masquées pour la photo, sans clic.
"""
import asyncio
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

DOSSIER = Path(__file__).resolve().parent / "captures"
SITES = ["wiicode.org", "dekkel-site.vercel.app", "jelifrance.com", "cliniqmax.com", "firoisport.com", "leplatdujour.ch",
         "directcolis.vercel.app", "aemesn.com", "cnod-sn.com", "ssoophtalmo.com", "juanines.com", "afrikati.store",
         "wiicar-sn.com", "mla-consulting.org", "birdes.org", "faseya.com", "wiishoot.com", "jeli.africa", "yatouze.com",
         "hypnotime.eu"]
FORMATS = {"long": dict(vue=(1280, 800), haut=2400, taille=(640, 1200), suffixe="long", mobile=False),
           "mobile": dict(vue=(390, 844), haut=1600, taille=(390, 1600), suffixe="mobile", mobile=True)}
MASQUER = """() => {
  const re = /cookie|traceur|vie priv|consent|confidentialit|besoin d.aide|assistance est l/i;  // bandeaux et fenêtres d'aide
  for (const el of document.querySelectorAll('body *')) {
    const s = getComputedStyle(el);
    if ((s.position === 'fixed' || s.position === 'sticky') && re.test(el.innerText || '') && el.innerText.length < 1500
        && !el.querySelector('nav, header')) el.style.setProperty('display', 'none', 'important');
  }
}"""


async def capturer(ctx, domaine: str, fmt: dict):
    pg = await ctx.new_page()
    try:
        await pg.goto(f"https://{domaine}", wait_until="domcontentloaded", timeout=60_000)
        try:
            await pg.wait_for_load_state("networkidle", timeout=15_000)
        except Exception:
            pass
        # descendre puis remonter : les images et les animations « au défilement » se chargent
        for y in range(0, fmt["haut"] + 1, 400):
            await pg.evaluate(f"window.scrollTo(0, {y})")
            await pg.wait_for_timeout(250)
        await pg.evaluate("window.scrollTo(0, 0)")
        await pg.wait_for_timeout(2500)
        await pg.evaluate(MASQUER)
        await pg.wait_for_timeout(300)
        brut = await pg.screenshot(full_page=True)
        im = Image.open(io.BytesIO(brut)).convert("RGB")
        im = im.crop((0, 0, im.width, min(im.height, int(fmt["haut"] * im.width / fmt["vue"][0]))))
        cible_h = round(fmt["taille"][0] * im.height / im.width)
        im = im.resize((fmt["taille"][0], cible_h), Image.LANCZOS)
        im.save(DOSSIER / f"{domaine}-{fmt['suffixe']}.jpg", quality=68, optimize=True, progressive=True)
        print("ok", domaine, im.size)
    except Exception as e:
        print("ÉCHEC", domaine, str(e)[:120])
    finally:
        await pg.close()


async def main():
    args = sys.argv[1:]
    fmt = FORMATS[args.pop(0)] if args and args[0] in FORMATS else FORMATS["long"]
    DOSSIER.mkdir(exist_ok=True)
    async with async_playwright() as p:
        try:  # le vrai Chrome lit les vidéos H.264 (Chromium de test : un carré noir à la place)
            nav = await p.chromium.launch(channel="chrome")
        except Exception:
            nav = await p.chromium.launch()
        ctx = await nav.new_context(viewport={"width": fmt["vue"][0], "height": fmt["vue"][1]}, locale="fr-FR",
                                    is_mobile=fmt["mobile"], has_touch=fmt["mobile"], device_scale_factor=1,
                                    user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
                                                "Version/17.0 Mobile/15E148 Safari/604.1") if fmt["mobile"] else
                                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        sem = asyncio.Semaphore(5)

        async def un(d):
            async with sem:
                await capturer(ctx, d, fmt)
        await asyncio.gather(*(un(d) for d in (args or SITES)))
        await nav.close()


asyncio.run(main())
