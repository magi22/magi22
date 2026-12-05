"""Fabrique le CV GitHub de Phlorisse : images SVG animées (thème clair et sombre), README.md et deux aperçus locaux.

Lancer depuis la racine du dépôt :  python outils/fabriquer.py
Le README est généré : on modifie ce script (CONTENU plus bas), jamais le README à la main.
Identité propre à Phlorisse : ardoise et bleu brume (sa palette « tranquille » de Radar), Archivo élargie pour les titres,
Geist et Geist Mono pour le texte ; le CV se lit comme un projet ouvert dans un éditeur (un onglet de fichier par partie),
avec la règle 375 / 768 / 1440 px des tests de chaque livraison.
Vie (V5, 4 décembre 2026, « plus d'animation, comme un site web ») : tout bouge en CSS dans les SVG, seule animation
possible sur GitHub — aurores, téléphone qui navigue sur de vrais sites, rôles qui défilent, chiffres qui comptent,
onglets qui s'écrivent, règle qui glisse, une mini-animation par carte, pages qui défilent, frise qui se dessine.
Chaque animation a un état final lisible : avec « réduire les animations », la page reste complète et immobile.
V6 (4 décembre 2026) : couverture calme avec le portrait (seul le téléphone bouge), horloge et activité GitHub en direct
(direct/, servi par Vercel), badges, mur de logos, boutons de contact sur une ligne.
V7 (même soir) : le haut se lit comme une lettre (« Bonjour », À propos, En ce moment, devise) ; « Mon établi » pour le
mur de logos ; carte d'activité retirée pour l'instant. V8 : un avatar de Phlorisse dessiné en code (il cligne des yeux,
fait coucou, joue à Boum Party) remplace les gravures ; « En ce moment » parle de Radar, Scrapping et Boum Party.
V9 : à la place des avatars, deux chefs-d'œuvre du domaine public passés au numérique (outils/oeuvres/) : La Création
d'Adam, dont la main de Dieu devient pixels, et La Grande Vague, qui se change en données.
V10 : à la place des tableaux, deux scènes de développeur dessinées en code, dans l'esprit des images les plus utilisées
sur GitHub : le bureau (chat roux sur le clavier, post-it « ça marche sur ma machine ») et le robot qui travaille pendant
la pause (antenne radar, pages collectées dans un carton, téléphone de Boum Party sur un pouf).
V11 : ces deux scènes passent en 3D (Three.js, rendu image par image, WebP animés : outils/scenes3d/) ; section 04 Boum Party
(vraies captures, jamais les jeux réservés aux adultes) ; le chatbot Yas est sur Groq.
Polices sous licence OFL (outils/polices/, hors git) ; chaque SVG embarque seulement les lettres qu'il utilise.
Logos : outils/logos.json, copiés de simple-icons (CC0). Portrait : outils/portrait.jpg, tiré du CV de Phlorisse.
Captures : outils/captures.py (Playwright). Contenu tiré du CV de Phlorisse et de ses projets : rien d'inventé.
"""
import base64
import io
import json
import re
from html import escape
from pathlib import Path

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

RACINE = Path(__file__).resolve().parent.parent
ASSETS = RACINE / "assets"
POL = Path(__file__).resolve().parent / "polices"
CAPTURES = Path(__file__).resolve().parent / "captures"
BOUM = CAPTURES / "boum"  # vraies captures de Boum Party (dépôt privé magi22/boum-party)
DEKKEL_ECRANS = Path(r"C:\Users\magip\Downloads\PROJET WIICODE\DEKKEL\Dekkel\dekkel-apk\design\apercus-v2")
RAW = "https://raw.githubusercontent.com/magi22/magi22/main/assets/"
DIRECT = "https://cv-en-direct.vercel.app/api/"  # horloge et activité, servies en direct (dossier direct/)
LOGOS = json.loads((Path(__file__).resolve().parent / "logos.json").read_text(encoding="utf-8"))
PORTRAIT = Path(__file__).resolve().parent / "portrait.jpg"
V = "13"  # à augmenter après une modification des images : GitHub garde les anciennes en cache
W = 1000
NB = "\u00a0"

# ------------------------------------------------------------------ polices
FAM = {"titre": "T", "texte": "G", "fort": "GF", "mono": "M"}
SOURCES = {"titre": ("archivo.woff2", {"wght": 800, "wdth": 108}),
           "texte": ("geist.woff2", {"wght": 400}),
           "fort": ("geist.woff2", {"wght": 600}),
           "mono": ("geist-mono.woff2", {"wght": 500})}
POLICE, OCTETS = {}, {}
for _k, (_f, _axes) in SOURCES.items():
    _t = instancer.instantiateVariableFont(TTFont(POL / _f, recalcTimestamp=False), _axes)  # date figée : mêmes octets à chaque passage
    _b = io.BytesIO()
    _t.flavor = None
    _t.save(_b)
    OCTETS[_k] = _b.getvalue()
    POLICE[_k] = TTFont(io.BytesIO(OCTETS[_k]))
REPLI = {"titre": "'Arial Black',sans-serif", "texte": "Arial,sans-serif", "fort": "Arial,sans-serif", "mono": "Consolas,monospace"}
CLASSES = "".join(f".{k}{{font-family:{FAM[k]},{REPLI[k]}}}" for k in FAM)
CALME = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def fr(s: str) -> str:
    """Typographie française : apostrophe courbe (’) et espaces insécables (avant : ; ! ? » % et après «)."""
    s = re.sub(r"(?<=[A-Za-zÀ-ÿ])'(?=[A-Za-zÀ-ÿ])", "’", s)
    s = re.sub(r" ([:;!?»%])", NB + r"\1", s)
    return s.replace("« ", "«" + NB)


def largeur(txt: str, k: str, z: float, ls: float = 0) -> float:
    f = POLICE[k]
    cm, hm, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    esp = hm[cm[32]][0]
    return sum(hm[cm[ord(c)]][0] if ord(c) in cm else esp for c in txt) * z / upm + ls * len(txt)


def couper(txt: str, k: str, z: float, maxw: float) -> list[str]:
    lignes, cur = [], ""
    for m in fr(txt).split(" "):
        essai = f"{cur} {m}".strip()
        if cur and largeur(essai, k, z) > maxw:
            lignes.append(cur)
            cur = m
        else:
            cur = essai
    return lignes + ([cur] if cur else [])


def face(k: str, chars: set[str], traits=("kern", "liga", "calt")) -> str:
    f = TTFont(io.BytesIO(OCTETS[k]), recalcTimestamp=False)
    o = subset.Options()
    o.flavor = "woff2"
    o.layout_features = list(traits)
    s = subset.Subsetter(o)
    s.populate(text="".join(sorted(chars)) + " ")
    s.subset(f)
    b = io.BytesIO()
    f.flavor = "woff2"
    f.save(b)
    return f"@font-face{{font-family:{FAM[k]};src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}"


def kf(*etapes) -> str:
    """Images clés CSS : kf(("0%", "opacity:0"), ("50%", "opacity:1"))."""
    return "".join(f"{p}{{{c}}}" for p, c in etapes)


# ------------------------------------------------------------------ images
def jpeg(chemin: Path, largeur_px: int | None = None, qualite: int = 64) -> tuple[str, int, int]:
    """Image réencodée en JPEG (base64) ; renvoie aussi sa taille."""
    im = Image.open(chemin).convert("RGB")
    if largeur_px and im.width != largeur_px:
        im = im.resize((largeur_px, round(im.height * largeur_px / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=qualite, optimize=True, progressive=True)
    return base64.b64encode(b.getvalue()).decode(), im.width, im.height


def hauteur_utile(chemin: Path) -> int:
    """Hauteur réellement remplie d'une capture : on s'arrête au premier grand vide (une page qui charge ses blocs au
    défilement laisse des bandes unies), pour ne jamais faire défiler le visiteur dans du vide."""
    a = np.asarray(Image.open(chemin).convert("L"), dtype=np.float32)
    pleine = a.std(axis=1) > 6
    vide_max = round(a.shape[1] * 0.28)  # une bande unie plus haute que 28 % de la largeur = un trou de chargement
    vide = 0
    for y, ok in enumerate(pleine):
        vide = 0 if ok else vide + 1
        if vide > vide_max and y > a.shape[1] * 0.6:
            return y - vide + 1
    pleines = np.where(pleine)[0]
    return int(pleines[-1]) + 1 if len(pleines) else a.shape[0]


# ------------------------------------------------------------------ thèmes : ardoise et bleu brume
THEMES = {
    "light": dict(card="#F3F5F8", card2="#FFFFFF", line="#D8DEE6", ink="#151B24", ink2="#3D4859", mute="#5A6576",
                  acc="#2E5E9E", accbg="#E2EAF5", chip="#E8ECF1", dot="#C4CCD6", cadre="#151B24", lueur="#BFD2EE",
                  badge="#151B24", badgetxt="#FFFFFF", wiibar="#072328"),
    "dark": dict(card="#161A20", card2="#101317", line="#2B323C", ink="#E6EAEF", ink2="#B4BDC8", mute="#8F9AA7",
                 acc="#8EADD6", accbg="#1B293B", chip="#20262E", dot="#3A424D", cadre="#05070A", lueur="#2F4D78",
                 badge="#232A33", badgetxt="#E6EAEF", wiibar="#FFFFFF"),
}
for _t in THEMES.values():
    _t.update(orange="#FE7202", dek="#0038FC", blanc="#FFFFFF", wa="#25D366", tg="#229ED9", wiicyan="#0B9DBF")


class Doc:
    def __init__(self, h: float, theme: str, w: float = W):
        self.h, self.w, self.p, self.el, self.css, self.defs, self.n = h, w, THEMES[theme], [], "", [], 0
        self.theme, self.symboles = theme, {}
        self.chars = {k: set() for k in FAM}

    def c(self, nom):
        return self.p.get(nom, nom)

    def uid(self, prefixe: str) -> str:
        self.n += 1
        return f"{prefixe}{self.n}"

    def anim(self, etapes: str, duree: float, delai: float = 0.0, courbe: str = "ease-in-out", origine: str | None = None) -> str:
        """Crée une animation CSS infinie et renvoie sa classe."""
        k, a = self.uid("k"), self.uid("a")
        o = f"transform-box:fill-box;transform-origin:{origine};" if origine else ""
        self.css += f"@keyframes {k}{{{etapes}}}.{a}{{animation:{k} {duree}s {courbe} {delai:.2f}s infinite both;{o}}}"
        return a

    def t(self, x, y, txt, k="texte", z=16, c="ink", a="start", ls=0, cls="", extra=""):
        txt = fr(txt)
        self.chars[k].update(txt)
        attrs = f' text-anchor="{a}"' if a != "start" else ""
        attrs += f' letter-spacing="{ls}"' if ls else ""
        classe = f"{k} {cls}".strip()
        self.el.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{classe}" font-size="{z}" fill="{self.c(c)}"{attrs}{extra}>'
                       f'{escape(txt, quote=False)}</text>')

    def tspans(self, x, y, morceaux, z=16):
        """Texte en plusieurs couleurs : [(texte, police, couleur), …]."""
        parts = []
        for txt, k, c in morceaux:
            txt = fr(txt)
            self.chars[k].update(txt)
            parts.append(f'<tspan class="{k}" fill="{self.c(c)}">{escape(txt, quote=False)}</tspan>')
        self.el.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{z}">{"".join(parts)}</text>')

    def r(self, x, y, w, h, rx=0, fill="none", stroke=None, extra=""):
        s = f' stroke="{self.c(stroke)}"' if stroke else ""
        self.el.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{self.c(fill)}"{s}{extra}/>')

    def add(self, brut: str):
        self.el.append(brut)

    def svg(self, titre: str) -> str:
        polices = "".join(face(k, ch) for k, ch in self.chars.items() if ch)
        defs = f'<defs>{"".join(self.defs)}</defs>' if self.defs else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h:.0f}" viewBox="0 0 {self.w} {self.h:.0f}" '
                f'role="img" aria-label="{escape(titre)}"><title>{escape(titre)}</title>'
                f'<style>{polices}{CLASSES}{self.css}{CALME}</style>{defs}{"".join(self.el)}</svg>')


# ------------------------------------------------------------------ motifs communs
def points(d: Doc, x, y):
    for i in range(3):
        d.add(f'<circle cx="{x + i * 17}" cy="{y}" r="5" fill="{d.c("dot")}"/>')


