"""Captures d'écran des sites en ligne (haut de page, 1280 × 800), réduites en JPEG pour les cartes du README.
Lancer avec un Python qui a Playwright, par exemple depuis SCRAPPING :  uv run python "<chemin>/outils/captures.py" [domaine ...]
Aucune bannière de cookies n'est acceptée : on attend, on capture ce que voit un visiteur."""
import asyncio
import sys
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

DOSSIER = Path(__file__).resolve().parent / "captures"
SITES = ["wiicode.org", "aemesn.com", "cnod-sn.com", "ssoophtalmo.com", "juanines.com", "afrikati.store", "wiicar-sn.com",
         "mla-consulting.org", "birdes.org", "faseya.com", "wiishoot.com", "jeli.africa", "yatouze.com"]


async def capturer(nav, domaine: str):
    pg = await nav.new_page()
    try:
        await pg.goto(f"https://{domaine}", wait_until="domcontentloaded", timeout=60_000)
        try:
            await pg.wait_for_load_state("networkidle", timeout=15_000)
        except Exception:
            pass
        await pg.wait_for_timeout(3500)  # animations d'entrée
        # Bannières de cookies masquées pour la photo, sans rien accepter ni refuser (aucun clic).
        await pg.evaluate("""() => {
          const re = /cookie|traceur|vie priv|consent|confidentialit/i;
          for (const el of document.querySelectorAll('body *')) {
            const s = getComputedStyle(el);
            if ((s.position === 'fixed' || s.position === 'sticky') && re.test(el.innerText || '') && el.innerText.length < 1500
                && !el.querySelector('nav, header')) el.style.setProperty('display', 'none', 'important');
          }
        }""")
        await pg.wait_for_timeout(300)
        brut = DOSSIER / f"{domaine}.png"
        await pg.screenshot(path=str(brut))
        Image.open(brut).convert("RGB").resize((800, 500), Image.LANCZOS).save(DOSSIER / f"{domaine}.jpg", quality=72, optimize=True)
        brut.unlink()
        print("ok", domaine)
    except Exception as e:
        print("ÉCHEC", domaine, str(e)[:120])
    finally:
        await pg.close()


async def main():
    DOSSIER.mkdir(exist_ok=True)
    async with async_playwright() as p:
        try:  # le vrai Chrome lit les vidéos H.264 (Chromium de test : un carré noir à la place)
            nav = await p.chromium.launch(channel="chrome")
        except Exception:
            nav = await p.chromium.launch()
        ctx = await nav.new_context(viewport={"width": 1280, "height": 800}, locale="fr-FR", user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        await asyncio.gather(*(capturer(ctx, d) for d in (sys.argv[1:] or SITES)))
        await nav.close()


asyncio.run(main())
