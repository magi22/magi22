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
        images = []
        for i in range(n):
            url = await pg.evaluate(f"rendre({i * DUREE / n})")
            grand = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA")
            images.append(grand.resize((W, H), Image.LANCZOS))
        await nav.close()
    if erreurs:
        print("erreurs de la page :", erreurs[:5])
    images[0].save(sortie, save_all=True, append_images=images[1:], duration=round(DUREE * 1000 / n), loop=0, quality=80, method=6)
    planche = Image.new("RGBA", (W * 2, H * 2), (200, 205, 214, 255))
    for k, j in enumerate((0, n // 4, n // 2, 3 * n // 4)):
        planche.alpha_composite(images[j], ((k % 2) * W, (k // 2) * H))
    planche.save(ICI / f"{nom}-planche.png")
    print(nom, n, "images ->", sortie.name, round(sortie.stat().st_size / 1024), "Ko")


asyncio.run(main())