def regle(d: Doc, y: float):
    """La règle des largeurs d'écran testées à chaque livraison ; un repère glisse de 375 à 768 puis 1440 px."""
    d.add(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{d.c("line")}" stroke-width="1"/>')
    for i in range(0, 1441, 40):
        x = min(i / 1440 * W, W - 0.5)
        d.add(f'<line x1="{x:.1f}" y1="{y}" x2="{x:.1f}" y2="{y + 6}" stroke="{d.c("line")}" stroke-width="1"/>')
    etapes = [("0%", .02), ("14%,30%", 375 / 1440), ("44%,60%", 768 / 1440), ("74%,92%", 1), ("100%", .02)]
    barre = d.anim(kf(*[(p, f"transform:scaleX({v:.3f})") for p, v in etapes]), 12, 0, "ease-in-out", "left")
    d.add(f'<rect x="0" y="{y - 1.5}" width="{W}" height="3" rx="1.5" fill="{d.c("acc")}" opacity=".85" class="{barre}"/>')
    curseur = d.anim(kf(*[(p, f"transform:translateX({max(6, min(W - 6, v * W)):.0f}px)") for p, v in etapes]), 12)
    d.add(f'<g class="{curseur}" transform="translate({W - 6} 0)"><circle cx="0" cy="{y}" r="5.5" fill="{d.c("card2")}" '
          f'stroke="{d.c("acc")}" stroke-width="2.5"/></g>')
    for v in (375, 768, 1440):
        x = min(v / 1440 * W, W - 1)
        d.add(f'<line x1="{x:.1f}" y1="{y - 6}" x2="{x:.1f}" y2="{y + 12}" stroke="{d.c("acc")}" stroke-width="2"/>')
        d.t(x - 8 if v == 1440 else x + 8, y - 7, f"{v} px", "mono", 11, "mute", a="end" if v == 1440 else "start")


def entete(d: Doc, y: float, num: str, fichier: str, titre: str, sous: str) -> float:
    """Un onglet de fichier qui s'écrit tout seul, le titre, puis la règle animée."""
    lab = f"{num}  {fichier}"
    lw = largeur(fr(lab), "mono", 13)
    tw = lw + 54
    d.add(f'<path d="M0 {y + 36} V{y + 8} Q0 {y} 8 {y} H{tw - 8} Q{tw} {y} {tw} {y + 8} V{y + 36}" fill="{d.c("card")}" stroke="{d.c("line")}"/>')
    d.add(f'<line x1="{tw}" y1="{y + 36}" x2="{W}" y2="{y + 36}" stroke="{d.c("line")}"/>')
    d.add(f'<rect x="1" y="{y + 34}" width="{tw - 2}" height="3" fill="{d.c("card")}"/>')
    d.add(f'<rect x="14" y="{y + 14}" width="9" height="9" rx="2" fill="{d.c("acc")}"/>')
    d.t(32, y + 23, lab, "mono", 13, "ink2")
    cache = d.anim(kf(("0%", "transform:scaleX(1)"), ("16%,100%", "transform:scaleX(0)")), 10, 0, f"steps({len(lab)},end)", "right")
    d.add(f'<rect x="31" y="{y + 9}" width="{lw + 3:.1f}" height="19" fill="{d.c("card")}" class="{cache}" transform="scale(0 1)"/>')
    clign = d.anim(kf(("0%,49%", "opacity:1"), ("50%,100%", "opacity:0")), 1.1, 0, "steps(1,end)")
    d.add(f'<rect x="{34 + lw:.1f}" y="{y + 11}" width="2" height="15" fill="{d.c("acc")}" class="{clign}"/>')
    d.t(0, y + 90, titre, "titre", 38, "ink")
    d.t(0, y + 122, sous, "texte", 18, "mute")
    regle(d, y + 150)
    return y + 174


def puce(d: Doc, x, y, txt, k="mono", z=13, fond="chip", c="ink2", h=30, pad=13, bord=None, ico=None) -> float:
    """Une pastille ; avec ico, le logo de la marque avant le texte."""
    dec = 22 if ico else 0
    w = largeur(fr(txt), k, z) + 2 * pad + dec
    d.r(x, y, w, h, rx=h / 2 if bord is None else 8, fill=fond, stroke=bord)
    if ico:
        logo(d, ico, x + pad - 3, y + (h - 16) / 2, 16)
    d.t(x + pad + dec, y + h / 2 + z * 0.36, txt, k, z, c)
    return w


def paragraphe(d: Doc, x, y, txt, k="texte", z=16, c="ink2", maxw=400, lh=23) -> float:
    lignes = couper(txt, k, z, maxw)
    for i, ligne in enumerate(lignes):
        d.t(x, y + i * lh, ligne, k, z, c)
    return y + len(lignes) * lh


def nombre_roulant(d: Doc, x, y, txt, z, couleur, delai):
    """Un chiffre qui compte : chaque chiffre défile de 0 à sa valeur, puis reste affiché. Sans animation : la valeur."""
    pas = z * 1.1
    cx = x
    for ch in fr(txt):
        w = largeur(ch, "titre", z)
        if ch.isdigit():
            fin = (10 + int(ch)) * pas
            cid = d.uid("cd")
            d.defs.append(f'<clipPath id="{cid}"><rect x="{cx - 3:.1f}" y="{y - z * 0.9:.1f}" width="{w + 6:.1f}" height="{z * 1.12:.1f}"/></clipPath>')
            a = d.anim(kf(("0%", "transform:translateY(0)"), ("12%,100%", f"transform:translateY(-{fin:.1f}px)")), 16, delai,
                       "cubic-bezier(.2,.75,.2,1)")
            d.chars["titre"].update("0123456789")
            lignes = "".join(f'<text x="{cx + w / 2:.1f}" y="{y + j * pas:.1f}" class="titre" font-size="{z}" fill="{d.c(couleur)}" '
                             f'text-anchor="middle">{j % 10}</text>' for j in range(20))
            d.add(f'<g clip-path="url(#{cid})"><g class="{a}" transform="translate(0 -{fin:.1f})">{lignes}</g></g>')
            delai += 0.12
        else:
            d.t(cx, y, ch, "titre", z, couleur)
        cx += w


def flotte(d: Doc, duree=6.0, delai=0.0, ampl=6) -> str:
    return d.anim(kf(("0%,100%", "transform:translateY(0)"), ("50%", f"transform:translateY(-{ampl}px)")), duree, delai)


# ------------------------------------------------------------------ logos (simple-icons, CC0) et pictogrammes maison (boîte 24 × 24)
PICTOS = {
    # LinkedIn n'est plus dans simple-icons : le carré et le « in », redessinés
    "linkedin": ('<rect width="24" height="24" rx="4.5" fill="{fond}"/><circle cx="6.9" cy="6.7" r="1.9" fill="{trait}"/>'
                 '<rect x="5.3" y="9.4" width="3.2" height="9.6" rx=".5" fill="{trait}"/><rect x="10.3" y="9.4" width="3" height="9.6" rx=".5" '
                 'fill="{trait}"/><path d="M13.3 13.4c0-2.3 1.2-4.2 3.5-4.2 2.4 0 3.3 1.6 3.3 4.2V19h-3.1v-5.1c0-1.3-.4-2-1.4-2-1.1 0-1.6.8-1.6 '
                 '2.1z" fill="{trait}"/>'),
    "diplome": ('<path d="M12 3.5 1.5 8.6 12 13.7l10.5-5.1z" fill="{trait}"/><path d="M5.6 11.3v4.6c0 1.9 2.9 3.6 6.4 3.6s6.4-1.7 '
                '6.4-3.6v-4.6L12 14.4z" fill="{trait}"/><path d="M21.2 9.4v5.4" stroke="{trait}" stroke-width="1.4" stroke-linecap="round"/>'),
    "lieu": ('<path fill-rule="evenodd" d="M12 2.2c-3.9 0-7 3-7 6.9 0 5 7 12.7 7 12.7s7-7.7 7-12.7c0-3.9-3.1-6.9-7-6.9zm0 9.5a2.6 2.6 0 1 1 '
             '0-5.2 2.6 2.6 0 0 1 0 5.2z" fill="{trait}"/>'),
}
# Le sigle Wiicode : géométrie de src/app/icon.svg du site (barres foncées et barres cyan)
SIGLE = [("f", 13.08, 10.66, 134.82), ("f", 177.41, 10.66, 210.66), ("c", 13.08, 80.8, 374.99), ("f", 13.08, 150.94, 210.66),
         ("c", 253.26, 150.94, 134.82), ("c", 13.08, 221.7, 65.12), ("f", 106.34, 221.7, 281.73)]


def luminance(hexa: str) -> float:
    r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def logo(d: Doc, nom: str, x: float, y: float, taille: float = 24, couleur: str | None = None, fond: str | None = None):
    """Un logo dans une boîte carrée : marque (couleur de la marque, éclaircie en thème sombre si elle est trop foncée),
    pictogramme maison ou sigle Wiicode. couleur force la teinte du dessin, fond celle du carré LinkedIn.
    Chaque logo est dessiné une fois par image (symbole), puis réutilisé."""
    cle = (nom, couleur, fond)
    if cle in d.symboles:
        d.add(f'<use href="#{d.symboles[cle]}" x="{x:.1f}" y="{y:.1f}" width="{taille}" height="{taille}"/>')
        return
    if nom == "wiicode":
        corps = "".join(f'<rect x="{bx}" y="{by}" width="{bw}" height="40.35" fill="{couleur or d.c("wiibar") if c == "f" else d.c("wiicyan")}"/>'
                        for c, bx, by, bw in SIGLE)
        corps = f'<g transform="scale({24 / 375:.5f}) translate(-13.08 51.15)">{corps}</g>'
    elif nom in PICTOS:
        corps = PICTOS[nom].format(trait=couleur or d.c("ink"), fond=fond or "#0A66C2")
    else:
        teinte = couleur or LOGOS[nom]["hex"]
        if couleur is None and d.theme == "dark" and luminance(teinte) < .12:
            teinte = d.c("ink")
        sous = '<rect x="1" y="1" width="22" height="22" fill="#000"/>' if nom == "javascript" and couleur is None else ""  # lettres noires
        corps = f'{sous}<path d="{LOGOS[nom]["d"]}" fill="{teinte}"/>'
    d.symboles[cle] = d.uid("lg")
    d.defs.append(f'<symbol id="{d.symboles[cle]}" viewBox="0 0 24 24">{corps}</symbol>')
    logo(d, nom, x, y, taille, couleur, fond)


# ------------------------------------------------------------------ mini-animations des cartes (boîte 130 × 78)
def illus(d: Doc, nom: str, x: float, y: float):
    if nom.startswith("photo:"):  # une vraie capture de l'appli, recadrée, avec un lent mouvement de caméra
        b64, _, _ = jpeg(CAPTURES / "projets" / f"{nom[6:]}.jpg", 320, 80)
        cid = d.uid("ph")
        d.defs.append(f'<clipPath id="{cid}"><rect x="{x:.1f}" y="{y:.1f}" width="130" height="78" rx="10"/></clipPath>')
        pan = d.anim(kf(("0%,100%", "transform:translate(0px,0px) scale(1)"), ("50%", "transform:translate(-7px,-4px) scale(1.07)")), 14)
        d.add(f'<g clip-path="url(#{cid})"><rect x="{x:.1f}" y="{y:.1f}" width="130" height="78" fill="{d.c("card2")}"/>'
              f'<image href="data:image/jpeg;base64,{b64}" x="{x:.1f}" y="{y:.1f}" width="130" height="78" preserveAspectRatio="xMidYMid slice" '
              f'class="{pan}" style="transform-origin:{x + 65:.0f}px {y + 39:.0f}px"/></g>'
              f'<rect x="{x:.1f}" y="{y:.1f}" width="130" height="78" rx="10" fill="none" stroke="{d.c("line")}"/>')
        return
    A, AB, L, C2, I2 = d.c("acc"), d.c("accbg"), d.c("line"), d.c("card2"), d.c("ink2")
    d.add(f'<g transform="translate({x:.1f} {y:.1f})">')
    d.add(f'<rect x="0" y="0" width="130" height="78" rx="10" fill="{C2}" stroke="{L}"/>')
    if nom == "site":  # une page qui se monte
        d.add(f'<circle cx="10" cy="9" r="2.4" fill="{L}"/><circle cx="18" cy="9" r="2.4" fill="{L}"/><circle cx="26" cy="9" r="2.4" fill="{L}"/>'
              f'<line x1="0" y1="17" x2="130" y2="17" stroke="{L}"/>')
        for i, (bx, by, bw, bh, col) in enumerate([(10, 24, 70, 8, d.c("ink")), (10, 37, 50, 5, I2), (10, 47, 34, 10, A), (86, 24, 34, 33, AB),
                                                   (10, 63, 110, 7, d.c("chip"))]):
            a = d.anim(kf(("0%", "opacity:0;transform:translateY(6px)"), (f"{8 + i * 8}%,85%", "opacity:1;transform:translateY(0)"),
                          ("95%,100%", "opacity:0")), 7)
            d.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="2.5" fill="{col}" class="{a}"/>')
    elif nom == "boutique":  # un article tombe dans le panier
        d.add(f'<path d="M30 26 h10 l8 30 h40 l8 -22 H46" fill="none" stroke="{I2}" stroke-width="3" stroke-linejoin="round"/>'
              f'<circle cx="54" cy="64" r="4" fill="{I2}"/><circle cx="82" cy="64" r="4" fill="{I2}"/>')
        a = d.anim(kf(("0%,15%", "transform:translateY(-34px);opacity:0"), ("40%,80%", "transform:translateY(0);opacity:1"),
                      ("95%,100%", "transform:translateY(0);opacity:0")), 4)
        d.add(f'<rect x="58" y="34" width="20" height="16" rx="3" fill="{A}" class="{a}"/>')
        b = d.anim(kf(("0%,40%", "transform:scale(0)"), ("50%", "transform:scale(1.25)"), ("58%,85%", "transform:scale(1)"),
                      ("95%,100%", "transform:scale(0)")), 4, 0, "ease-out", "center")
        d.add(f'<g class="{b}"><circle cx="100" cy="24" r="9" fill="{d.c("orange")}"/>'
              f'<text x="100" y="28" text-anchor="middle" font-size="11" class="fort" fill="#fff">1</text></g>')
        d.chars["fort"].add("1")
    elif nom == "seo":  # un résultat monte en première position
        d.add(f'<rect x="10" y="9" width="110" height="14" rx="7" fill="{d.c("chip")}"/><circle cx="20" cy="16" r="3.5" fill="none" '
              f'stroke="{I2}" stroke-width="1.6"/>')
        for i, yy in enumerate((30, 44, 58)):
            d.add(f'<rect x="10" y="{yy}" width="{100 - i * 14}" height="9" rx="3" fill="{d.c("chip")}"/>')
        a = d.anim(kf(("0%,20%", "transform:translateY(28px)"), ("45%,85%", "transform:translateY(0)"), ("100%", "transform:translateY(28px)")),
                   5)
        d.add(f'<g class="{a}"><rect x="10" y="30" width="110" height="9" rx="3" fill="{A}"/>'
              f'<text x="124" y="38" text-anchor="end" font-size="8" class="mono" fill="{C2}">#1</text></g>')
        d.chars["mono"].update("#1")
    elif nom in ("data", "barres"):  # des barres qui poussent et une courbe qui se trace
        for i in range(7):
            hh = [22, 34, 28, 44, 38, 52, 60][i]
            a = d.anim(kf(("0%", "transform:scaleY(.05)"), (f"{10 + i * 5}%,85%", "transform:scaleY(1)"), ("100%", "transform:scaleY(.05)")),
                       6, 0, "ease-out", "bottom")
            d.add(f'<rect x="{12 + i * 16}" y="{70 - hh}" width="10" height="{hh}" rx="2" fill="{A if i == 6 else AB}" class="{a}"/>')
        if nom == "data":
            ln = d.anim(kf(("0%", "stroke-dashoffset:170"), ("45%,85%", "stroke-dashoffset:0"), ("100%", "stroke-dashoffset:170")), 6)
            d.add(f'<polyline points="14,52 30,44 46,48 62,32 78,36 94,22 112,14" fill="none" stroke="{d.c("orange")}" stroke-width="2.5" '
                  f'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="170" class="{ln}"/>')
    elif nom == "collecte":  # des données voyagent des sites vers un tableau
        for i, yy in enumerate((18, 39, 60)):
            d.add(f'<circle cx="18" cy="{yy}" r="7" fill="{AB}" stroke="{A}"/><line x1="25" y1="{yy}" x2="86" y2="39" stroke="{L}" stroke-dasharray="3 3"/>')
            a = d.anim(kf(("0%", "transform:translate(0,0);opacity:0"), ("10%", "opacity:1"), ("70%", f"transform:translate(60px,{39 - yy}px);opacity:1"),
                          ("75%,100%", f"transform:translate(60px,{39 - yy}px);opacity:0")), 3, i * 0.6)
            d.add(f'<circle cx="26" cy="{yy}" r="3" fill="{A}" class="{a}"/>')
        d.add(f'<rect x="88" y="20" width="32" height="38" rx="4" fill="{C2}" stroke="{I2}"/><line x1="88" y1="30" x2="120" y2="30" stroke="{L}"/>'
              f'<line x1="88" y1="39" x2="120" y2="39" stroke="{L}"/><line x1="88" y1="48" x2="120" y2="48" stroke="{L}"/><line x1="102" y1="20" x2="102" y2="58" stroke="{L}"/>')
    elif nom == "formation":  # des points de cours cochés un à un
        for i, yy in enumerate((20, 39, 58)):
            d.add(f'<rect x="38" y="{yy - 4}" width="{76 - i * 12}" height="8" rx="3" fill="{d.c("chip")}"/>'
                  f'<rect x="14" y="{yy - 8}" width="16" height="16" rx="4" fill="none" stroke="{L}" stroke-width="2"/>')
            a = d.anim(kf(("0%", "stroke-dashoffset:24"), (f"{15 + i * 20}%,85%", "stroke-dashoffset:0"), ("100%", "stroke-dashoffset:24")), 6)
            d.add(f'<path d="M17 {yy} l4 4 l7 -8" fill="none" stroke="{A}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" '
                  f'stroke-dasharray="24" class="{a}"/>')
    elif nom == "roc":  # une courbe de prédiction se trace
        d.add(f'<path d="M14 66 H118 M14 66 V10" stroke="{L}" stroke-width="1.5" fill="none"/>'
              f'<line x1="14" y1="66" x2="118" y2="10" stroke="{L}" stroke-dasharray="3 3"/>')
        a = d.anim(kf(("0%", "stroke-dashoffset:190"), ("50%,85%", "stroke-dashoffset:0"), ("100%", "stroke-dashoffset:190")), 6)
        d.add(f'<path d="M14 66 C20 22, 44 14, 118 10" fill="none" stroke="{A}" stroke-width="3" stroke-linecap="round" stroke-dasharray="190" class="{a}"/>')
    elif nom == "batterie":  # l'état de santé d'une batterie baisse
        d.add(f'<rect x="16" y="22" width="78" height="34" rx="6" fill="none" stroke="{I2}" stroke-width="2.5"/>'
              f'<rect x="95" y="32" width="6" height="14" rx="2" fill="{I2}"/>')
        a = d.anim(kf(("0%,10%", "transform:scaleX(1)"), ("70%,90%", "transform:scaleX(.38)"), ("100%", "transform:scaleX(1)")), 6, 0, "ease-in-out", "left")
        d.add(f'<rect x="21" y="27" width="68" height="24" rx="3" fill="{A}" class="{a}"/>')
        b = d.anim(kf(("0%,60%", "opacity:0"), ("70%,90%", "opacity:1"), ("100%", "opacity:0")), 6)
        d.add(f'<rect x="21" y="27" width="26" height="24" rx="3" fill="{d.c("orange")}" class="{b}"/>')
    elif nom == "kpi":  # deux indicateurs et un anneau qui tourne
        d.add(f'<rect x="10" y="12" width="52" height="24" rx="5" fill="{d.c("chip")}"/><rect x="10" y="42" width="52" height="24" rx="5" fill="{d.c("chip")}"/>')
        for i, yy in enumerate((20, 50)):
            a = d.anim(kf(("0%", "transform:scaleX(.2)"), ("40%,85%", "transform:scaleX(1)"), ("100%", "transform:scaleX(.2)")), 5, i * .4, "ease-out", "left")
            d.add(f'<rect x="16" y="{yy}" width="{34 - i * 8}" height="7" rx="3" fill="{A}" class="{a}"/>')
        d.add(f'<circle cx="96" cy="39" r="20" fill="none" stroke="{AB}" stroke-width="8"/>')
        r = d.anim(kf(("0%", "transform:rotate(0)"), ("100%", "transform:rotate(360deg)")), 6, 0, "linear", "center")
        d.add(f'<circle cx="96" cy="39" r="20" fill="none" stroke="{A}" stroke-width="8" stroke-dasharray="80 46" stroke-linecap="round" class="{r}"/>')
    elif nom in ("chat", "bulles"):  # une conversation s'écrit
        bulles = [(10, 10, 66, AB), (54, 30, 66, A), (10, 50, 48, AB)]
        for i, (bx, by, bw, col) in enumerate(bulles):
            a = d.anim(kf(("0%", "opacity:0;transform:translateY(5px)"), (f"{8 + i * 22}%,86%", "opacity:1;transform:translateY(0)"),
                          ("96%,100%", "opacity:0")), 6)
            d.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="16" rx="8" fill="{col}" class="{a}"/>')
        for j in range(3):
            a = d.anim(kf(("0%,60%,100%", "transform:translateY(0)"), ("30%", "transform:translateY(-3px)")), 1, j * .15)
            d.add(f'<circle cx="{70 + j * 8}" cy="58" r="2.6" fill="{I2}" class="{a}"/>')
        if nom == "bulles":
            for j, col in enumerate((d.c("wa"), d.c("tg"), A)):
                d.add(f'<circle cx="{102 + j * 9}" cy="66" r="3.5" fill="{col}"/>')
    elif nom == "carte":  # des épingles tombent sur une carte
        d.add(f'<rect x="8" y="8" width="114" height="62" rx="6" fill="{d.c("chip")}"/>')
        for k_ in range(1, 4):
            d.add(f'<line x1="8" y1="{8 + k_ * 15.5}" x2="122" y2="{8 + k_ * 15.5}" stroke="{L}"/><line x1="{8 + k_ * 28.5}" y1="8" x2="{8 + k_ * 28.5}" y2="70" stroke="{L}"/>')
        for i, (px_, py_) in enumerate([(30, 40), (58, 26), (84, 50), (104, 30)]):
            a = d.anim(kf(("0%", "transform:translateY(-30px);opacity:0"), (f"{6 + i * 12}%", "opacity:1"), (f"{12 + i * 12}%,86%", "transform:translateY(0);opacity:1"),
                          ("96%,100%", "opacity:0")), 6, 0, "cubic-bezier(.3,1.6,.5,1)")
            d.add(f'<path d="M{px_} {py_} c-6 -8 -6 -14 0 -14 c6 0 6 6 0 14z" fill="{A if i % 2 else d.c("orange")}" class="{a}"/>')
    elif nom == "radar":  # le radar balaie et repère des offres
        for r_ in (12, 22, 32):
            d.add(f'<circle cx="65" cy="39" r="{r_}" fill="none" stroke="{L}"/>')
        a = d.anim(kf(("0%", "transform:rotate(0)"), ("100%", "transform:rotate(360deg)")), 3, 0, "linear")  # centre fixé ci-dessous
        d.add(f'<g class="{a}" style="transform-origin:65px 39px"><path d="M65 39 L97 39 A32 32 0 0 0 87.6 16.4 Z" fill="{A}" opacity=".35"/>'
              f'<line x1="65" y1="39" x2="97" y2="39" stroke="{A}" stroke-width="2"/></g>')
        for i, (bx, by) in enumerate([(80, 26), (52, 50), (88, 52)]):
            b = d.anim(kf(("0%,100%", "opacity:.2"), ("50%", "opacity:1")), 3, i * .9)
            d.add(f'<circle cx="{bx}" cy="{by}" r="3.5" fill="{d.c("orange")}" class="{b}"/>')
    elif nom == "crawler":  # un robot lit des pages et remplit un tableau
        for i in range(3):
            d.add(f'<rect x="10" y="{10 + i * 21}" width="34" height="16" rx="3" fill="{d.c("chip")}" stroke="{L}"/>')
            a = d.anim(kf(("0%", "transform:translateX(0);opacity:0"), ("15%", "opacity:1"), ("70%", "transform:translateX(56px);opacity:1"),
                          ("80%,100%", "transform:translateX(56px);opacity:0")), 2.4, i * .5)
            d.add(f'<rect x="46" y="{15 + i * 21}" width="10" height="6" rx="2" fill="{A}" class="{a}"/>')
        d.add(f'<rect x="104" y="10" width="18" height="58" rx="3" fill="{C2}" stroke="{I2}"/>')
        for j in range(4):
            d.add(f'<line x1="104" y1="{22 + j * 11}" x2="122" y2="{22 + j * 11}" stroke="{L}"/>')
    elif nom == "blocs":  # des briques s'empilent en site
        for i, (bx, by, bw) in enumerate([(20, 52, 90), (20, 34, 56), (80, 34, 30), (20, 16, 90)]):
            a = d.anim(kf(("0%", "transform:translateY(-20px);opacity:0"), (f"{10 + i * 15}%,85%", "transform:translateY(0);opacity:1"),
                          ("95%,100%", "opacity:0")), 6, 0, "cubic-bezier(.3,1.4,.5,1)")
            d.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="14" rx="3" fill="{A if i == 3 else AB}" stroke="{A}" class="{a}"/>')
    elif nom == "kanban":  # une fiche passe de prospect à client
        for i in range(3):
            d.add(f'<rect x="{8 + i * 40}" y="8" width="34" height="62" rx="4" fill="{d.c("chip")}"/>')
        a = d.anim(kf(("0%,20%", "transform:translateX(0)"), ("40%,55%", "transform:translateX(40px)"), ("75%,92%", "transform:translateX(80px)"),
                      ("100%", "transform:translateX(0)")), 6)
        d.add(f'<rect x="12" y="16" width="26" height="14" rx="3" fill="{A}" class="{a}"/>'
              f'<rect x="12" y="36" width="26" height="10" rx="3" fill="{C2}"/><rect x="92" y="16" width="26" height="10" rx="3" fill="{C2}"/>')
    elif nom == "mail":  # un e-mail part et arrive
        a = d.anim(kf(("0%", "transform:translateX(-10px);opacity:0"), ("15%", "opacity:1"), ("60%", "transform:translateX(56px);opacity:1"),
                      ("70%,100%", "transform:translateX(56px);opacity:0")), 3.5)
        d.add(f'<g class="{a}"><rect x="14" y="26" width="34" height="24" rx="3" fill="{C2}" stroke="{A}" stroke-width="2"/>'
              f'<path d="M14 26 l17 13 l17 -13" fill="none" stroke="{A}" stroke-width="2"/></g>')
        b = d.anim(kf(("0%,62%", "transform:scale(0)"), ("70%,92%", "transform:scale(1)"), ("100%", "transform:scale(0)")), 3.5, 0, "ease-out", "center")
        d.add(f'<g class="{b}"><circle cx="102" cy="38" r="13" fill="{A}"/><path d="M96 38 l4 4 l8 -8" fill="none" stroke="#fff" '
              f'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>')
    elif nom == "bombe":  # Tic Tac Boum : la mèche brûle, la bombe tremble
        s = d.anim(kf(("0%,100%", "transform:rotate(-4deg)"), ("50%", "transform:rotate(4deg)")), .35, 0, "ease-in-out", "center")
        d.add(f'<g class="{s}"><circle cx="58" cy="46" r="20" fill="{d.c("ink")}"/><rect x="52" y="22" width="12" height="7" rx="2" fill="{d.c("ink")}"/>'
              f'<path d="M58 22 q6 -12 18 -10" fill="none" stroke="{I2}" stroke-width="2.5"/></g>')
        e = d.anim(kf(("0%,100%", "transform:scale(.6);opacity:.6"), ("50%", "transform:scale(1.3);opacity:1")), .5, 0, "ease-in-out", "center")
        d.add(f'<circle cx="77" cy="12" r="5" fill="{d.c("orange")}" class="{e}"/>')
        d.add(f'<circle cx="104" cy="46" r="15" fill="none" stroke="{AB}" stroke-width="5"/>')
        m = d.anim(kf(("0%", "stroke-dashoffset:0"), ("100%", "stroke-dashoffset:94")), 4, 0, "linear")
        d.add(f'<circle cx="104" cy="46" r="15" fill="none" stroke="{A}" stroke-width="5" stroke-dasharray="94" class="{m}" '
              f'transform="rotate(-90 104 46)"/>')
    elif nom == "code":  # ce CV : du code qui s'écrit
        d.t(12, 30, "</>", "mono", 18, "acc")
        for i, (lx, lw_) in enumerate([(14, 70), (24, 84), (24, 56), (14, 40)]):
            a = d.anim(kf(("0%", "transform:scaleX(0)"), (f"{8 + i * 14}%,85%", "transform:scaleX(1)"), ("100%", "transform:scaleX(0)")), 6, 0,
                       "ease-out", "left")
            d.add(f'<rect x="{lx + 40}" y="{14 + i * 15}" width="{lw_ - 20}" height="7" rx="3" fill="{AB if i % 2 else A}" class="{a}"/>')
    d.add("</g>")


# ------------------------------------------------------------------ contenu (FR d'abord, EN dans les blocs dépliants)
NOM = ("Mario-Giovani", "ADUAYI-AKUE")
CONTENU = {
    "banniere": {
        "kicker": "PHLORISSE · DAKAR, SÉNÉGAL",
        "metier": "Développeur Front-End & Data Analyst",
        "poste": "Chef de projet digital chez Wiicode · formateur web",
        "pastilles": ["30+ SITES LIVRÉS", "16 JUNIORS ENCADRÉS", "MASTER BIG DATA"],
        "phrase": "Des sites rapides, bien référencés, et des données qui aident à décider ; et j'apprends aux autres à les construire.",
        "etapes": ["MAQUETTE", "CODE", "TESTS 375 · 768 · 1440", "SEO & IA", "EN LIGNE"],
        "alt": ("Mario-Giovani ADUAYI-AKUE, dit Phlorisse : développeur Front-End et Data Analyst, formateur, chef de projet digital "
                "chez Wiicode, à Dakar (Sénégal)."),
    },
    # Les sites que le téléphone de la bannière fait défiler (captures mobiles).
    "telephone": ["wiicode.org", "dekkel-site.vercel.app", "jelifrance.com", "cliniqmax.com", "firoisport.com", "leplatdujour.ch"],
    # Badges sous la couverture : (étiquette, valeur, couleur de la marque, logo, lien ou None)
    "badges": [
        ("MASTER", "Big Data & Data Stratégie", "#2E5E9E", "diplome", None),
        ("WIICODE", "Chef de projet digital", "#072328", "wiicode", "https://wiicode.org"),
        ("DAKAR", "Sénégal · GMT", "#00853F", "lieu", None),
        ("LINKEDIN", "/in/phlorisse", "#0A66C2", "linkedin", "https://www.linkedin.com/in/phlorisse"),
        ("E-MAIL", "Écrire", "#C5221F", "gmail", "mailto:magiphlorisse@gmail.com"),
        ("WHATSAPP", "+221 78 542 17 33", "#128C7E", "whatsapp", "https://wa.me/221785421733"),
    ],
    # Le mur de logos : les outils de tous les jours (slugs de outils/logos.json)
    "pile": ["nextdotjs", "react", "typescript", "javascript", "tailwindcss", "html5", "css", "gsap", "threedotjs", "nodedotjs", "php",
             "laravel", "wordpress", "woocommerce", "elementor", "prestashop", "mysql", "supabase", "sqlite", "python", "streamlit",
             "langchain", "flutter", "android", "figma", "webflow", "framer", "notion", "make", "zapier", "git", "githubactions", "vercel",
             "docker", "claude", "googlegemini"],
    # « À propos », à côté de la première gravure : le nom, les métiers et la ville en texte, c'est ce que Google et les IA lisent.
    "apropos": [
        "Je m'appelle **Mario-Giovani ADUAYI-AKUE** ; pour tout le monde, c'est Phlorisse. Développeur Front-End et Data Analyst, "
        "je travaille depuis Dakar, au Sénégal, pour des clients d'ici et d'ailleurs.",
        "Je viens aussi de l'image : designer et community manager, j'ai appris à faire passer un message en un visuel, puis à le "
        "faire circuler.",
        "Aujourd'hui, je tiens toute la chaîne : je dessine l'interface, je la code pour qu'elle s'ouvre vite sur un téléphone, je la "
        "fais trouver sur Google, en annonces et dans les réponses des IA, puis je lis les chiffres pour garder ce qui marche.",
        "Chez Wiicode, je suis chef de projet digital : je pilote les projets et je fais grandir les plus jeunes. À côté, je forme "
        "étudiants et professionnels au web et au no-code.",
    ],
    # La ligne qui s'écrit seule sous « Bonjour » : des faits du CV, à la première personne
    "frappe": ["Je construis des sites rapides et bien référencés.", "J'analyse des données qui aident à décider.",
               "Je pilote des projets web de bout en bout.", "Je forme au web et au no-code.", "J'automatise ce qui m'ennuie."],
    # « En ce moment », à côté de l'avatar qui joue : (nom, lien ou None, texte, texte anglais). Dépôts privés : pas de lien.
    "maintenant": [
        ("Radar", None, "mon tableau de bord de veille : chaque matin, il collecte les missions et les appels d'offres, les note "
         "sur 100, suit mes réponses et prépare dossiers et devis.",
         "my watch dashboard: every morning it collects missions and tenders, scores them out of 100, tracks my answers and "
         "drafts files and quotes."),
        ("Scrapping", None, "mon moteur de collecte : il lit n'importe quel site et liste les structures d'un secteur dans un pays "
         "(contacts, audit du site, captures), puis livre des rapports Excel et PDF.",
         "my data collection engine: it reads any website and lists the organisations of a sector in a country (contacts, site "
         "audit, screenshots), then delivers Excel and PDF reports."),
        ("Boum Party", None, "mon jeu mobile (Flutter, version 3) : dix-huit jeux de soirée de 2 à 20 joueurs, sur une tablette qu'on "
         "se passe ou chacun sur son téléphone, en Wi-Fi sans internet ; de La Mèche (un mot avant que la bombe explose) aux "
         "loups-garous de Pleine Lune.",
         "my mobile game (Flutter, version 3): eighteen party games for 2 to 20 players, on one tablet passed around or on everyone's "
         "phone over local Wi-Fi with no internet; from La Mèche (say a word before the bomb goes off) to Pleine Lune's werewolves."),
    ],
    "devise": ("Un site n'est fini que lorsqu'il charge vite sur un téléphone à Dakar, qu'on le trouve sur Google et qu'il fait gagner "
               "du temps à celui qui l'a commandé."),
    "devise_en": "A website is only finished when it loads fast on a phone in Dakar, people find it on Google, and it saves time for whoever ordered it.",
    "intro_en": ("I'm Mario-Giovani ADUAYI-AKUE, though everyone calls me Phlorisse: a Front-End developer and Data Analyst "
                 "working from Dakar, Senegal, for clients at home and abroad. I also come from design: as a designer and community "
                 "manager, I learned to land a message in a single visual, then make it travel. Today I run the whole chain. I design "
                 "the interface, build it to open fast on a phone, get it found on Google, through ads and in AI answers, then read "
                 "the numbers to keep what works. At Wiicode I'm the digital project lead: I steer the projects and help the juniors "
                 "grow. On the side, I teach web and no-code to students and professionals."),
    "chiffres": [
        ("7+", "ans à concevoir et livrer des sites et des applications", "years designing and shipping websites and applications"),
        ("30+", "sites livrés depuis 2018, dont 20 en ligne à visiter ci-dessous", "websites shipped since 2018, 20 of them live below"),
        ("10+", "sites maintenus après leur création par d'autres équipes", "websites maintained after other teams built them"),
        ("16", "juniors et alternants encadrés : revue de code, mentorat, ateliers", "juniors and interns mentored: code review, coaching, workshops"),
        ("90+", "de score Lighthouse sur les projets clés, contre 60 à 70 au départ", "Lighthouse score on key projects, up from 60–70"),
        ("−30 %", "de temps de livraison, environ, grâce aux outils d'IA dans l'équipe", "delivery time, roughly, thanks to AI tools in the team's workflow"),
    ],
    "services": [
        ("Sites premium en Next.js", "Rapides, multilingues, animés avec retenue : GSAP, Motion, 3D, thème clair et sombre.",
         ["Next.js", "React", "TypeScript", "Tailwind"], "site",
         "Premium Next.js websites", "Fast, multilingual, tastefully animated: GSAP, Motion, 3D, light and dark themes."),
        ("WordPress & WooCommerce", "Thèmes refaits ou corrigés, plugins et blocs sur mesure, référencement et sécurité ; paiements Stripe, PayPal et mobile money.",
         ["WordPress", "WooCommerce", "Elementor", "PHP"], "boutique",
         "WordPress & WooCommerce", "Rebuilt or repaired themes, custom plugins and blocks, SEO and security; Stripe, PayPal and mobile money payments."),
        ("Référencement : SEO, SEA, GEO", "Audit SEO noté sur 100, campagnes SEA, données structurées, Web Vitals, visibilité dans ChatGPT, Perplexity et Gemini.",
         ["SEO", "SEA", "GEO", "Search Console"], "seo",
         "Search: SEO, SEA, GEO", "SEO audit scored out of 100, SEA campaigns, structured data, Web Vitals, visibility in ChatGPT, Perplexity and Gemini."),
        ("Data et tableaux de bord", "Analyse et visualisation de données, tableaux de bord interactifs, modèles de prédiction : des chiffres qui aident à décider.",
         ["Python", "Streamlit", "Machine learning", "Next.js"], "data",
         "Data and dashboards", "Data analysis and visualisation, interactive dashboards, predictive models: numbers that help decide."),
        ("Collecte et automatisation", "Collecte automatisée de données web, chatbots sur le site, WhatsApp, Telegram et SMS, rapports Excel et PDF.",
         ["Python", "Playwright", "Chatbots", "Excel"], "collecte",
         "Data collection and automation", "Automated web data collection, chatbots on websites, WhatsApp, Telegram and SMS, Excel and PDF reports."),
        ("Formation web et no-code", "Étudiants, freelances, porteurs de projet : on apprend en construisant un vrai site, avec un suivi individuel.",
         ["WordPress", "Webflow", "Framer", "Bubble"], "formation",
         "Web and no-code training", "Students, freelancers, founders: we learn by building a real website, with one-to-one follow-up."),
        ("Design graphique", "Identités visuelles, supports print et web, visuels pour les réseaux sociaux, maquettes d'interface.",
         ["Photoshop", "Illustrator", "InDesign", "Figma"], "blocs",
         "Graphic design", "Visual identities, print and web materials, social media visuals, interface mock-ups."),
        ("Communication et campagnes", "Stratégie de communication, community management, pilotage de campagnes et suivi des résultats.",
         ["Réseaux sociaux", "SEA", "Campagnes", "Veille"], "kpi",
         "Communication and campaigns", "Communication strategy, community management, campaign management and results tracking."),
    ],
    "aussi": ("Back-offices avec rôles et permissions, applications mobiles en Flutter, pages légales conformes (Sénégal, OHADA, "
              "France, Canada)."),
    "aussi_en": "Back-offices with roles and permissions, Flutter mobile apps, compliant legal pages (Senegal, OHADA, France, Canada).",
    # Dëkkël : le projet mis en avant (FICHE-PROJET.md du dépôt DEKKEL).
    "dekkel": {
        "domaine": "dekkel-site.vercel.app",
        "type": "PLATEFORME IMMOBILIÈRE · DAKAR",
        "devise": [("Trouvez votre ", "fort", "ink"), ("place", "fort", "orange"), (". Vivez votre histoire.", "fort", "ink")],
        "desc": ("Louer ou acheter un logement à Dakar sans les pièges habituels : un site, une application Android et un tableau de "
                 "bord, reliés à la même base."),
        "points": ["Biens vérifiés avant publication", "Visite accompagnée, sur rendez-vous", "Courtage à 50 % sur une location",
                   "Coût d'entrée affiché avant la visite", "Aucune donnée personnelle avant la réservation"],
        "briques": ["Site web · Next.js 16", "Appli Android · Flutter", "Tableau de bord · Supabase"],
        "desc_en": ("Renting or buying a home in Dakar without the usual traps: a website, an Android app and a dashboard sharing "
                    "one database. Verified listings, accompanied visits, 50% brokerage on rentals, entry cost shown before the "
                    "visit, no personal data until a visit is booked."),
    },
    # Boum Party, le jeu mobile (README du dépôt boum-party, version 3) : jamais les jeux réservés aux adultes
    "boum": {
        "type": "JEU MOBILE · FLUTTER",
        "sous": "Dix-huit jeux de soirée, de 2 à 20 joueurs, sur une tablette ou un téléphone chacun.",
        "devise": "Ce soir, on joue à quoi ?",
        "desc": ("Dix-huit jeux de soirée dans une seule application Android : une tablette qu'on se passe, ou chacun son téléphone "
                 "relié à la même partie."),
        "points": ["18 jeux, de 2 à 20 joueurs", "Partie connectée en Wi-Fi local, sans internet", "La Mèche, L'Intrus, Dégaine, Pleine Lune…",
                   "Mytho, Bluff, Le Tribunal, Cavalcade…", "Tests automatiques des jeux et des écrans"],
        "briques": ["Appli · Flutter", "Soirée · Wi-Fi local", "Version 3"],
        "desc_en": ("Eighteen party games in one Android app, for 2 to 20 players: one tablet passed around, or everyone on their own "
                    "phone over local Wi-Fi with no internet. La Mèche, L'Intrus, Dégaine, Pleine Lune, Mytho, Bluff, Le Tribunal, "
                    "Cavalcade… Game engines and screens covered by automated tests."),
    },
    # (domaine, nom, type, pile, texte de la carte, description complète, description anglaise)
    "sites": [
        ("wiicode.org", "Wiicode", "SITE", "Next.js", "Agence web et logiciels sur mesure à Dakar ; refonte en Next.js, 7 langues dont l'arabe.",
         "Site de Wiicode, agence de développement web et de logiciels sur mesure à Dakar, qui présente ses services et ses réalisations. Refonte en Next.js : 7 langues dont l'arabe, thème sombre, visibilité dans les IA.",
         "Website of Wiicode, a web and custom software agency in Dakar, presenting its services and work. Rebuilt in Next.js: 7 languages including Arabic, dark theme, AI search visibility."),
        ("jelifrance.com", "JELI France", "SITE", "Next.js 16", "Plateforme financière pour les entrepreneurs de l'UEMOA : présentation, tarifs, contact.",
         "Site de JELI FRANCE SAS : présentation de la plateforme qui rend l'activité des entrepreneurs lisible pour les financeurs, tarifs et formulaire de contact.",
         "Website of JELI FRANCE SAS: presentation of the platform that makes entrepreneurs' activity readable for lenders, pricing and contact form."),
        ("cliniqmax.com", "CliniqMax", "SITE PRODUIT", "Next.js", "Logiciel de gestion des cliniques et hôpitaux : dossier patient et gestion de l'établissement.",
         "Site de CliniqMax, solution de gestion pour cliniques et hôpitaux : dossier patient, consultations, laboratoire, pharmacie, facturation et gestion de l'établissement.",
         "Website of CliniqMax, a management solution for clinics and hospitals: patient records, consultations, laboratory, pharmacy, billing and facility management."),
        ("firoisport.com", "FIROI Sport Management", "SITE", "Next.js 16", "Agence de footballeurs à Lomé et à Dakar : site bilingue français et anglais.",
         "Site de FIROI Sport Management, agence qui représente des footballeurs africains à Lomé et à Dakar, en français et en anglais.",
         "Website of FIROI Sport Management, an agency representing African footballers from Lomé and Dakar, in French and English."),
        ("leplatdujour.ch", "Plat du Jour", "APPLICATION WEB", "Next.js", "Les plats du jour des restaurants près de chez soi, en Suisse ; installable sur le téléphone.",
         "Application web mobile-first : les plats du jour des restaurants près de chez soi, en Suisse, recherche par ville ou « autour de moi », installable sur l'écran d'accueil du téléphone.",
         "Mobile-first web app: today's dishes from nearby restaurants in Switzerland, search by city or around me, installable on the phone's home screen."),
        ("hypnotime.eu", "Hypnotime", "SITE", "WordPress", "Réseau d'affaires à Paris : mise en relation d'entrepreneurs, conseil et recrutement.",
         "Site d'Hypnotime, plateforme parisienne qui met en relation entrepreneurs, professionnels et particuliers : réseau d'affaires, "
         "événements, conseil en stratégie de développement et recrutement de talents.",
         "Website of Hypnotime, a Paris platform connecting entrepreneurs, professionals and individuals: business network, events, "
         "development strategy consulting and talent recruitment."),
        ("directcolis.vercel.app", "Direct Colis", "SITE", "React · Vite", "Livraison et suivi de colis au Sénégal, avec une traçabilité complète.",
         "Site de Direct Colis, service de livraison et de suivi de colis au Sénégal, avec une traçabilité complète.",
         "Website of Direct Colis, a parcel delivery and tracking service in Senegal, with full traceability."),
        ("aemesn.com", "AEME", "PORTAIL", "", "Agence de l'énergie du Sénégal : actualités, textes réglementaires, appels d'offres, médiathèque.",
         "Portail institutionnel de l'Agence pour l'Économie et la Maîtrise de l'Énergie du Sénégal. Le site présente l'agence (historique, missions, organigramme) et ses projets. Il publie les actualités, la documentation réglementaire (lois, décrets, normes, rapports), les appels d'offres et les offres d'emploi. Il comprend aussi une médiathèque et une inscription à la newsletter.",
         "Institutional portal of Senegal's Agency for Energy Economy and Management: the agency (history, missions, organisation chart) and its projects, news, regulatory documents (laws, decrees, standards, reports), tenders and job offers, a media library and a newsletter sign-up."),
        ("cnod-sn.com", "CNOD", "SITE + RENDEZ-VOUS", "", "Services, actualités et prise de rendez-vous en ligne pour les usagers.",
         "Site du CNOD qui présente ses services et ses actualités. Il intègre un portail de prise de rendez-vous en ligne pour les usagers.",
         "CNOD's website presenting its services and news, with an online appointment booking portal for patients."),
        ("ssoophtalmo.com", "Société Sénégalaise d'Ophtalmologie", "SITE", "", "La société savante des ophtalmologistes : l'association, ses membres, le public.",
         "Site de la société savante des ophtalmologistes du Sénégal, pensé pour présenter l'association et informer ses membres et le public.",
         "Website of Senegal's learned society of ophthalmologists, presenting the association and informing its members and the public."),
        ("juanines.com", "Juanines", "E-COMMERCE", "WooCommerce", "Mode féminine haut de gamme : catalogue, panier et tunnel de commande.",
         "Boutique en ligne WooCommerce avec catalogue produits, panier et tunnel de commande.",
         "WooCommerce online store with product catalogue, cart and checkout."),
        ("afrikati.store", "Afrikati", "E-COMMERCE", "WooCommerce", "Décoration et mobilier africain : catalogue, fiches produits, panier.",
         "Boutique en ligne WooCommerce avec catalogue, fiches produits et panier.",
         "WooCommerce online store with catalogue, product pages and cart."),
        ("wiicar-sn.com", "Autolink", "PLATEFORME", "", "« Votre lien vers la voiture idéale » : acheteurs et vendeurs de véhicules au Sénégal.",
         "Plateforme de vente automobile « Autolink – Votre lien vers la voiture idéale », qui met en relation acheteurs et vendeurs de véhicules au Sénégal.",
         "Car sales platform “Autolink – your link to the ideal car”, connecting vehicle buyers and sellers in Senegal."),
        ("mla-consulting.org", "MLA Consulting", "SITE VITRINE", "", "Cabinet de conseil à Dakar : domaines d'expertise et services.",
         "Site vitrine d'un cabinet de conseil basé à Dakar, qui présente ses domaines d'expertise et ses services.",
         "Showcase website of a Dakar-based consulting firm, presenting its areas of expertise and services."),
        ("birdes.org", "Birdes", "SITE VITRINE", "", "Cabinet-conseil : ses activités et ses services.",
         "Site vitrine du cabinet-conseil Birdes, qui présente ses activités et ses services.",
         "Showcase website of the consulting firm Birdes, presenting its activities and services."),
        ("faseya.com", "Faseya", "SITE", "", "Développement logiciel et intelligence artificielle pour les PME.",
         "Site de Faseya, entreprise de développement logiciel et d'intelligence artificielle pour les PME.",
         "Website of Faseya, a software development and artificial intelligence company for SMEs."),
        ("wiishoot.com", "Wiishoot", "SITE", "", "Maison de production audiovisuelle (Film House) : ses réalisations en vitrine.",
         "Site de Wiishoot, maison de production audiovisuelle (Film House), qui met en avant ses réalisations.",
         "Website of Wiishoot, an audiovisual production house (Film House), showcasing its work."),
        ("jeli.africa", "JELI Africa", "PLATEFORME", "Next.js", "Coaching financier : présentation de l'offre, grille tarifaire et blog.",
         "Plateforme de coaching financier avec présentation de l'offre, grille tarifaire et blog.",
         "Financial coaching platform with offer presentation, pricing and blog."),
        ("yatouze.com", "Yatouze", "SITE", "", "La plateforme de gestion d'entreprise et sa page de présentation.",
         "Site de la plateforme Yatouze, avec page d'accueil de présentation du service.",
         "Website of the Yatouze platform, with a landing page presenting the service."),
    ],
    "hors_ligne": ("Macos & Partners, Clean Energies, Yayra Estate, HNB, Boomerang, Cabinet MBS, Case Bateke, GDS, 21 Carats, "
                   "Ideal Groupe, Wiicar, 221 Care Sale, et d'autres sites que je ne gère plus."),
    "hors_ligne_en": ("Macos & Partners, Clean Energies, Yayra Estate, HNB, Boomerang, Cabinet MBS, Case Bateke, GDS, 21 Carats, "
                      "Ideal Groupe, Wiicar, 221 Care Sale, and other websites I no longer manage."),
    "maintenance": ("plus de 10 sites créés par d'autres équipes, que j'ai repris, corrigés et maintenus : thèmes WordPress, "
                    "référencement, sécurité ; un thème entièrement refait."),
    "maintenance_en": "10+ websites built by other teams that I took over, fixed and maintained: WordPress themes, SEO, security; one theme fully rebuilt.",
    "applis": ("Easy School (SaaS éducatif, Next.js), TheCyrcle (location premium), Gueye Real Estate (promoteur immobilier, Next.js), "
               "Kilama Shoes et E-cantine."),
    "applis_en": ("Easy School (education SaaS, Next.js), TheCyrcle (premium rentals), Gueye Real Estate (real estate developer, Next.js), "
                  "Kilama Shoes and E-cantine."),
    # (type, nom, ce qu'il fait, pile, nom anglais, ce qu'il fait en anglais, illustration) — le métier de Data Analyst
    "data": [
        ("PRÉDICTION", "Attrition client", "Un réseau de neurones prédit le départ des clients ; les résultats sont présentés dans une application Streamlit.",
         "Python · Streamlit", "Customer churn", "A neural network predicts which customers will leave; results shown in a Streamlit app.", "photo:churn"),
        ("DEEP LEARNING", "Santé des batteries", "Prédiction de l'état de santé de batteries à partir de leurs mesures.",
         "Python · deep learning", "Battery health", "Predicting the state of health of batteries from their measurements.", "photo:batteries"),
        ("VISUALISATION", "Données bancaires", "Analyse et visualisation de données du secteur bancaire sénégalais.",
         "Python · Dash", "Banking data", "Analysis and visualisation of Senegal's banking sector data.", "photo:banques"),
        ("TABLEAUX DE BORD", "Tableaux de bord interactifs", "Projet de fin d'études du Master Big Data : visualisation de données en Next.js et React.",
         "Next.js · React", "Interactive dashboards", "Big Data master's final project: data visualisation in Next.js and React.", "kpi"),
        ("IA", "Chatbot de service client", "Assistant de service client pour un opérateur télécom sénégalais.",
         "LangChain · Groq · Streamlit", "Customer service chatbot", "Customer service assistant for a Senegalese telecom operator.", "photo:yas"),
        ("COLLECTE", "Annuaire des promoteurs immobiliers", "Promoteurs de 10 pays collectés, classés et illustrés, livrés en Excel et en PDF.",
         "Python · Playwright", "Real estate developers directory", "Developers from 10 countries collected, ranked and illustrated, delivered as Excel and PDF.", "carte"),
        ("SIMULATION", "E-Cantine", "Le business plan d'une plateforme de repas à Dakar : 5 ans simulés, 3 scénarios et 1 000 tirages Monte Carlo, dans un tableau de bord.",
         "Python · Streamlit · Plotly", "E-Cantine", "Business plan of a meal platform in Dakar: 5 years simulated, 3 scenarios and 1,000 Monte Carlo draws, in a dashboard.",
         "photo:ecantine"),
    ],
    # le code public des cartes Data (les autres projets sont privés : pas de lien) et les démos en ligne
    "data_depots": {"Attrition client": "churn-client-streamlit", "Santé des batteries": "deep-learning-battery-health",
                    "Données bancaires": "data-viz-banque-senegal", "Chatbot de service client": "yas_chat", "E-Cantine": "ecantine-dashboard"},
    "data_demos": [("Chatbot Yas", "https://yas-chat.streamlit.app/"), ("E-Cantine", "https://ecantine-dash.streamlit.app/")],
    # Projets et outils construits pour le travail (dépôts privés : aucun lien publié)
    "projets": [
        ("OUTIL", "Radar", "Veille des appels d'offres et des missions : collecte chaque matin, note sur 100, suit les réponses, prépare dossiers et devis.",
         "Next.js · SQLite", "Radar", "Tenders and missions watch: collects every morning, scores out of 100, tracks answers, drafts files and quotes.", "radar"),
        ("MOTEUR", "Scrapping", "Lit n'importe quel site et liste les structures d'un secteur dans un pays : contacts, audit du site, captures, rapports.",
         "Python · Playwright · Scrapling", "Scrapping", "Reads any website and lists the organisations of a sector in a country: contacts, site audit, screenshots, reports.", "crawler"),
        ("IA", "Chatbots multicanaux", "Un assistant qui répond seul sur le site, WhatsApp, Telegram et par SMS, avec une IA gratuite.",
         "Node.js · Hono", "Multichannel chatbots", "An assistant that answers on its own on the website, WhatsApp, Telegram and SMS, with a free AI.", "bulles"),
        ("MÉTHODE", "Wiicode Atelier", "Méthode et modèle de site premium : un nouveau site client prêt en une commande.",
         "Next.js · Tailwind · GSAP", "Wiicode Atelier", "Method and premium website template: a new client site ready in one command.", "blocs"),
        ("PRODUIT", "Sargal", "Page de présentation du CRM SaaS multi-entreprises de Wiicode, en 3D.",
         "Next.js · React Three Fiber", "Sargal", "Product page of Wiicode's multi-company SaaS CRM, in 3D.", "photo:sargal"),
        ("PROSPECTION", "Mailing", "Boîte à outils de prospection conforme : modèles d'e-mails, formules de vente, règles de la loi sénégalaise.",
         "Python", "Mailing", "Compliant prospecting toolkit: email templates, sales formulas, Senegalese law rules.", "mail"),
        ("JEU MOBILE", "Boum Party", "Dix-huit jeux de soirée de 2 à 20 joueurs, sur une tablette qu'on se passe ou chacun sur son téléphone : La Mèche, L'Intrus, Dégaine, Pleine Lune…",
         "Flutter · Wi-Fi local", "Boum Party", "Eighteen party games for 2 to 20 players, on one tablet passed around or on everyone's phone: La Mèche, L'Intrus, Dégaine, Pleine Lune…", "photo:boum"),
        ("CODE", "Ce CV", "Généré par un script Python : images SVG animées, vraies captures des sites, thème clair et sombre.",
         "Python · SVG · Playwright", "This CV", "Generated by a Python script: animated SVG images, real site screenshots, light and dark themes.", "code"),
    ],
    "outils": [
        ("FRONT-END", "Front-end", ["React", "Next.js", "TypeScript", "JavaScript", "Tailwind CSS", "HTML", "CSS", "GSAP", "Motion", "React Three Fiber"]),
        ("WORDPRESS", "WordPress & e-commerce", ["WordPress", "WooCommerce", "Gutenberg", "Elementor", "Divi", "Bricks", "PrestaShop", "Thèmes sur mesure",
                                                "Sécurité WordPress"]),
        ("BACK-END", "Back-end & data", ["Node.js", "PHP", "Laravel", "MySQL", "Supabase", "REST", "GraphQL", "NextAuth"]),
        ("MOBILE", "Mobile", ["Flutter", "Android"]),
        ("DESIGN", "Design", ["Figma", "Photoshop", "Illustrator", "InDesign", "Design system", "Accessibilité"]),
        ("SEO · SEA · GEO", "SEO, SEA, SEM & GEO", ["SEO", "SEA", "SEM", "GEO", "Search Console", "Yoast", "RankMath", "Schema", "Web Vitals", "Lighthouse", "llms.txt"]),
        ("COMMUNICATION", "Communication", ["Community management", "Stratégie de communication", "Réseaux sociaux", "Campagnes", "Veille concurrentielle"]),
        ("NO-CODE", "No-code (taught)", ["Webflow", "Framer", "Bubble", "Notion", "Airtable", "Make", "Zapier"]),
        ("DATA", "Data", ["Python", "Streamlit", "Machine learning", "Deep learning", "Visualisation de données", "SQLite", "Excel"]),
        ("IA & COLLECTE", "AI & collection", ["LangChain", "Gemini", "Groq", "Playwright", "Scrapling", "Claude Code", "Cursor", "Copilot"]),
        ("DÉPLOIEMENT", "Shipping", ["Git", "GitHub Actions", "Vercel", "Docker", "cPanel"]),
    ],
    "parcours": [
        ("2025 – aujourd'hui", "Chef de projet digital", "Wiicode · Dakar",
         "Projets web et applications métiers pour plus de 10 clients ; Lighthouse de 60–70 à plus de 90 ; refonte de wiicode.org ; outillage de l'agence ; encadrement de 16 juniors et alternants.",
         "2025 – now", "Digital project lead", "Web projects and business apps for 10+ clients; Lighthouse from 60–70 to 90+; wiicode.org rebuild; agency tooling; mentoring 16 juniors and interns."),
        ("2024 – 2025", "Développeur web", "Wiicode · Dakar",
         "Maquettes Figma en composants React au pixel près ; temps de chargement réduit d'environ 40 % ; thèmes et plugins WordPress sur mesure.",
         "2024 – 2025", "Web developer", "Pixel-perfect React components from Figma; load time cut by about 40%; custom WordPress themes and plugins."),
        ("2022 – 2024", "Développeur web", "Faseya Pro · Paris, en télétravail",
         "Plus de 10 plateformes et sites pour des clients européens et africains : intégration, UX, mise en ligne, maintenance.",
         "2022 – 2024", "Web developer (remote)", "10+ platforms and websites for European and African clients: build, UX, launch, maintenance."),
        ("2019 – aujourd'hui", "Formateur WordPress et no-code", "Indépendant · Dakar",
         "Étudiants, freelances, porteurs de projet : sites WordPress, boutiques WooCommerce, Webflow, Framer, Bubble ; pédagogie par projet.",
         "2019 – now", "WordPress and no-code trainer", "Students, freelancers, founders: WordPress sites, WooCommerce stores, Webflow, Framer, Bubble; project-based teaching."),
        ("2018 – 2022", "Webmaster et webdesigner", "Indépendant · Dakar, Lomé, Lyon",
         "Front-End, WordPress et WooCommerce pour plus de 11 clients.",
         "2018 – 2022", "Webmaster and web designer", "Front-end, WordPress and WooCommerce for 11+ clients."),
    ],
    "formation": [
        ("2022 – 2024", "Master Big Data & Data Stratégie", "Digital Campus · Dakar",
         "Projet de fin d'études : tableaux de bord interactifs en Next.js et React.",
         "Master's in Big Data & Data Strategy", "Final project: interactive dashboards in Next.js and React."),
        ("2018 – 2020", "Licence Informatique", "Institut national universitaire Champollion · Albi, France", "",
         "Bachelor's in Computer Science", ""),
        ("2017 – 2020", "Licence Informatique appliquée à la gestion", "Groupe ISM (IIA) · Dakar", "",
         "Bachelor's in Business Computing", ""),
        ("2019", "Référent Digital", "Simplon.co", "", "Digital Referent", ""),
        ("", "Cisco CCNA et IT-Essentials", "Cisco", "", "Cisco CCNA and IT-Essentials", ""),
    ],
    "contacts": [
        ("linkedin", "LinkedIn", "https://www.linkedin.com/in/phlorisse", "linkedin.com/in/phlorisse"),
        ("email", "E-mail", "mailto:magiphlorisse@gmail.com", "magiphlorisse@gmail.com"),
        ("whatsapp", "WhatsApp", "https://wa.me/221785421733", "+221 78 542 17 33"),
        ("site", "wiicode.org", "https://wiicode.org", "wiicode.org"),
    ],
}


# ------------------------------------------------------------------ la couverture
def telephone(d: Doc, px, py, pw, ph, ecrans, duree, ombre=True, doigt=True):
    """Un téléphone qui fait défiler des captures mobiles l'une après l'autre ; renvoie les classes de visibilité par écran.
    ecrans : [(b64, largeur, hauteur, hauteur_utile, libellé de la barre d'adresse ou None)]."""
    if ombre:
        d.add(f'<rect x="{px + 8}" y="{py + 12}" width="{pw}" height="{ph}" rx="34" fill="{d.c("cadre")}" opacity=".18"/>')
    d.r(px, py, pw, ph, rx=34, fill="cadre")
    sx, sy, sw, sh = px + 9, py + 9, pw - 18, ph - 18
    cid = d.uid("ec")
    d.defs.append(f'<clipPath id="{cid}"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="26"/></clipPath>')
    d.add(f'<g clip-path="url(#{cid})"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{d.c("blanc")}"/>')
    barre = any(e[4] for e in ecrans)
    haut = 24 + (24 if barre else 0)
    vis, n = [], len(ecrans)
    for i, (b64, w, h, utile, lib) in enumerate(ecrans):
        a, b = i / n * 100, (i + 1) / n * 100
        if i == 0:
            v = d.anim(kf(("0%", "opacity:1"), (f"{b - 1.2:.1f}%", "opacity:1"), (f"{b:.1f}%,{100 - 1.2:.1f}%", "opacity:0"), ("100%", "opacity:1")), duree, 0, "linear")
        else:
            v = d.anim(kf((f"0%,{a - 1.2:.1f}%", "opacity:0"), (f"{a:.1f}%,{b - 1.2:.1f}%", "opacity:1"), (f"{b:.1f}%,100%", "opacity:0")), duree, 0, "linear")
        vis.append(v)
        ih = sw * h / w
        course = max(0.0, min(ih, sw * utile / w) - (sh - haut))
        defile = d.anim(kf((f"0%,{a + 3:.1f}%", "transform:translateY(0)"), (f"{b - 4:.1f}%,100%", f"transform:translateY(-{course:.0f}px)")), duree, 0,
                        "cubic-bezier(.45,0,.35,1)")
        d.add(f'<g class="{v}" opacity="{1 if i == 0 else 0}"><image href="data:image/jpeg;base64,{b64}" x="{sx}" y="{sy + haut}" width="{sw}" '
              f'height="{ih:.0f}" class="{defile}" preserveAspectRatio="none"/>')
        if lib:
            d.add(f'<rect x="{sx + 6}" y="{sy + 26}" width="{sw - 12}" height="18" rx="9" fill="#EEF1F5"/>')
            d.t(sx + sw / 2, sy + 38.5, lib, "mono", 8.8, "#3D4859", a="middle")
        d.add("</g>")
    # barre d'état
    d.add(f'<rect x="{sx}" y="{sy}" width="{sw}" height="24" fill="{d.c("blanc")}" opacity=".96"/>')
    d.t(sx + 18, sy + 16, "9:41", "fort", 10, "#151B24")
    d.add(f'<rect x="{px + pw / 2 - 26}" y="{sy + 5}" width="52" height="13" rx="6.5" fill="{d.c("cadre")}"/>'
          f'<rect x="{sx + sw - 34}" y="{sy + 8}" width="18" height="8" rx="2" fill="none" stroke="#151B24" stroke-width="1.2"/>'
          f'<rect x="{sx + sw - 32.5}" y="{sy + 9.5}" width="12" height="5" rx="1" fill="#151B24"/>')
    for j in range(3):
        d.add(f'<rect x="{sx + sw - 52 + j * 4}" y="{sy + 15 - j * 3}" width="2.6" height="{3 + j * 3}" rx="1" fill="#151B24"/>')
    if doigt:  # un doigt qui touche l'écran au milieu de chaque page
        tape = d.anim(kf(("0%,38%", "transform:scale(0);opacity:0"), ("44%", "opacity:.45"), ("62%,100%", "transform:scale(1);opacity:0")),
                      duree / n, 0, "ease-out", "center")
        d.add(f'<circle cx="{sx + sw * .62:.0f}" cy="{sy + sh * .55:.0f}" r="24" fill="{d.c("acc")}" class="{tape}" opacity="0"/>')
    d.add(f'<rect x="{px + pw / 2 - 30}" y="{sy + sh - 9}" width="60" height="4" rx="2" fill="#151B24" opacity=".55"/>')
    d.add("</g>")
    return vis


def banniere(theme: str) -> Doc:
    """La couverture : le portrait, le nom, les métiers, la méthode de livraison, et un téléphone qui fait défiler de
    vrais sites livrés. Seul le téléphone bouge : aucun effet décoratif."""
    b = CONTENU["banniere"]
    H = 530
    d = Doc(H, theme)
    d.r(0.5, 0.5, W - 1, H - 1, rx=24, fill="card", stroke="line")
    points(d, 28, 23)
    d.t(84, 27, "magi22 / README.md", "mono", 12, "mute")
    d.add(f'<line x1="0" y1="46" x2="{W}" y2="46" stroke="{d.c("line")}"/>')
    # le portrait, cadré comme dans un viseur
    px, py, pc, e = 48, 84, 196, 9
    b64, _, _ = jpeg(PORTRAIT, 392, 84)
    cid = d.uid("pp")
    d.defs.append(f'<clipPath id="{cid}"><rect x="{px}" y="{py}" width="{pc}" height="{pc}" rx="22"/></clipPath>')
    d.add(f'<image href="data:image/jpeg;base64,{b64}" x="{px}" y="{py}" width="{pc}" height="{pc}" clip-path="url(#{cid})"/>')
    d.r(px, py, pc, pc, rx=22, stroke="line")
    A = d.c("acc")
    d.add(f'<path d="M{px - e} {py + 30} V{py + 6} Q{px - e} {py - e} {px + 6} {py - e} H{px + 30}" fill="none" stroke="{A}" '
          f'stroke-width="3" stroke-linecap="round"/><path d="M{px + pc + e} {py + pc - 30} V{py + pc - 6} Q{px + pc + e} {py + pc + e} '
          f'{px + pc - 6} {py + pc + e} H{px + pc - 30}" fill="none" stroke="{A}" stroke-width="3" stroke-linecap="round"/>')
    # le nom et les métiers, jusqu'au téléphone
    tx, ty, tw, th = 768, 72, 200, 432
    x0 = px + pc + 44
    place = tx - 40 - x0
    d.t(x0, py + 12, b["kicker"], "mono", 13, "acc", ls=2)
    z = min(58, place / max(largeur(n, "titre", 1) for n in NOM))
    y1 = py + 26 + z * .86
    y2 = y1 + z * 1.02
    d.t(x0, y1, NOM[0], "titre", z, "ink")
    d.t(x0, y2, NOM[1], "titre", z, "ink")
    d.r(x0, y2 + 22, 64, 4, rx=2, fill="acc")
    d.t(x0, y2 + 62, b["metier"], "fort", min(20, place / largeur(fr(b["metier"]), "fort", 1)), "ink")
    d.t(x0, y2 + 90, b["poste"], "texte", min(17.5, place / largeur(fr(b["poste"]), "texte", 1)), "acc")
    xp = x0
    for p in b["pastilles"]:
        xp += puce(d, xp, y2 + 110, p, "mono", 11, "card2", "ink2", h=28, pad=12, bord="line") + 8
    paragraphe(d, px, max(py + pc, y2 + 138) + 46, b["phrase"], "texte", 17, "mute", tx - 40 - px, 25)
    # la méthode : de la maquette à la mise en ligne, et la ligne entre dans le téléphone
    yl, xa, xb = H - 64, px, tx - 32
    d.add(f'<line x1="{xa}" y1="{yl}" x2="{xb}" y2="{yl}" stroke="{d.c("line")}" stroke-width="2"/>'
          f'<line x1="{xb + 8}" y1="{yl}" x2="{tx}" y2="{yl}" stroke="{A}" stroke-width="2" stroke-dasharray="3 4"/>')
    n = len(b["etapes"])
    for i, et in enumerate(b["etapes"]):
        x, der = xa + i * (xb - xa) / (n - 1), i == n - 1
        d.add(f'<circle cx="{x:.1f}" cy="{yl}" r="{6 if der else 4.5}" fill="{A if der else d.c("card")}" stroke="{A}" stroke-width="2"/>')
        d.t(x, yl + 26, et, "mono", 10.5, "acc" if der else "mute", a="start" if i == 0 else "end" if der else "middle", ls=1.2)
    # le téléphone : de vraies pages livrées, qui défilent
    ecrans = []
    for dom in CONTENU["telephone"]:
        f = CAPTURES / f"{dom}-mobile.jpg"
        b64, w, h = jpeg(f, 390, 62)
        ecrans.append((b64, w, h, hauteur_utile(f), dom))
    telephone(d, tx, ty, tw, th, ecrans, 36, doigt=False)
    return d


# ------------------------------------------------------------------ sections
def chiffres(theme: str) -> Doc:
    d = Doc(174 + 2 * 172 + 20, theme)
    y0 = entete(d, 0, "01", "chiffres.json", "En chiffres", "Ce que disent les projets livrés, pas des promesses.")
    tw = (W - 40) / 3
    for i, (n, fr_, _) in enumerate(CONTENU["chiffres"]):
        x, y = (i % 3) * (tw + 20), y0 + (i // 3) * 192
        d.r(x + 0.5, y + 0.5, tw - 1, 171, rx=16, fill="card", stroke="line")
        d.add(f'<rect x="{x + 0.5}" y="{y + 20}" width="3" height="56" fill="{d.c("acc")}"/>')
        nombre_roulant(d, x + 26, y + 70, n, 46, "acc", i * 0.3)
        paragraphe(d, x + 26, y + 110, fr_, "texte", 16, "ink2", tw - 52, 22)
        # un reflet passe sur la tuile
        rid = d.uid("rt")
        d.defs.append(f'<clipPath id="{rid}"><rect x="{x + 1}" y="{y + 1}" width="{tw - 2}" height="169" rx="15"/></clipPath>')
        r = d.anim(kf(("0%,70%", f"transform:translateX(-{tw:.0f}px)"), ("100%", f"transform:translateX({tw * 1.4:.0f}px)")), 9, i * 0.8)
        d.add(f'<g clip-path="url(#{rid})"><rect x="{x}" y="{y}" width="70" height="171" fill="{d.c("blanc")}" opacity=".08" class="{r}" '
              f'transform="translate(-{tw:.0f} 0)"/></g>')
    return d


def services(theme: str) -> Doc:
    lignes_aussi = couper(CONTENU["aussi"], "texte", 16, W - 150)
    hb = 40 + len(lignes_aussi) * 23
    rangs = (len(CONTENU["services"]) + 1) // 2
    pas, haut = 300, 280
    d = Doc(174 + rangs * pas + 22 + hb, theme)
    y0 = entete(d, 0, "02", "services.tsx", "Ce que je livre", "Huit métiers, une même exigence : rapide, lisible, utile.")
    cw = (W - 20) / 2
    balises = ["Site", "Boutique", "Seo", "Data", "Collecte", "Formation", "Design", "Campagne"]
    for i, (titre, desc, puces, ill, *_) in enumerate(CONTENU["services"]):
        x, y = (i % 2) * (cw + 20), y0 + (i // 2) * pas
        d.r(x + 0.5, y + 0.5, cw - 1, haut - 1, rx=16, fill="card", stroke="line")
        d.t(x + 28, y + 40, f"<{balises[i]} />", "mono", 13, "acc")
        illus(d, ill, x + cw - 158, y + 18)
        zt = 24 if largeur(titre, "titre", 24) < cw - 60 else 21
        d.t(x + 28, y + 130, titre, "titre", zt, "ink")
        paragraphe(d, x + 28, y + 164, desc, "texte", 16, "ink2", cw - 56, 23)
        px = x + 28
        for p in puces:
            px += puce(d, px, y + haut - 50, p) + 8
    yb = y0 + rangs * pas + 2
    d.r(0.5, yb + 0.5, W - 1, hb - 1, rx=14, fill="accbg")
    d.t(28, yb + 32, "ET AUSSI", "mono", 12, "acc", ls=1.5)
    for i, l in enumerate(lignes_aussi):
        d.t(122, yb + 32 + i * 23, l, "texte", 16, "ink")
    return d


def dekkel(theme: str) -> Doc:
    """Le projet mis en avant : le site qui défile dans un navigateur, l'application qui change d'écran dans un téléphone."""
    k = CONTENU["dekkel"]
    H = 174 + 500
    d = Doc(H, theme)
    y0 = entete(d, 0, "03", "dekkel.app", "Dëkkël, mon application", "Un produit complet, du site à l'application mobile.")
    d.r(0.5, y0 + 0.5, W - 1, 480, rx=20, fill="card", stroke="line")
    x0 = 32
    puce(d, x0, y0 + 26, k["type"], "mono", 11, "accbg", "acc", h=24, pad=10)
    d.t(x0, y0 + 98, "Dëkkël", "titre", 46, "ink")
    d.tspans(x0, y0 + 132, k["devise"], 19)
    yy = paragraphe(d, x0, y0 + 168, k["desc"], "texte", 16, "ink2", 440, 23)
    for i, p in enumerate(k["points"]):
        py_ = yy + 22 + i * 30
        d.add(f'<circle cx="{x0 + 10}" cy="{py_ - 5}" r="10" fill="{d.c("accbg")}"/>')
        a = d.anim(kf(("0%", "stroke-dashoffset:18"), (f"{6 + i * 7}%,88%", "stroke-dashoffset:0"), ("100%", "stroke-dashoffset:18")), 9)
        d.add(f'<path d="M{x0 + 5} {py_ - 5} l3.5 3.5 l7 -7" fill="none" stroke="{d.c("acc")}" stroke-width="2.4" stroke-linecap="round" '
              f'stroke-linejoin="round" stroke-dasharray="18" class="{a}"/>')
        d.t(x0 + 30, py_, p, "texte", 15.5, "ink")
    bx = x0
    for p in k["briques"]:
        bx += puce(d, bx, y0 + 430, p, "mono", 11.5, "card2", "ink2", h=28, pad=11, bord="line") + 8
    # navigateur : le site qui défile
    nx, ny, nw, nh = 520, y0 + 30, 450, 300
    d.r(nx, ny, nw, nh, rx=14, fill="card2", stroke="line")
    points(d, nx + 20, ny + 18)
    d.r(nx + 76, ny + 8, nw - 96, 20, rx=10, fill="card", stroke="line")
    d.t(nx + 92, ny + 22, k["domaine"], "mono", 11, "ink2")
    f = CAPTURES / f"{k['domaine']}-long.jpg"
    b64, w, h = jpeg(f, 640, 60)
    iw = nw - 2
    ih = iw * h / w
    course = max(0, min(ih, iw * hauteur_utile(f) / w) - (nh - 37))
    cid = d.uid("nv")
    d.defs.append(f'<clipPath id="{cid}"><rect x="{nx + 1}" y="{ny + 36}" width="{iw}" height="{nh - 37}" rx="0"/></clipPath>')
    a = d.anim(kf(("0%,8%", "transform:translateY(0)"), ("46%,58%", f"transform:translateY(-{course:.0f}px)"), ("94%,100%", "transform:translateY(0)")),
               20, 0, "cubic-bezier(.45,0,.35,1)")
    d.add(f'<g clip-path="url(#{cid})"><image href="data:image/jpeg;base64,{b64}" x="{nx + 1}" y="{ny + 36}" width="{iw}" height="{ih:.0f}" '
          f'class="{a}" preserveAspectRatio="none"/></g>')
    d.add(f'<line x1="{nx}" y1="{ny + 36}" x2="{nx + nw}" y2="{ny + 36}" stroke="{d.c("line")}"/>')
    # téléphone : l'application qui change d'écran
    ecrans = []
    for f in sorted(DEKKEL_ECRANS.glob("*.png"))[:6]:
        b64, w, h = jpeg(f, 300, 72)
        ecrans.append((b64, w, h, h, None))
    a = flotte(d, 6.5, 0.6, 5)
    d.add(f'<g class="{a}">')
    telephone(d, 800, y0 + 126, 172, 340, ecrans, 18)
    d.add("</g>")
    d.t(nx, y0 + 352, "Captures réelles du site et de l’appli.", "texte", 12.5, "mute")
    return d


def boum(theme: str) -> Doc:
    """Le jeu mobile : une tablette qui passe de La Mèche à Dégaine, un téléphone qui passe de la nuit au jour de Pleine Lune.
    Vraies captures du dépôt boum-party ; jamais les jeux réservés aux adultes."""
    k = CONTENU["boum"]
    d = Doc(174 + 480, theme)
    y0 = entete(d, 0, "04", "boum-party.apk", "Boum Party, mon jeu mobile", k["sous"])
    d.r(0.5, y0 + 0.5, W - 1, 460, rx=20, fill="card", stroke="line")
    x0 = 32
    puce(d, x0, y0 + 26, k["type"], "mono", 11, "accbg", "acc", h=24, pad=10)
    d.t(x0, y0 + 98, "Boum Party", "titre", 46, "ink")
    lw = largeur(fr(k["devise"]), "fort", 19)
    d.add(f'<rect x="{x0 - 4}" y="{y0 + 114}" width="{lw + 8:.0f}" height="26" rx="4" fill="#FFD84D"/>')
    d.t(x0, y0 + 133, k["devise"], "fort", 19, "#151B24")
    yy = paragraphe(d, x0, y0 + 172, k["desc"], "texte", 16, "ink2", 440, 23)
    for i, p in enumerate(k["points"]):
        py_ = yy + 22 + i * 30
        d.add(f'<circle cx="{x0 + 10}" cy="{py_ - 5}" r="10" fill="#FFE27A"/>')
        a = d.anim(kf(("0%", "stroke-dashoffset:18"), (f"{6 + i * 7}%,88%", "stroke-dashoffset:0"), ("100%", "stroke-dashoffset:18")), 9)
        d.add(f'<path d="M{x0 + 5} {py_ - 5} l3.5 3.5 l7 -7" fill="none" stroke="#151B24" stroke-width="2.4" stroke-linecap="round" '
              f'stroke-linejoin="round" stroke-dasharray="18" class="{a}"/>')
        d.t(x0 + 30, py_, p, "texte", 15.5, "ink")
    bx = x0
    for p in k["briques"]:
        bx += puce(d, bx, y0 + 422, p, "mono", 11.5, "card2", "ink2", h=28, pad=11, bord="line") + 8
    # la tablette : La Mèche, puis Dégaine
    tx, ty, tw, th = 520, y0 + 36, 440, 290
    d.r(tx, ty, tw, th, rx=22, fill="cadre")
    sx, sy, sw, sh = tx + 12, ty + 12, tw - 24, th - 24
    cid = d.uid("tb")
    d.defs.append(f'<clipPath id="{cid}"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="12"/></clipPath>')
    d.add(f'<g clip-path="url(#{cid})">')
    for i, nom in enumerate(("la-meche", "degaine")):
        b64, _, _ = jpeg(BOUM / f"{nom}.png", 832, 72)
        v = d.anim(kf(("0%,46%", f"opacity:{1 - i}"), ("50%,96%", f"opacity:{i}"), ("100%", f"opacity:{1 - i}")), 10, 0, "linear")
        d.add(f'<image href="data:image/jpeg;base64,{b64}" x="{sx}" y="{sy}" width="{sw}" height="{sh}" preserveAspectRatio="xMidYMid slice" '
              f'class="{v}" opacity="{1 - i}"/>')
    d.add("</g>")
    # le téléphone : Pleine Lune, la nuit puis le jour
    ecrans = []
    for nom in ("pleine-lune-nuit", "pleine-lune-jour"):
        b64, w, h = jpeg(BOUM / f"{nom}.png", 300, 74)
        ecrans.append((b64, w, h, h, None))
    a = flotte(d, 6.5, 0.6, 5)
    d.add(f'<g class="{a}">')
    telephone(d, 816, y0 + 146, 140, 280, ecrans, 10, doigt=False)
    d.add("</g>")
    d.t(tx, y0 + 352, "Captures réelles de l’application.", "texte", 12.5, "mute")
    return d


def carte_site(theme: str, site: tuple, rang: int) -> Doc:
    """Un site en ligne : sa vraie capture dans une fenêtre de navigateur, qui défile comme une visite."""
    domaine, nom, typ, pile, court = site[:5]
    cw, img_h, zt, lh = 600, 375, 19, 26
    lignes = couper(court, "texte", zt, cw - 48)
    nmax = max(len(couper(s[4], "texte", zt, cw - 48)) for s in CONTENU["sites"])
    h = 44 + img_h + 22 + 100 + (nmax - 1) * lh + 28
    d = Doc(h, theme, cw)
    f = CAPTURES / f"{domaine}-long.jpg"
    b64, w, hh = jpeg(f, 640, 58)
    ih = (cw - 2) * hh / w
    course = max(0, min(ih, (cw - 2) * hauteur_utile(f) / w) - img_h)
    d.defs.append(f'<clipPath id="c"><rect x="1" y="1" width="{cw - 2}" height="{h - 2}" rx="15"/></clipPath>'
                  f'<clipPath id="i"><rect x="1" y="44" width="{cw - 2}" height="{img_h}"/></clipPath>')
    d.r(0.5, 0.5, cw - 1, h - 1, rx=16, fill="card", stroke="line")
    points(d, 22, 22)
    d.r(84, 10, cw - 104, 24, rx=12, fill="card2", stroke="line")
    d.add(f'<path d="M100 20 v-3 a4 4 0 0 1 8 0 v3" fill="none" stroke="{d.c("mute")}" stroke-width="1.6"/>'
          f'<rect x="98" y="20" width="12" height="9" rx="2" fill="{d.c("mute")}"/>')
    d.t(118, 28, domaine, "mono", 15, "ink2")
    ping = d.anim(kf(("0%", "transform:scale(1);opacity:.8"), ("70%,100%", "transform:scale(2.6);opacity:0")), 2.2, rang * .3, "ease-out", "center")
    d.add(f'<circle cx="{cw - 34}" cy="22" r="4" fill="{d.c("acc")}" class="{ping}"/><circle cx="{cw - 34}" cy="22" r="4" fill="{d.c("acc")}"/>')
    a = d.anim(kf(("0%,10%", "transform:translateY(0)"), ("48%,60%", f"transform:translateY(-{course:.0f}px)"), ("94%,100%", "transform:translateY(0)")),
               18, -rang * 2.3, "cubic-bezier(.45,0,.35,1)")
    d.add(f'<g clip-path="url(#i)"><image href="data:image/jpeg;base64,{b64}" x="1" y="44" width="{cw - 2}" height="{ih:.0f}" class="{a}" '
          f'preserveAspectRatio="none"/></g>')
    d.add(f'<line x1="0" y1="44" x2="{cw}" y2="44" stroke="{d.c("line")}"/><line x1="0" y1="{44 + img_h}" x2="{cw}" y2="{44 + img_h}" stroke="{d.c("line")}"/>')
    y = 44 + img_h + 22
    wp = puce(d, 24, y, typ, "mono", 13, "accbg", "acc", h=28, pad=11)
    if pile:
        d.t(24 + wp + 12, y + 19, pile, "mono", 14, "mute")
    zn = 28 if largeur(nom, "titre", 28) < cw - 48 else 21
    d.t(24, y + 68, nom, "titre", zn, "ink")
    for i, l in enumerate(lignes):
        d.t(24, y + 100 + i * lh, l, "texte", zt, "ink2")
    return d


def cartes(theme: str, num: str, fichier: str, titre: str, sous: str, items: list[tuple]) -> Doc:
    """Projets en cartes de texte, deux par ligne, chacune avec sa mini-animation."""
    cw, gap = (W - 20) / 2, 20
    nmax = max(len(couper(it[2], "texte", 16, cw - 48)) for it in items)
    ch = 128 + nmax * 23 + 34
    rangs = (len(items) + 1) // 2
    d = Doc(174 + rangs * (ch + gap), theme)
    y0 = entete(d, 0, num, fichier, titre, sous)
    for i, (typ, nom, desc, pile, *_, ill) in enumerate(items):
        x, y = (i % 2) * (cw + gap), y0 + (i // 2) * (ch + gap)
        d.r(x + 0.5, y + 0.5, cw - 1, ch - 1, rx=16, fill="card", stroke="line")
        puce(d, x + 24, y + 20, typ, "mono", 11, "accbg", "acc", h=24, pad=10)
        illus(d, ill, x + cw - 154, y + 18)
        place = cw - 48 - 140
        zn = 22 if largeur(nom, "titre", 22) < place else 18 if largeur(nom, "titre", 18) < place else 15
        d.t(x + 24, y + 80, nom, "titre", zn, "ink")
        paragraphe(d, x + 24, y + 124, desc, "texte", 16, "ink2", cw - 48, 23)
        d.t(x + 24, y + ch - 20, pile, "mono", 12, "mute")
    return d


# Le logo de chaque outil de la boîte à outils (quand la marque en a un dans outils/logos.json)
LOGO_DE = {"React": "react", "Next.js": "nextdotjs", "TypeScript": "typescript", "JavaScript": "javascript", "Tailwind CSS": "tailwindcss",
           "HTML": "html5", "CSS": "css", "GSAP": "gsap", "React Three Fiber": "threedotjs", "WordPress": "wordpress",
           "WooCommerce": "woocommerce", "Elementor": "elementor", "PrestaShop": "prestashop", "Node.js": "nodedotjs", "PHP": "php",
           "Laravel": "laravel", "MySQL": "mysql", "Supabase": "supabase", "GraphQL": "graphql", "Flutter": "flutter", "Android": "android",
           "Figma": "figma", "Yoast": "yoast", "Lighthouse": "lighthouse", "Webflow": "webflow", "Framer": "framer", "Notion": "notion",
           "Airtable": "airtable", "Make": "make", "Zapier": "zapier", "Python": "python", "Streamlit": "streamlit", "SQLite": "sqlite",
           "LangChain": "langchain", "Gemini": "googlegemini", "Claude Code": "claude", "Cursor": "cursor", "Copilot": "githubcopilot",
           "Git": "git", "GitHub Actions": "githubactions", "Vercel": "vercel", "Docker": "docker", "cPanel": "cpanel"}


def outils(theme: str) -> Doc:
    gx, maxx, ph, g = 200, W, 32, 8
    rangs = []
    for lab, _, puces_ in CONTENU["outils"]:
        lignes, x = 1, gx
        for p in puces_:
            w = largeur(fr(p), "texte", 15) + 26 + (22 if p in LOGO_DE else 0)
            if x + w > maxx:
                lignes, x = lignes + 1, gx
            x += w + g
        rangs.append(lignes)
    bande = 64
    d = Doc(174 + bande + sum(n * (ph + 10) + 22 for n in rangs), theme)
    y = entete(d, 0, "08", "outils.config.ts", "Boîte à outils", "Ce qui tourne en production, et ce que j'enseigne.")
    # un bandeau qui défile, comme sur un site
    tous = [p for _, _, ps in CONTENU["outils"] for p in ps]
    cid = d.uid("bd")
    d.defs.append(f'<clipPath id="{cid}"><rect x="0" y="{y}" width="{W}" height="44"/></clipPath>')
    largeur_rang = sum(largeur(fr(p), "mono", 13) + 26 + (22 if p in LOGO_DE else 0) + 10 for p in tous)
    defile = d.anim(kf(("0%", "transform:translateX(0)"), ("100%", f"transform:translateX(-{largeur_rang:.0f}px)")), 70, 0, "linear")
    d.add(f'<g clip-path="url(#{cid})"><g class="{defile}">')
    px = 0
    for tour in range(2):
        for p in tous:
            px += puce(d, px, y + 7, p, "mono", 13, "accbg", "acc", h=30, pad=13, ico=LOGO_DE.get(p)) + 10
    d.add("</g></g>")
    y += bande
    for (lab, _, puces_), n in zip(CONTENU["outils"], rangs):
        d.t(0, y + 21, lab, "mono", 12, "acc", ls=1.5)
        x, yy = gx, y
        for p in puces_:
            w = largeur(fr(p), "texte", 15) + 26 + (22 if p in LOGO_DE else 0)
            if x + w > maxx:
                x, yy = gx, yy + ph + 10
            puce(d, x, yy, p, "texte", 15, "card", "ink", h=ph, bord="line", ico=LOGO_DE.get(p))
            x += w + g
        y += n * (ph + 10) + 22
        d.add(f'<line x1="0" y1="{y - 11}" x2="{W}" y2="{y - 11}" stroke="{d.c("line")}" stroke-dasharray="2 4"/>')
    return d


def frise(theme: str, num: str, fichier: str, titre: str, sous: str, entrees: list[tuple]) -> Doc:
    """Parcours ou formation : la ligne se dessine, chaque étape apparaît, la plus récente bat comme un signal."""
    cx, tx, maxw = 196, 228, W - 228
    hauteurs = [70 + (len(couper(e[3], "texte", 15.5, maxw)) if e[3] else 0) * 22 + 26 for e in entrees]
    d = Doc(174 + sum(hauteurs) + 6, theme)
    y = entete(d, 0, num, fichier, titre, sous)
    long_ = sum(hauteurs) - 38
    trace = d.anim(kf(("0%", f"stroke-dashoffset:{long_:.0f}"), ("28%,100%", "stroke-dashoffset:0")), 14, 0, "ease-out")
    d.add(f'<line x1="{cx}" y1="{y + 8}" x2="{cx}" y2="{y + 8 + long_}" stroke="{d.c("line")}" stroke-width="2" '
          f'stroke-dasharray="{long_:.0f}" class="{trace}"/>')
    debut = y
    for i, (e, h) in enumerate(zip(entrees, hauteurs)):
        periode, poste, lieu, desc = e[:4]
        en_cours = "aujourd'hui" in periode
        if periode:
            d.t(0, y + 24, periode, "mono", 13.5, "acc" if en_cours else "ink2")
        part = (y - debut) / max(1, long_) * 28
        pop = d.anim(kf(("0%", "transform:scale(0)"), (f"{part:.0f}%", "transform:scale(0)"), (f"{part + 4:.0f}%,100%", "transform:scale(1)")),
                     14, 0, "cubic-bezier(.3,1.6,.5,1)", "center")
        if en_cours:
            ping = d.anim(kf(("0%", "transform:scale(1);opacity:.7"), ("75%,100%", "transform:scale(2.6);opacity:0")), 2.4, i * .5, "ease-out", "center")
            d.add(f'<circle cx="{cx}" cy="{y + 19}" r="8" fill="{d.c("acc")}" class="{ping}"/>')
        d.add(f'<circle cx="{cx}" cy="{y + 19}" r="{8 if en_cours else 6}" fill="{d.c("acc" if en_cours else "card2")}" '
              f'stroke="{d.c("acc")}" stroke-width="2.5" class="{pop}"/>')
        d.t(tx, y + 26, poste, "fort", 20, "ink")
        d.t(tx, y + 52, lieu, "texte", 16, "acc")
        if desc:
            paragraphe(d, tx, y + 80, desc, "texte", 15.5, "ink2", maxw, 22)
        y += h
    return d


def bouton(theme: str, cle: str, libelle: str, rang: int) -> Doc:
    bw = 270
    d = Doc(64, theme, bw)
    cid, gid = d.uid("bt"), d.uid("bg")
    d.defs.append(f'<clipPath id="{cid}"><rect x="1" y="1" width="{bw - 2}" height="62" rx="14"/></clipPath>'
                  f'<linearGradient id="{gid}" x1="0" x2="1"><stop offset="0" stop-color="{d.c("acc")}" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="{d.c("acc")}" stop-opacity=".18"/><stop offset="1" stop-color="{d.c("acc")}" stop-opacity="0"/></linearGradient>')
    d.r(1, 1, bw - 2, 62, rx=14, fill="card", stroke="line", extra=' stroke-width="2"')
    reflet = d.anim(kf(("0%,60%", "transform:translateX(-90px)"), ("100%", f"transform:translateX({bw + 20}px)")), 4.5, rang * .6)
    d.add(f'<g clip-path="url(#{cid})"><rect x="0" y="0" width="80" height="64" fill="url(#{gid})" class="{reflet}" transform="translate(-90 0)"/></g>')
    # les vrais logos : LinkedIn redessiné, Gmail et WhatsApp de simple-icons, le sigle Wiicode pour le site
    nom, couleur = {"linkedin": ("linkedin", "#FFFFFF"), "email": ("gmail", None), "whatsapp": ("whatsapp", None), "site": ("wiicode", None)}[cle]
    logo(d, nom, 34, 18, 28, couleur)
    d.t(78, 39, libelle, "fort", 20, "ink")
    pousse = d.anim(kf(("0%,100%", "transform:translateX(0)"), ("50%", "transform:translateX(5px)")), 1.6, rang * .2)
    d.add(f'<g class="{pousse}"><path d="M{bw - 58} 32 H{bw - 34} M{bw - 43} 23 L{bw - 34} 32 L{bw - 43} 41" fill="none" stroke="{d.c("acc")}" '
          f'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return d


def seul_entete(theme: str, num, fichier, titre, sous) -> Doc:
    d = Doc(174, theme)
    entete(d, 0, num, fichier, titre, sous)
    return d


FOND_PAGE = {"light": "#FFFFFF", "dark": "#0D1117"}  # le fond de la page GitHub : le cache de la frappe s'y fond


def frappe(theme: str) -> Doc:
    """Sous « Bonjour » : une invite › puis une phrase tapée lettre à lettre, gardée, effacée, et la suivante. Un cache
    couleur de page recule d'une lettre à la fois (steps) ; le curseur suit. Sans animation : la première phrase, entière."""
    phrases = CONTENU["frappe"]
    z, h, duree = 22, 56, 4.0 * len(phrases)
    d = Doc(h, theme)
    fond = FOND_PAGE[theme]
    clign = d.anim(kf(("0%,49%", "opacity:1"), ("50%,100%", "opacity:.15")), 1.0, 0, "steps(1,end)")
    for i, ph in enumerate(phrases):
        txt = fr(ph)
        lw = largeur(txt, "mono", z)
        x0 = (W - lw) / 2 + 14
        a, part = i / len(phrases) * 100, 100 / len(phrases)
        ecrit, garde, efface = a + part * .3, a + part * .78, a + part * .93
        vis = d.anim(kf((f"0%,{max(0, a - .01):.2f}%", "opacity:0"), (f"{a:.2f}%,{efface:.2f}%", "opacity:1"),
                        (f"{efface + .01:.2f}%,100%", "opacity:0")), duree, 0, "linear")
        d.add(f'<g class="{vis}" opacity="{1 if i == 0 else 0}">')
        d.t(x0 - 26, h / 2 + 8, "›", "mono", z, "acc")
        d.t(x0, h / 2 + 8, txt, "mono", z, "ink")
        cache = d.anim(kf((f"0%,{a:.2f}%", "transform:scaleX(1)"), (f"{ecrit:.2f}%,{garde:.2f}%", "transform:scaleX(0)"),
                          (f"{efface:.2f}%,100%", "transform:scaleX(1)")), duree, 0, f"steps({len(txt)},end)", "right")
        d.add(f'<rect x="{x0 - 1:.1f}" y="6" width="{lw + 4:.1f}" height="{h - 12}" fill="{fond}" class="{cache}" '
              f'transform="scale({0 if i == 0 else 1} 1)"/>')
        curseur = d.anim(kf((f"0%,{a:.2f}%", "transform:translateX(0)"), (f"{ecrit:.2f}%,{garde:.2f}%", f"transform:translateX({lw:.1f}px)"),
                            (f"{efface:.2f}%,100%", "transform:translateX(0)")), duree, 0, f"steps({len(txt)},end)")
        d.add(f'<g class="{curseur}" transform="translate({lw:.1f} 0)">'
              f'<rect x="{x0 + 3:.1f}" y="{h / 2 - 12:.1f}" width="3" height="26" rx="1" fill="{d.c("acc")}" class="{clign}"/></g>')
        d.add("</g>")
    return d


def badge(theme: str, etiquette: str, valeur: str, couleur: str, icone: str) -> Doc:
    """Un badge en deux parties, à la manière de shields.io : logo et étiquette sur la couleur de la marque, valeur à droite."""
    h = 30
    lw = 11 + 18 + 7 + largeur(etiquette, "mono", 11, 1.2) + 12
    vw = 12 + largeur(fr(valeur), "fort", 12.5) + 12
    d = Doc(h, theme, round(lw + vw))
    cid = d.uid("bd")
    d.defs.append(f'<clipPath id="{cid}"><rect width="{lw + vw:.1f}" height="{h}" rx="7"/></clipPath>')
    d.add(f'<g clip-path="url(#{cid})"><rect width="{lw:.1f}" height="{h}" fill="{couleur}"/>'
          f'<rect x="{lw:.1f}" width="{vw + 1:.1f}" height="{h}" fill="{d.c("badge")}"/></g>')
    logo(d, icone, 11, 6, 18, "#0A66C2" if icone == "linkedin" else "#FFFFFF", "#FFFFFF")
    d.t(36, 19.6, etiquette, "mono", 11, "#FFFFFF", ls=1.2)
    d.t(lw + 12, 19.8, valeur, "fort", 12.5, "badgetxt")
    return d


NOMS_PILE = {"tailwindcss": "Tailwind", "githubactions": "Actions", "googlegemini": "Gemini", "html5": "HTML"}


def pile(theme: str) -> Doc:
    """Le mur de logos : les outils de tous les jours, dans les couleurs de leur marque."""
    noms = CONTENU["pile"]
    par, g, th = 12, 8, 84
    tw = (W - (par - 1) * g) / par
    rangs = (len(noms) + par - 1) // par
    d = Doc(40 + rangs * (th + g) - g, theme)
    sous = "les outils que j'ouvre chaque jour, du code à la mise en ligne"
    d.t(0, 16, "MON ÉTABLI", "mono", 12, "acc", ls=1.5)
    d.t(W, 16, sous, "texte", 13, "mute", a="end")
    d.add(f'<line x1="{largeur("MON ÉTABLI", "mono", 12, 1.5) + 14:.0f}" y1="12" x2="{W - largeur(fr(sous), "texte", 13) - 14:.0f}" y2="12" '
          f'stroke="{d.c("line")}" stroke-dasharray="2 4"/>')
    for i, s in enumerate(noms):
        x, y = (i % par) * (tw + g), 40 + (i // par) * (th + g)
        d.r(x + .5, y + .5, tw - 1, th - 1, rx=14, fill="card", stroke="line")
        logo(d, s, x + tw / 2 - 15, y + 14, 30)
        d.t(x + tw / 2, y + 67, NOMS_PILE.get(s, LOGOS[s]["titre"]), "fort", 11, "ink2", a="middle")
    return d


def polices_direct():
    """Les polices des images servies en direct (direct/api) : sous-ensembles fixes, chiffres tabulaires pour l'horloge."""
    lettres = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789éèêëàâîïôûùçÉÈÊÀÂÎÔÛÇ’'·:;,./+−-–()" + NB + " ")
    jeux = {"titre": set("0123456789:+−- " + NB + " "), "texte": lettres, "fort": lettres, "mono": lettres}
    css = "".join(face(k, ch, ("kern", "liga", "calt", "tnum")) for k, ch in jeux.items()) + CLASSES + ".titre{font-variant-numeric:tabular-nums}"
    (RACINE / "direct" / "api" / "_polices.js").write_text(
        "// Généré par outils/fabriquer.py : ne pas modifier à la main.\nmodule.exports = { css: " + json.dumps(css) + " };\n",
        encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ README et aperçus
def image(nom: str, alt: str, largeur_px: str | None = None, local: str | None = None) -> str:
    l = f' width="{largeur_px}"' if largeur_px else ""
    if local:  # aperçu : une seule image, celle du thème voulu
        return f'<img alt="{escape(alt)}" src="assets/{nom}-{local}.svg"{l}>'
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{RAW}{nom}-dark.svg?v={V}">'
            f'<img alt="{escape(alt)}" src="{RAW}{nom}-light.svg?v={V}"{l}></picture>')


def vivant(nom: str, alt: str, local: str | None = None) -> str:
    """Une image servie en direct par Vercel (direct/api), dans le thème de GitHub."""
    if local:
        return f'<img alt="{escape(alt)}" src="{DIRECT}{nom}?theme={local}">'
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{DIRECT}{nom}?theme=dark">'
            f'<img alt="{escape(alt)}" src="{DIRECT}{nom}?theme=light"></picture>')


def nom_badge(etiquette: str) -> str:
    return "badge-" + re.sub(r"[^a-z]", "", etiquette.lower())


def details(resume: str, corps: str) -> str:
    return f"<details>\n<summary>{resume}</summary>\n\n{corps}\n\n</details>"


def readme(local: str | None = None) -> str:
    C = CONTENU
    K = C["dekkel"]
    im = lambda n, a, w=None: image(n, a, w, local)  # noqa: E731
    p = ["<!-- Généré par outils/fabriquer.py : modifier le script, pas ce fichier. -->", ""]
    p += [im("banniere", C["banniere"]["alt"]), "",
          vivant("heure", "Date et heure en direct : Dakar (GMT), Paris, Montréal et Dubaï", local), ""]
    noms = {"LINKEDIN": "LinkedIn", "E-MAIL": "E-mail", "WHATSAPP": "WhatsApp"}
    badges = []
    for etiq, val, _, _, lien in C["badges"]:
        img = im(nom_badge(etiq), f"{noms.get(etiq, etiq.capitalize())} : {val}")
        badges.append(f'<a href="{lien}">{img}</a>' if lien else img)
    p += ["<p>", *badges, "</p>", ""]
    # le haut se lit comme une lettre : du vrai texte à côté de scènes 3D réalistes (outils/scenes3d/pro/) ; le mur ouvre « Sites en ligne »
    # scène 3D : AVIF animé (léger) ; les navigateurs sans AVIF prennent l'image fixe en WebP ; « deux » : une version par thème
    src3d = lambda n, ext: f"assets/{n}.{ext}" if local else f"{RAW}{n}.{ext}?v={V}"  # noqa: E731

    def scene3d(n: str, a: str, w: str = "100%", deux: bool = False) -> str:
        clair, sombre = (f"{n}-clair", f"{n}-sombre") if deux else (n, "")
        if not (ASSETS / f"{clair}.avif").exists():   # scène pas encore rendue en AVIF : l'ancien WebP animé, seul
            return f'<img src="{src3d(clair, "webp")}" alt="{escape(a)}" width="{w}">'
        nuit = (f'<source media="(prefers-color-scheme: dark)" type="image/avif" srcset="{src3d(sombre, "avif")}">'
                f'<source media="(prefers-color-scheme: dark)" srcset="{src3d(sombre, "webp")}">') if deux else ""
        return (f'<picture>{nuit}<source type="image/avif" srcset="{src3d(clair, "avif")}">'
                f'<img src="{src3d(clair, "webp")}" alt="{escape(a)}" width="{w}"></picture>')
    gras = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", fr(s))  # noqa: E731
    p += ['<h2 align="center">Bonjour, moi c’est Phlorisse.</h2>', "",
          im("frappe", "Je construis des sites rapides et bien référencés ; j’analyse des données ; je pilote des projets web ; je forme "
                       "au web et au no-code ; j’automatise ce qui m’ennuie."), "", "### À propos", "",
          "<table><tr>",
          f'<td width="46%"><a href="https://{K["domaine"]}">{scene3d("anatomie", "Scène 3D : l’accueil de Dëkkël, mon application immobilière, se démonte en plaques de verre (structure, photo, design, textes) puis se rassemble", deux=True)}</a></td>',
          "<td>" + "".join(f"<p>{gras(x)}</p>" for x in C["apropos"]) + "</td>",
          "</tr></table>", "", details("English version", f"> {C['intro_en']}"), ""]
    p += [im("pile", "Mon établi : " + ", ".join(NOMS_PILE.get(s, LOGOS[s]["titre"]) for s in C["pile"])), ""]
    lien = lambda nom, url: f'<a href="{url}">{nom}</a>' if url else nom  # noqa: E731
    p += ["### En ce moment", "", "<table><tr>",
          "<td><ul>" + "".join(f"<li><b>{lien(n, u)}</b> — {fr(t)}</li>" for n, u, t, _ in C["maintenant"]) + "</ul></td>",
          f'<td width="46%">{scene3d("prismes", "Scène 3D : un panneau à prismes dont les lamelles pivotent en vague pour montrer mes trois projets du moment, Radar, le rapport du Scrapping (Promoteurs immobiliers, Ghana) puis Boum Party")}</td>',
          "</tr></table>", "", f"> {fr(C['devise'])}", "",
          details("English · right now", "\n".join(f"- **{n}** — {e}" for n, _, _, e in C["maintenant"]) + f"\n\n> {C['devise_en']}"), "",
          vivant("activite", "Activité GitHub des douze derniers mois, en direct : contributions, séries de jours et courbe par semaine", local), ""]
    p += [im("chiffres", "En chiffres : " + " ; ".join(f"{n} {t}" for n, t, _ in C["chiffres"])), "",
          details("En texte · English", "\n".join(f"- **{n}** {fr(t)}" for n, t, _ in C["chiffres"]) + "\n\n" +
                  "\n".join(f"- **{n.replace(' %', '%')}** {e}" for n, _, e in C["chiffres"])), ""]
    p += [im("services", "Ce que je livre : " + " ; ".join(s[0] for s in C["services"])), "",
          details("En texte · English",
                  "\n".join(f"- **{fr(s[0])}** — {fr(s[1])}" for s in C["services"]) + f"\n- **Et aussi** — {fr(C['aussi'])}\n\n" +
                  "\n".join(f"- **{s[4]}** — {s[5]}" for s in C["services"]) + f"\n- **Also** — {C['aussi_en']}"), ""]
    p += [f'<a href="https://{K["domaine"]}">{im("dekkel", "Dëkkël : " + K["desc"])}</a>', "",
          details("En texte · English",
                  f"**Dëkkël** · [{K['domaine']}](https://{K['domaine']}) — {fr(K['desc'])} " + fr(" ; ".join(K["points"])) + ". " +
                  fr(" · ".join(K["briques"])) + ".\n\n---\n\n" + K["desc_en"]), ""]
    B = C["boum"]
    p += [im("boum", "Boum Party, mon jeu mobile : " + B["desc"]), "",
          details("En texte · English", f"**Boum Party** — {fr(B['desc'])} " + fr(" ; ".join(B["points"])) + ". " +
                  fr(" · ".join(B["briques"])) + ".\n\n---\n\n" + B["desc_en"]), ""]
    p += [im("sites", "Sites en ligne"), "",
          f'<p align="center">{scene3d("mur", "Scène 3D : un mur de mes vraies réalisations, sites et applications, en trois rangées qui se balancent", "53%")}</p>', ""]
    vignettes = [f'<a href="https://{s[0]}">{im("site-" + s[0].replace(".", "-"), f"{s[1]} ({s[0]}) : {s[4]}", "49%")}</a>' for s in C["sites"]]
    for i in range(0, len(vignettes), 2):
        p += ["<p>", *vignettes[i:i + 2], "</p>", ""]
    p += [fr(f"**Aussi réalisés, aujourd'hui hors ligne :** {C['hors_ligne']}"), "",
          fr(f"**Maintenance :** {C['maintenance']}"), "",
          fr(f"**Applications :** {C['applis']}"), "",
          details("En texte · English",
                  "\n".join(f"- **{s[1]}** · [{s[0]}](https://{s[0]}) — {fr(s[5])}" for s in C["sites"]) + "\n\n---\n\n" +
                  "\n".join(f"- **{s[1]}** · [{s[0]}](https://{s[0]}) — {s[6]}" for s in C["sites"]) +
                  f"\n\n**Also built, now offline:** {C['hors_ligne_en']}\n\n**Maintenance:** {C['maintenance_en']}\n\n**Apps:** {C['applis_en']}"), ""]
    depot = lambda x, nom: f"[{nom}](https://github.com/magi22/{C['data_depots'][x[1]]})" if x[1] in C["data_depots"] else nom  # noqa: E731
    for cle, titre_fr in (("data", "Data et IA"), ("projets", "Projets et outils")):
        p += [im(cle, f"{titre_fr} : " + " ; ".join(f"{x[1]} ({x[3]})" for x in C[cle])), ""]
        if cle == "data":   # sous la carte : le code public et les démos, en un clic
            p += [fr("**Le code :** " + " · ".join(depot(x, x[1]) for x in C["data"] if x[1] in C["data_depots"]) +
                     " — **les démos :** " + " · ".join(f"[{n}]({u})" for n, u in C["data_demos"])), ""]
        p += [details("En texte · English",
                      "\n".join(f"- **{depot(x, fr(x[1]))}** · {x[3]} — {fr(x[2])}" for x in C[cle]) + "\n\n---\n\n" +
                      "\n".join(f"- **{depot(x, x[4])}** · {x[3]} — {x[5]}" for x in C[cle])), ""]
    p += [im("outils", "Boîte à outils : " + " ; ".join(f"{o[0].lower()} : {', '.join(o[2])}" for o in C["outils"])), "",
          details("En texte · English", "\n".join(f"- **{o[1]}** — {' · '.join(o[2])}" for o in C["outils"])), ""]
    p += [im("parcours", "Parcours, du plus récent au plus ancien"), "",
          details("En texte · English",
                  "\n".join(f"- **{e[0]}** · {fr(e[1])}, {e[2]} — {fr(e[3])}" for e in C["parcours"]) + "\n\n---\n\n" +
                  "\n".join(f"- **{e[4]}** · {e[5]}, {e[2]} — {e[6]}" for e in C["parcours"])), ""]
    p += [im("formation", "Formation"), "",
          details("En texte · English",
                  "\n".join(f"- {('**' + e[0] + '** · ') if e[0] else ''}{fr(e[1])}, {e[2]}{(' — ' + fr(e[3])) if e[3] else ''}" for e in C["formation"]) +
                  "\n\n---\n\n" +
                  "\n".join(f"- {('**' + e[0] + '** · ') if e[0] else ''}{e[4]}, {e[2]}{(' — ' + e[5]) if e[5] else ''}" for e in C["formation"])), ""]
    p += [im("contact", "Me joindre"), "", "<p>"]
    p += [f'<a href="{u}">{im("bouton-" + k, lib, "24%")}</a>' for k, lib, u, _ in C["contacts"]]
    p += ["</p>", "", fr(" · ".join(f"[{v}]({u})" for _, _, u, v in C["contacts"])), "",
          "<p><sub>" + fr("Profil fabriqué par un script : images SVG animées, vraies captures des sites et de "
                          "l'application, illustrations dessinées en code, horloge servie en direct, logos de simple-icons, polices Archivo, "
                          "Geist et Geist Mono. Thème clair et sombre suivant le réglage de GitHub.")
          + "</sub></p>", ""]
    # apostrophe courbe partout, aussi dans l'anglais et dans les textes des images (que escape() écrit &#x27;)
    return re.sub(r"(?<=[A-Za-zÀ-ÿ])(?:'|&#x27;)(?=[A-Za-zÀ-ÿ])", "’", "\n".join(p))


def apercu(theme: str) -> str:
    """Aperçu local, proche du rendu GitHub (largeur 880, polices système), sans rien envoyer en ligne."""
    corps = []
    for bloc in readme(local=theme).split("\n\n"):
        b = bloc.strip()
        if not b or b.startswith("<!--"):
            continue
        b = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", b)
        b = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', b)
        if b.startswith("### "):
            b = f"<h3>{b[4:]}</h3>"
        elif b.startswith("> "):
            b = f"<blockquote>{b[2:]}</blockquote>"
        elif b.startswith("- "):
            b = "<ul>" + "".join(f"<li>{l[2:]}</li>" for l in b.split("\n")) + "</ul>"
        elif b == "---":
            b = "<hr>"
        elif not b.startswith("<") or b.startswith("<b>"):
            b = f"<p>{b}</p>"
        corps.append(b)
    fond, texte, bord = ("#0d1117", "#e6edf3", "#30363d") if theme == "dark" else ("#ffffff", "#1f2328", "#d1d9e0")
    return (f'<!doctype html><html lang="fr"><meta charset="utf-8"><title>Aperçu {theme}</title><style>'
            f'body{{background:{fond};color:{texte};font:16px/1.5 -apple-system,"Segoe UI",Arial,sans-serif;margin:0}}'
            f'main{{max-width:880px;margin:32px auto;padding:32px;border:1px solid {bord};border-radius:8px}}'
            f'img{{max-width:100%;height:auto}}main>img,main>a>img{{display:block;margin:16px 0}}a{{color:#4493f8}}'
            f'blockquote{{margin:0;padding:0 1em;border-left:.25em solid {bord};color:#9198a1}}details{{margin:8px 0}}'
            f'summary{{cursor:pointer}}p{{margin:0 0 12px}}table{{border-collapse:collapse;display:block;width:max-content;max-width:100%}}td{{border:1px solid {bord};padding:6px 13px}}h2,h3{{margin:24px 0 16px}}p a img{{display:inline;vertical-align:top}}</style><main>{"".join(corps)}</main></html>')


def main():
    ASSETS.mkdir(exist_ok=True)
    for vieux in ASSETS.glob("*.svg"):
        vieux.unlink()  # les images sont toutes refaites : pas de fichier orphelin dans le dépôt
    C = CONTENU
    for theme in THEMES:
        images = {
            "banniere": (banniere(theme), C["banniere"]["alt"]),
            "chiffres": (chiffres(theme), "En chiffres"),
            "services": (services(theme), "Ce que je livre"),
            "dekkel": (dekkel(theme), "Dëkkël"),
            "sites": (seul_entete(theme, "05", "sites-en-ligne/", "Sites en ligne",
                                  "Vingt sites à visiter : cliquez sur une capture pour l'ouvrir."), "Sites en ligne"),
            "data": (cartes(theme, "06", "data/", "Data et IA", "Analyses, prédictions et tableaux de bord : le métier de Data Analyst.",
                            C["data"]), "Data et IA"),
            "projets": (cartes(theme, "07", "projets/", "Projets et outils",
                               "Les outils que je construis pour travailler plus vite, en équipe et pour les clients.", C["projets"]),
                        "Projets et outils"),
            "outils": (outils(theme), "Boîte à outils"),
            "parcours": (frise(theme, "09", "parcours.md", "Parcours", "Du plus récent au plus ancien.", C["parcours"]), "Parcours"),
            "formation": (frise(theme, "10", "formation.md", "Formation", "Diplômes et certifications.", C["formation"]), "Formation"),
            "contact": (seul_entete(theme, "11", "contact.vcf", "Me joindre", "Pour un site, une refonte, un audit SEO, des données ou une formation."),
                        "Me joindre"),
        }
        for rang, s in enumerate(C["sites"]):
            images[f"site-{s[0].replace('.', '-')}"] = (carte_site(theme, s, rang), f"{s[1]} ({s[0]})")
        for rang, (k, lib, _, _) in enumerate(C["contacts"]):
            images[f"bouton-{k}"] = (bouton(theme, k, lib, rang), lib)
        for etiq, val, coul, ico, _ in C["badges"]:
            images[nom_badge(etiq)] = (badge(theme, etiq, val, coul, ico), f"{etiq} : {val}")
        images["pile"] = (pile(theme), "Mon établi")
        images["frappe"] = (frappe(theme), "Ce que je fais")
        images["boum"] = (boum(theme), "Boum Party, mon jeu mobile")
        for nom, (doc, titre) in images.items():
            (ASSETS / f"{nom}-{theme}.svg").write_text(doc.svg(titre), encoding="utf-8", newline="\n")
        (RACINE / f"apercu-{theme}.html").write_text(apercu(theme), encoding="utf-8", newline="\n")
    (RACINE / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    polices_direct()
    tailles = sorted((p.stat().st_size // 1024, p.name) for p in ASSETS.glob("*.svg"))
    print(len(tailles), "images ;", sum(t for t, _ in tailles), "Ko au total ; la plus lourde :", tailles[-1])


if __name__ == "__main__":
    main()
