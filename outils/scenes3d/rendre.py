"""Rend une scène 3D (scene.html, Three.js) image par image dans Chromium, puis assemble une image animée WebP.
Boucle de 6 s ; rendu en double résolution puis réduit (bords nets). Usage :
  uv run python rendre.py <bureau|robot> [images=150] [sortie.webp]
Les textures (site-wiicode.jpg, boum-nuit.jpg) sont à côté de la page ; Three.js est recopié depuis wiicode-site."""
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
W, H, DUREE = 520, 416, 6.0


def preparer():
    """Copie le strict nécessaire de Three.js à côté de la page (modules chargés en file://)."""
    for rel in ("build/three.module.js", "build/three.core.js", "examples/jsm/geometries/RoundedBoxGeometry.js"):
        cible = ICI / "three" / rel
        if not cible.exists():
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(THREE / rel, cible)


def recadrage(sondes: list[Image.Image], marge: float = 0.05) -> tuple[int, int, int, int]:
    """Cadre fixe au plus près de la maquette (union des zones non transparentes de quelques images de la boucle : les
    ondes et les pages qui volent comptent), au format W:H, avec une petite marge : la scène remplit sa case sans être coupée."""
    boites = [s.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox() for s in sondes]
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
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 150
    sortie = Path(sys.argv[3]) if len(sys.argv) > 3 else ICI / f"{nom}-3d.webp"
    preparer()
    async with async_playwright() as p:
        nav = await p.chromium.launch(args=["--allow-file-access-from-files", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                            "--ignore-gpu-blocklist"])
        pg = await nav.new_page(viewport={"width": W, "height": H})
        erreurs = []
        pg.on("pageerror", lambda e: erreurs.append(str(e)))
        pg.on("console", lambda m: erreurs.append(m.text) if m.type == "error" else None)
        await pg.goto((ICI / "scene.html").as_uri() + f"?scene={nom}")
        await pg.wait_for_function("window.pret === true", timeout=120_000)
        async def image(t: float) -> Image.Image:
            url = await pg.evaluate(f"rendre({t})")
            return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA")
        cadre = recadrage([await image(k * DUREE / 8) for k in range(8)])
        images = [(await image(i * DUREE / n)).crop(cadre).resize((W, H), Image.LANCZOS) for i in range(n)]
        await nav.close()
    if erreurs:
        print("erreurs de la page :", erreurs[:5])
    images[0].save(sortie, save_all=True, append_images=images[1:], duration=round(DUREE * 1000 / n), loop=0, quality=74, method=4)
    planche = Image.new("RGBA", (W * 2, H * 2), (200, 205, 214, 255))
    for k, j in enumerate((0, n // 4, n // 2, 3 * n // 4)):
        planche.alpha_composite(images[j], ((k % 2) * W, (k // 2) * H))
    planche.save(ICI / f"{nom}-planche.png")
    print(nom, n, "images ->", sortie.name, round(sortie.stat().st_size / 1024), "Ko")


asyncio.run(main())
