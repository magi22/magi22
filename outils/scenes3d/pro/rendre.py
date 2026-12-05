"""Rend une scène de pro.html (Three.js, 3D réaliste) image par image dans Chromium, puis assemble une image AVIF animée.
Usage (depuis SCRAPPING) : uv run python rendre.py <appareils|mur|anatomie> [images par seconde=15 | apercu] [clair|sombre]
Écrit assets/<nom>.avif (animée : deux à trois fois plus légère qu'un WebP animé) et assets/<nom>.webp (image fixe de repli
pour les navigateurs sans AVIF). « apercu » ne rend que huit images, en planche, pour régler une scène vite.
La durée de la boucle vient de la page (window.duree) ; rendu en double résolution, recadré au plus près de la scène
(union de huit images de la boucle), puis réduit. Three.js est recopié depuis wiicode-site (hors git)."""
import asyncio
import base64
import io
import shutil
import sys
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ICI = Path(__file__).parent
THREE = Path(r"C:\Users\magip\Downloads\WIICODE\wiicode-site\output\wiicode\node_modules\three")
W, H = 520, 416          # taille du rendu (avant recadrage)
SORTIE = (440, 352)      # taille de l'image animée publiée
QUALITE = 60             # AVIF : au-delà, le poids grimpe sans gain visible à cette taille
ASSETS = ICI.parents[2] / "assets"


def preparer():
    for rel in ("build/three.module.js", "build/three.core.js", "examples/jsm/geometries/RoundedBoxGeometry.js",
                "examples/jsm/environments/RoomEnvironment.js"):
        cible = ICI / "three" / rel
        if not cible.exists():
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(THREE / rel, cible)


def recadrage(sondes: list[Image.Image], marge: float = 0.04) -> tuple[int, int, int, int]:
    boites = [s.getchannel("A").point(lambda a: 255 if a > 10 else 0).getbbox() for s in sondes]
    x0, y0 = min(b[0] for b in boites), min(b[1] for b in boites)
    x1, y1 = max(b[2] for b in boites), max(b[3] for b in boites)
    im = sondes[0]
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * (1 + 2 * marge), (y1 - y0) * (1 + 2 * marge)
    if w / h > W / H:
        h = w * H / W
    else:
        w = h * W / H
    w, h = min(w, im.width), min(h, im.height)
    x, y = min(max(0, cx - w / 2), im.width - w), min(max(0, cy - h / 2), im.height - h)
    return round(x), round(y), round(x + w), round(y + h)


async def main():
    nom = sys.argv[1]
    apercu = len(sys.argv) > 2 and sys.argv[2] == "apercu"
    ips = int(sys.argv[2]) if len(sys.argv) > 2 and not apercu else 15
    theme = sys.argv[3] if len(sys.argv) > 3 else None   # deux versions : clair / sombre (thèmes de GitHub)
    base = f"{nom}-{theme}" if theme else nom
    preparer()
    async with async_playwright() as p:
        nav = await p.chromium.launch(args=["--allow-file-access-from-files", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                            "--ignore-gpu-blocklist"])
        pg = await nav.new_page(viewport={"width": W, "height": H})
        erreurs = []
        pg.on("pageerror", lambda e: erreurs.append(str(e)))
        pg.on("console", lambda m: erreurs.append(m.text) if m.type == "error" else None)
        await pg.goto((ICI / "pro.html").as_uri() + f"?scene={nom}&theme={theme or ''}")
        await pg.wait_for_function("window.pret === true", timeout=180_000)
        duree = await pg.evaluate("window.duree")
        n = round(duree * ips)

        async def image(t: float) -> Image.Image:
            url = await pg.evaluate(f"rendre({t})")
            return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA")
        sondes = [await image(k * duree / 8) for k in range(8)]
        cadre = recadrage(sondes)
        affiche = await pg.evaluate("window.affiche ?? 0")   # moment de la boucle gardé comme image fixe
        images = [s.crop(cadre).resize(SORTIE, Image.LANCZOS) for s in sondes] if apercu else             [(await image(i * duree / n)).crop(cadre).resize(SORTIE, Image.LANCZOS) for i in range(n)]
        await nav.close()
    if erreurs:
        print("erreurs de la page :", erreurs[:5])
    sw, sh = SORTIE
    choix = range(8) if apercu else (0, n // 4, n // 2, 3 * n // 4)
    planche = Image.new("RGBA", (sw * 4 if apercu else sw * 2, sh * 2), (214, 219, 226, 255))
    for k, j in enumerate(choix):
        x, y = (k % (4 if apercu else 2)) * sw, (k // (4 if apercu else 2)) * sh
        if apercu:   # en haut sur le blanc de GitHub, en bas sur son thème sombre
            planche.paste((255, 255, 255, 255) if y == 0 else (13, 17, 23, 255), (x, y, x + sw, y + sh))
        planche.alpha_composite(images[j], (x, y))
    planche.save(ICI / f"{base}-planche.png")
    if apercu:
        print(base, "aperçu ->", f"{base}-planche.png")
        return
    avif = ASSETS / f"{base}.avif"
    images[0].save(avif, save_all=True, append_images=images[1:], duration=round(duree * 1000 / n), loop=0, quality=QUALITE, speed=6)
    images[round(affiche * n) % n].save(ASSETS / f"{base}.webp", quality=82, method=6)
    print(base, n, "images ->", avif.name, round(avif.stat().st_size / 1024), "Ko + image fixe", f"{base}.webp")


asyncio.run(main())
