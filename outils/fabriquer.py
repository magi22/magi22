"""Fabrique le CV GitHub de Phlorisse : images SVG (thème clair et sombre), README.md et deux aperçus locaux.

Lancer depuis la racine du dépôt :  python outils/fabriquer.py
Le README est généré : on modifie ce script (CONTENU plus bas), jamais le README à la main.
Identité propre à Phlorisse : ardoise et bleu brume (sa palette « tranquille » de Radar), Archivo élargie pour les titres,
Geist et Geist Mono pour le texte ; le CV se lit comme un projet ouvert dans un éditeur (un onglet de fichier par partie),
avec la règle 375 / 768 / 1440 px des tests de chaque livraison. Polices sous licence OFL, rangées dans outils/polices/
(hors git) ; chaque SVG embarque seulement les lettres qu'il utilise.
Captures des sites : outils/captures.py (Playwright), JPEG dans outils/captures/.
Contenu tiré du CV de Phlorisse (Radar, donnees/profil.json) et de sa liste de sites : rien d'inventé.
"""
import base64
import io
import re
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

RACINE = Path(__file__).resolve().parent.parent
ASSETS = RACINE / "assets"
POL = Path(__file__).resolve().parent / "polices"
CAPTURES = Path(__file__).resolve().parent / "captures"
RAW = "https://raw.githubusercontent.com/magi22/magi22/main/assets/"
V = "4"  # à augmenter après une modification des images : GitHub garde les anciennes en cache
W = 1000
NB = " "

# ------------------------------------------------------------------ polices
FAM = {"titre": "T", "texte": "G", "fort": "GF", "mono": "M"}
SOURCES = {"titre": ("archivo.woff2", {"wght": 800, "wdth": 108}),
           "texte": ("geist.woff2", {"wght": 400}),
           "fort": ("geist.woff2", {"wght": 600}),
           "mono": ("geist-mono.woff2", {"wght": 500})}
POLICE, OCTETS = {}, {}
for _k, (_f, _axes) in SOURCES.items():
    _t = instancer.instantiateVariableFont(TTFont(POL / _f), _axes)
    _b = io.BytesIO()
    _t.flavor = None
    _t.save(_b)
    OCTETS[_k] = _b.getvalue()
    POLICE[_k] = TTFont(io.BytesIO(OCTETS[_k]))
REPLI = {"titre": "'Arial Black',sans-serif", "texte": "Arial,sans-serif", "fort": "Arial,sans-serif", "mono": "Consolas,monospace"}
CLASSES = "".join(f".{k}{{font-family:{FAM[k]},{REPLI[k]}}}" for k in FAM)


def fr(s: str) -> str:
    """Espaces insécables de la typographie française (avant : ; ! ? » % et après «)."""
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


def face(k: str, chars: set[str]) -> str:
    f = TTFont(io.BytesIO(OCTETS[k]))
    o = subset.Options()
    o.flavor = "woff2"
    o.layout_features = ["kern", "liga", "calt"]
    s = subset.Subsetter(o)
    s.populate(text="".join(sorted(chars)) + " ")
    s.subset(f)
    b = io.BytesIO()
    f.flavor = "woff2"
    f.save(b)
    return f"@font-face{{font-family:{FAM[k]};src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}"


# ------------------------------------------------------------------ thèmes : ardoise et bleu brume
THEMES = {
    "light": dict(card="#F3F5F8", card2="#FFFFFF", line="#D8DEE6", ink="#151B24", ink2="#3D4859", mute="#5A6576",
                  acc="#2E5E9E", accbg="#E2EAF5", chip="#E8ECF1", dot="#C4CCD6"),
    "dark": dict(card="#161A20", card2="#101317", line="#2B323C", ink="#E6EAEF", ink2="#B4BDC8", mute="#8F9AA7",
                 acc="#8EADD6", accbg="#1B293B", chip="#20262E", dot="#3A424D"),
}


class Doc:
    def __init__(self, h: float, theme: str, w: float = W):
        self.h, self.w, self.p, self.el, self.css = h, w, THEMES[theme], [], ""
        self.chars = {k: set() for k in FAM}

    def c(self, nom):
        return self.p.get(nom, nom)

    def t(self, x, y, txt, k="texte", z=16, c="ink", a="start", ls=0, cls=""):
        txt = fr(txt)
        self.chars[k].update(txt)
        attrs = f' text-anchor="{a}"' if a != "start" else ""
        attrs += f' letter-spacing="{ls}"' if ls else ""
        classe = f"{k} {cls}".strip()
        self.el.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{classe}" font-size="{z}" fill="{self.c(c)}"{attrs}>'
                       f'{escape(txt, quote=False)}</text>')

    def r(self, x, y, w, h, rx=0, fill="none", stroke=None, extra=""):
        s = f' stroke="{self.c(stroke)}"' if stroke else ""
        self.el.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{self.c(fill)}"{s}{extra}/>')

    def add(self, brut: str):
        self.el.append(brut)

    def svg(self, titre: str) -> str:
        polices = "".join(face(k, ch) for k, ch in self.chars.items() if ch)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h:.0f}" viewBox="0 0 {self.w} {self.h:.0f}" '
                f'role="img" aria-label="{escape(titre)}"><title>{escape(titre)}</title>'
                f'<style>{polices}{CLASSES}{self.css}</style>{"".join(self.el)}</svg>')


# ------------------------------------------------------------------ motifs communs
def points(d: Doc, x, y):
    """Les trois points d'une fenêtre, en gris : ni rouge ni vert, la page reste tranquille."""
    for i in range(3):
        d.add(f'<circle cx="{x + i * 17}" cy="{y}" r="5" fill="{d.c("dot")}"/>')


def regle(d: Doc, y: float):
    """La règle des largeurs d'écran testées à chaque livraison : 375, 768, 1440 px."""
    d.add(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{d.c("line")}" stroke-width="1"/>')
    for i in range(0, 1441, 40):
        x = min(i / 1440 * W, W - 0.5)
        d.add(f'<line x1="{x:.1f}" y1="{y}" x2="{x:.1f}" y2="{y + 6}" stroke="{d.c("line")}" stroke-width="1"/>')
    for v in (375, 768, 1440):
        x = min(v / 1440 * W, W - 1)
        d.add(f'<line x1="{x:.1f}" y1="{y - 6}" x2="{x:.1f}" y2="{y + 12}" stroke="{d.c("acc")}" stroke-width="2"/>')
        d.t(x - 6 if v == 1440 else x + 6, y - 6, f"{v} px", "mono", 11, "mute", a="end" if v == 1440 else "start")


def entete(d: Doc, y: float, num: str, fichier: str, titre: str, sous: str) -> float:
    """Un onglet de fichier, comme dans l'éditeur : chaque partie du CV est un fichier du projet."""
    lab = f"{num}  {fichier}"
    tw = largeur(lab, "mono", 13) + 54
    d.add(f'<path d="M0 {y + 36} V{y + 8} Q0 {y} 8 {y} H{tw - 8} Q{tw} {y} {tw} {y + 8} V{y + 36}" fill="{d.c("card")}" stroke="{d.c("line")}"/>')
    d.add(f'<line x1="{tw}" y1="{y + 36}" x2="{W}" y2="{y + 36}" stroke="{d.c("line")}"/>')
    d.add(f'<rect x="1" y="{y + 34}" width="{tw - 2}" height="3" fill="{d.c("card")}"/>')
    d.add(f'<rect x="14" y="{y + 14}" width="9" height="9" rx="2" fill="{d.c("acc")}"/>')
    d.t(32, y + 23, lab, "mono", 13, "ink2")
    d.t(0, y + 90, titre, "titre", 38, "ink")
    d.t(0, y + 122, sous, "texte", 18, "mute")
    regle(d, y + 150)
    return y + 174


def puce(d: Doc, x, y, txt, k="mono", z=13, fond="chip", c="ink2", h=30, pad=13, bord=None) -> float:
    w = largeur(fr(txt), k, z) + 2 * pad
    d.r(x, y, w, h, rx=h / 2 if bord is None else 8, fill=fond, stroke=bord)
    d.t(x + pad, y + h / 2 + z * 0.36, txt, k, z, c)
    return w


def paragraphe(d: Doc, x, y, txt, k="texte", z=16, c="ink2", maxw=400, lh=23) -> float:
    lignes = couper(txt, k, z, maxw)
    for i, ligne in enumerate(lignes):
        d.t(x, y + i * lh, ligne, k, z, c)
    return y + len(lignes) * lh


# ------------------------------------------------------------------ contenu (FR d'abord, EN dans les blocs dépliants)
NOM = ("Mario-Giovani", "ADUAYI-AKUE")
CONTENU = {
    "banniere": {
        "kicker": "PHLORISSE · DAKAR, SÉNÉGAL",
        "role": "Développeur Front-End & Data Analyst",
        "poste": "Formateur · chef de projet digital chez Wiicode",
        "phrase": "Des sites rapides, bien référencés, et des données qui aident à décider ; et j'apprends aux autres à les construire.",
        "alt": ("Mario-Giovani ADUAYI-AKUE, dit Phlorisse : développeur Front-End et Data Analyst, formateur, chef de projet digital "
                "chez Wiicode, à Dakar (Sénégal)."),
    },
    # Le nom, les métiers et la ville en texte (pas seulement dans les images) : c'est ce que Google et les IA lisent.
    "intro": ("Je suis Mario-Giovani ADUAYI-AKUE, dit Phlorisse, développeur Front-End et Data Analyst à Dakar, au Sénégal. "
              "Je conçois des sites et des applications web rapides, lisibles sur mobile et bien référencés, et je transforme les "
              "données en analyses et en tableaux de bord utiles. Chez Wiicode, je pilote les projets et j'encadre les plus jeunes ; "
              "à côté, je forme étudiants et professionnels au web et au no-code."),
    "intro_en": ("I am Mario-Giovani ADUAYI-AKUE, known as Phlorisse, a Front-End developer and Data Analyst based in Dakar, Senegal. "
                 "I design fast, mobile-friendly, search-optimised websites and web apps, and I turn data into useful analyses and "
                 "dashboards. At Wiicode I lead the projects and mentor the juniors; on the side, I train students and professionals "
                 "in web development and no-code."),
    "chiffres": [
        ("7+", "ans à concevoir et livrer des sites et des applications", "years designing and shipping websites and applications"),
        ("28", "sites livrés depuis 2018, dont 16 en ligne à visiter ci-dessous", "websites shipped since 2018, 16 of them live below"),
        ("16", "juniors et alternants encadrés : revue de code, mentorat, ateliers", "juniors and interns mentored: code review, coaching, workshops"),
        ("10+", "clients pilotés chez Wiicode : sites, applications métiers, CRM", "clients led at Wiicode: websites, business apps, CRM"),
        ("90+", "de score Lighthouse sur les projets clés, contre 60 à 70 au départ", "Lighthouse score on key projects, up from 60–70"),
        ("−30 %", "de temps de livraison, environ, grâce aux outils d'IA dans l'équipe", "delivery time, roughly, thanks to AI tools in the team's workflow"),
    ],
    "services": [
        ("Sites premium en Next.js", "Rapides, multilingues, animés avec retenue : GSAP, Motion, 3D, thème clair et sombre.",
         ["Next.js", "React", "TypeScript", "Tailwind"],
         "Premium Next.js websites", "Fast, multilingual, tastefully animated: GSAP, Motion, 3D, light and dark themes."),
        ("WordPress & WooCommerce", "Thèmes enfants, plugins et blocs sur mesure ; paiements Stripe, PayPal et mobile money.",
         ["WordPress", "WooCommerce", "Elementor", "PHP"],
         "WordPress & WooCommerce", "Child themes, custom plugins and blocks; Stripe, PayPal and mobile money payments."),
        ("Référencement Google et IA", "Audit SEO noté sur 100, données structurées, Web Vitals, visibilité dans ChatGPT, Perplexity et Gemini.",
         ["SEO", "Schema", "Lighthouse", "llms.txt"],
         "Google and AI search visibility", "SEO audit scored out of 100, structured data, Web Vitals, visibility in ChatGPT, Perplexity and Gemini."),
        ("Data et tableaux de bord", "Analyse et visualisation de données, tableaux de bord interactifs, modèles de prédiction : des chiffres qui aident à décider.",
         ["Python", "Streamlit", "Machine learning", "Next.js"],
         "Data and dashboards", "Data analysis and visualisation, interactive dashboards, predictive models: numbers that help decide."),
        ("Collecte et automatisation", "Collecte automatisée de données web, chatbots sur le site, WhatsApp, Telegram et SMS, rapports Excel et PDF.",
         ["Python", "Playwright", "Chatbots", "Excel"],
         "Data collection and automation", "Automated web data collection, chatbots on websites, WhatsApp, Telegram and SMS, Excel and PDF reports."),
        ("Formation web et no-code", "Étudiants, freelances, porteurs de projet : on apprend en construisant un vrai site, avec un suivi individuel.",
         ["WordPress", "Webflow", "Framer", "Bubble"],
         "Web and no-code training", "Students, freelancers, founders: we learn by building a real website, with one-to-one follow-up."),
    ],
    "aussi": ("Back-offices avec rôles et permissions, applications mobiles en Flutter, pages légales conformes (Sénégal, OHADA, "
              "France, Canada)."),
    "aussi_en": "Back-offices with roles and permissions, Flutter mobile apps, compliant legal pages (Senegal, OHADA, France, Canada).",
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
                   "Ideal Groupe, Wiicar, 221 Care Sale."),
    "applis": ("Plat du Jour (foodtech mobile-first, Next.js), Easy School (SaaS éducatif, Next.js), TheCyrcle (location premium), "
               "Gueye Real Estate (promoteur immobilier, Next.js), Kilama Shoes et E-cantine, Direct Colis (logistique), "
               "Hypnotime (Paris)."),
    "applis_en": ("Plat du Jour (mobile-first foodtech, Next.js), Easy School (education SaaS, Next.js), TheCyrcle (premium rentals), "
                  "Gueye Real Estate (real estate developer, Next.js), Kilama Shoes and E-cantine, Direct Colis (logistics), "
                  "Hypnotime (Paris)."),
    # (type, nom, ce qu'il fait, pile, nom anglais, ce qu'il fait en anglais) — le métier de Data Analyst
    "data": [
        ("PRÉDICTION", "Attrition client", "Un réseau de neurones prédit le départ des clients ; les résultats sont présentés dans une application Streamlit.",
         "Python · Streamlit", "Customer churn", "A neural network predicts which customers will leave; results shown in a Streamlit app."),
        ("DEEP LEARNING", "Santé des batteries", "Prédiction de l'état de santé de batteries à partir de leurs mesures.",
         "Python · deep learning", "Battery health", "Predicting the state of health of batteries from their measurements."),
        ("VISUALISATION", "Données bancaires", "Analyse et visualisation de données du secteur bancaire sénégalais.",
         "Python", "Banking data", "Analysis and visualisation of Senegal's banking sector data."),
        ("TABLEAUX DE BORD", "Tableaux de bord interactifs", "Projet de fin d'études du Master Big Data : visualisation de données en Next.js et React.",
         "Next.js · React", "Interactive dashboards", "Big Data master's final project: data visualisation in Next.js and React."),
        ("IA", "Chatbot de service client", "Assistant de service client pour un opérateur télécom sénégalais.",
         "LangChain · Gemini · Streamlit", "Customer service chatbot", "Customer service assistant for a Senegalese telecom operator."),
        ("COLLECTE", "Annuaire des promoteurs immobiliers", "Promoteurs de 10 pays collectés, classés et illustrés, livrés en Excel et en PDF.",
         "Python · Playwright", "Real estate developers directory", "Developers from 10 countries collected, ranked and illustrated, delivered as Excel and PDF."),
    ],
    # Projets et outils construits pour le travail (dépôts privés : aucun lien publié)
    "projets": [
        ("OUTIL", "Radar", "Repère chaque matin les offres ouvertes, les note sur 100, suit les candidatures et prépare CV, lettres, relances et devis.",
         "Next.js · SQLite", "Radar", "Spots open offers every morning, scores them out of 100, tracks applications and drafts CVs, letters, follow-ups and quotes."),
        ("MOTEUR", "Scrapping", "Lit n'importe quel site et liste les structures d'un secteur dans un pays : contacts, audit du site, captures, rapports.",
         "Python · Playwright · Scrapling", "Scrapping", "Reads any website and lists the organisations of a sector in a country: contacts, site audit, screenshots, reports."),
        ("IA", "Chatbots multicanaux", "Un assistant qui répond seul sur le site, WhatsApp, Telegram et par SMS, avec une IA gratuite.",
         "Node.js · Hono", "Multichannel chatbots", "An assistant that answers on its own on the website, WhatsApp, Telegram and SMS, with a free AI."),
        ("MÉTHODE", "Wiicode Atelier", "Méthode et modèle de site premium : un nouveau site client prêt en une commande.",
         "Next.js · Tailwind · GSAP", "Wiicode Atelier", "Method and premium website template: a new client site ready in one command."),
        ("PRODUIT", "Sargal", "Page de présentation du CRM SaaS multi-entreprises de Wiicode, en 3D.",
         "Next.js · React Three Fiber", "Sargal", "Product page of Wiicode's multi-company SaaS CRM, in 3D."),
        ("PROSPECTION", "Mailing", "Boîte à outils de prospection conforme : modèles d'e-mails, formules de vente, règles de la loi sénégalaise.",
         "Python", "Mailing", "Compliant prospecting toolkit: email templates, sales formulas, Senegalese law rules."),
    ],
    "outils": [
        ("FRONT-END", "Front-end", ["React", "Next.js", "TypeScript", "JavaScript", "Tailwind CSS", "HTML", "CSS", "GSAP", "Motion", "React Three Fiber"]),
        ("WORDPRESS", "WordPress & e-commerce", ["WordPress", "WooCommerce", "Gutenberg", "Elementor", "Divi", "Bricks", "PrestaShop"]),
        ("BACK-END", "Back-end & data", ["Node.js", "PHP", "Laravel", "MySQL", "REST", "GraphQL", "NextAuth"]),
        ("MOBILE", "Mobile", ["Flutter"]),
        ("DESIGN", "Design", ["Figma", "Illustrator", "Photoshop", "Design system", "Accessibilité"]),
        ("SEO", "SEO & performance", ["Yoast", "RankMath", "Schema", "Web Vitals", "Lighthouse", "llms.txt"]),
        ("NO-CODE", "No-code (taught)", ["Webflow", "Framer", "Bubble", "Notion", "Airtable", "Make", "Zapier"]),
        ("DATA", "Data", ["Python", "Streamlit", "Machine learning", "Deep learning", "Visualisation de données", "SQLite", "Excel"]),
        ("IA & COLLECTE", "AI & collection", ["LangChain", "Gemini", "Playwright", "Scrapling", "Claude Code", "Cursor", "Copilot"]),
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


# ------------------------------------------------------------------ images
def banniere(theme: str) -> Doc:
    b = CONTENU["banniere"]
    d = Doc(500, theme)
    d.r(0.5, 0.5, W - 1, 499, rx=24, fill="card", stroke="line")
    # la barre de l'éditeur : le CV est un fichier ouvert
    points(d, 28, 23)
    d.t(84, 27, "magi22 / README.md", "mono", 12, "mute")
    d.add(f'<line x1="0" y1="46" x2="{W}" y2="46" stroke="{d.c("line")}"/>')
    x0 = 52
    d.t(x0, 104, b["kicker"], "mono", 14, "acc", ls=2)
    z = min(80, 570 / max(largeur(n, "titre", 1) for n in NOM))
    d.t(x0, 126 + z * 0.84, NOM[0], "titre", z, "ink")
    d.t(x0, 126 + z * 1.84, NOM[1], "titre", z, "ink")
    y = 126 + z * 1.84 + 54
    d.t(x0, y, b["role"], "fort", 22, "ink")
    d.t(x0, y + 30, b["poste"], "texte", 19, "acc")
    paragraphe(d, x0, y + 70, b["phrase"], "texte", 17, "mute", 540, 25)

    # Le téléphone : une page qui passe de la maquette au site, bloc par bloc (le métier, en une image).
    px, py, pw, ph = 748, 92, 196, 372
    d.add(f'<line x1="{px}" y1="72" x2="{px + pw}" y2="72" stroke="{d.c("acc")}" stroke-width="1.5"/>'
          f'<line x1="{px}" y1="66" x2="{px}" y2="78" stroke="{d.c("acc")}" stroke-width="1.5"/>'
          f'<line x1="{px + pw}" y1="66" x2="{px + pw}" y2="78" stroke="{d.c("acc")}" stroke-width="1.5"/>')
    d.r(px + pw / 2 - 30, 63, 60, 18, rx=9, fill="card")
    d.t(px + pw / 2, 76, "375 px", "mono", 11, "acc", a="middle")
    d.r(px, py, pw, ph, rx=30, fill="card2", stroke="line", extra=' stroke-width="2"')
    d.r(px + pw / 2 - 28, py + 12, 56, 8, rx=4, fill="chip")
    ix, iy, iw = px + 16, py + 34, pw - 32
    blocs = [  # (x, y, w, h, rx, couleur)
        (ix, iy, iw, 16, 6, "chip"),
        (ix + 6, iy + 34, iw - 30, 16, 4, "ink"),
        (ix + 6, iy + 56, iw - 70, 16, 4, "ink"),
        (ix + 6, iy + 82, iw - 20, 7, 3, "mute"),
        (ix + 6, iy + 95, iw - 44, 7, 3, "mute"),
        (ix + 6, iy + 114, 78, 26, 13, "acc"),
        (ix, iy + 154, iw, 80, 10, "accbg"),
        (ix, iy + 246, iw / 2 - 5, 66, 10, "chip"),
        (ix + iw / 2 + 5, iy + 246, iw / 2 - 5, 66, 10, "chip"),
    ]
    css = []
    for i, (x, y_, w, h, rx, col) in enumerate(blocs):
        d.r(x, y_, w, h, rx=rx, fill="none", stroke="line", extra=' stroke-dasharray="4 3"')
        d.r(x, y_, w, h, rx=rx, fill=col, extra=f' class="f f{i}"')
        p = 3 + i * 4  # la page se monte en 4 s, reste complète 5 s, puis recommence
        css.append(f"@keyframes k{i}{{0%,{p}%{{opacity:0}}{p + 4}%,90%{{opacity:1}}97%,100%{{opacity:0}}}}.f{i}{{animation:k{i} 10s infinite}}")
    d.add(f'<circle cx="{ix + iw - 34}" cy="{iy + 180}" r="12" fill="{d.c("acc")}" class="f f6"/>')
    # L'anneau Lighthouse : 90+ (chiffre du CV, projets clés).
    cx, cy, rr = 706, 386, 40
    circ = 2 * 3.14159 * rr
    fin = circ * 0.08
    d.add(f'<circle cx="{cx}" cy="{cy}" r="{rr + 14}" fill="{d.c("card")}" stroke="{d.c("line")}"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="none" stroke="{d.c("chip")}" stroke-width="8"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="none" stroke="{d.c("acc")}" stroke-width="8" stroke-linecap="round" '
          f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{fin:.1f}" transform="rotate(-90 {cx} {cy})" class="arc"/>')
    d.t(cx, cy + 9, "90+", "titre", 24, "ink", a="middle", cls="n")
    d.t(cx, cy + rr + 34, "LIGHTHOUSE", "mono", 11, "mute", a="middle", ls=1.5)
    css.append(f"@keyframes arc{{0%,38%{{stroke-dashoffset:{circ:.1f}}}50%,90%{{stroke-dashoffset:{fin:.1f}}}97%,100%{{stroke-dashoffset:{circ:.1f}}}}}"
               f".arc{{animation:arc 10s infinite ease-out}}"
               f"@keyframes n{{0%,46%{{opacity:0}}50%,90%{{opacity:1}}97%,100%{{opacity:0}}}}.n{{animation:n 10s infinite}}"
               f"@media (prefers-reduced-motion:reduce){{.f,.n{{animation:none!important;opacity:1}}.arc{{animation:none!important}}}}")
    d.css = "".join(css)
    return d


def chiffres(theme: str) -> Doc:
    d = Doc(174 + 2 * 172 + 20, theme)
    y0 = entete(d, 0, "01", "chiffres.json", "En chiffres", "Ce que disent les projets livrés, pas des promesses.")
    tw = (W - 40) / 3
    for i, (n, fr_, _) in enumerate(CONTENU["chiffres"]):
        x, y = (i % 3) * (tw + 20), y0 + (i // 3) * 192
        d.r(x + 0.5, y + 0.5, tw - 1, 171, rx=16, fill="card", stroke="line")
        d.add(f'<rect x="{x + 0.5}" y="{y + 20}" width="3" height="56" fill="{d.c("acc")}"/>')
        d.t(x + 26, y + 70, n, "titre", 46, "acc")
        paragraphe(d, x + 26, y + 110, fr_, "texte", 16, "ink2", tw - 52, 22)
    return d


def services(theme: str) -> Doc:
    lignes_aussi = couper(CONTENU["aussi"], "texte", 16, W - 150)
    hb = 40 + len(lignes_aussi) * 23
    rangs = (len(CONTENU["services"]) + 1) // 2
    d = Doc(174 + rangs * 256 + 22 + hb, theme)
    y0 = entete(d, 0, "02", "services.tsx", "Ce que je livre", "Six métiers, une même exigence : rapide, lisible, utile.")
    cw = (W - 20) / 2
    balises = ["Site", "Boutique", "Seo", "Data", "Collecte", "Formation"]
    for i, (titre, desc, puces, *_) in enumerate(CONTENU["services"]):
        x, y = (i % 2) * (cw + 20), y0 + (i // 2) * 256
        d.r(x + 0.5, y + 0.5, cw - 1, 235, rx=16, fill="card", stroke="line")
        d.t(x + 28, y + 40, f"<{balises[i]} />", "mono", 13, "acc")
        d.t(x + 28, y + 82, titre, "titre", 24, "ink")
        paragraphe(d, x + 28, y + 116, desc, "texte", 16, "ink2", cw - 56, 23)
        px = x + 28
        for p in puces:
            px += puce(d, px, y + 235 - 52, p) + 8
    yb = y0 + rangs * 256 + 2
    d.r(0.5, yb + 0.5, W - 1, hb - 1, rx=14, fill="accbg")
    d.t(28, yb + 32, "ET AUSSI", "mono", 12, "acc", ls=1.5)
    for i, l in enumerate(lignes_aussi):
        d.t(122, yb + 32 + i * 23, l, "texte", 16, "ink")
    return d


def carte_site(theme: str, site: tuple) -> Doc:
    """Un site en ligne : sa vraie capture dans une fenêtre de navigateur, puis son nom et ce qu'il fait."""
    domaine, nom, typ, pile, court = site[:5]
    cw, img_h, zt, lh = 600, 375, 19, 26  # affichée à moitié de largeur : texte plus grand que dans les autres images
    lignes = couper(court, "texte", zt, cw - 48)
    nmax = max(len(couper(s[4], "texte", zt, cw - 48)) for s in CONTENU["sites"])  # toutes les cartes à la même hauteur
    h = 44 + img_h + 22 + 100 + (nmax - 1) * lh + 28
    d = Doc(h, theme, cw)
    jpg = base64.b64encode((CAPTURES / f"{domaine}.jpg").read_bytes()).decode()
    d.add(f'<clipPath id="c"><rect x="1" y="1" width="{cw - 2}" height="{h - 2}" rx="15"/></clipPath>')
    d.r(0.5, 0.5, cw - 1, h - 1, rx=16, fill="card", stroke="line")
    points(d, 22, 22)
    d.r(84, 10, cw - 104, 24, rx=12, fill="card2", stroke="line")
    d.add(f'<path d="M100 20 v-3 a4 4 0 0 1 8 0 v3" fill="none" stroke="{d.c("mute")}" stroke-width="1.6"/>'
          f'<rect x="98" y="20" width="12" height="9" rx="2" fill="{d.c("mute")}"/>')
    d.t(118, 28, domaine, "mono", 15, "ink2")
    d.add(f'<g clip-path="url(#c)"><image href="data:image/jpeg;base64,{jpg}" x="1" y="44" width="{cw - 2}" height="{img_h}" '
          f'preserveAspectRatio="xMidYMin slice"/></g>')
    d.add(f'<line x1="0" y1="44" x2="{cw}" y2="44" stroke="{d.c("line")}"/><line x1="0" y1="{44 + img_h}" x2="{cw}" y2="{44 + img_h}" stroke="{d.c("line")}"/>')
    y = 44 + img_h + 22
    w = puce(d, 24, y, typ, "mono", 13, "accbg", "acc", h=28, pad=11)
    if pile:
        d.t(24 + w + 12, y + 19, pile, "mono", 14, "mute")
    zn = 28 if largeur(nom, "titre", 28) < cw - 48 else 21
    d.t(24, y + 68, nom, "titre", zn, "ink")
    for i, l in enumerate(lignes):
        d.t(24, y + 100 + i * lh, l, "texte", zt, "ink2")
    return d


def cartes(theme: str, num: str, fichier: str, titre: str, sous: str, items: list[tuple]) -> Doc:
    """Projets en cartes de texte, deux par ligne, toutes à la même hauteur : type, nom, ce qu'il fait, pile."""
    cw, gap = (W - 20) / 2, 20
    nmax = max(len(couper(it[2], "texte", 16, cw - 56)) for it in items)
    ch = 164 + (nmax - 1) * 23
    rangs = (len(items) + 1) // 2
    d = Doc(174 + rangs * (ch + gap), theme)
    y0 = entete(d, 0, num, fichier, titre, sous)
    for i, (typ, nom, desc, pile, *_) in enumerate(items):
        x, y = (i % 2) * (cw + gap), y0 + (i // 2) * (ch + gap)
        d.r(x + 0.5, y + 0.5, cw - 1, ch - 1, rx=16, fill="card", stroke="line")
        puce(d, x + 24, y + 20, typ, "mono", 11, "accbg", "acc", h=24, pad=10)
        d.t(x + 24, y + 78, nom, "titre", 22 if largeur(nom, "titre", 22) < cw - 48 else 18, "ink")
        paragraphe(d, x + 24, y + 106, desc, "texte", 16, "ink2", cw - 48, 23)
        d.t(x + 24, y + ch - 20, pile, "mono", 12, "mute")
    return d


def outils(theme: str) -> Doc:
    gx, maxx, ph, g = 200, W, 32, 8
    rangs = []
    for lab, _, puces in CONTENU["outils"]:
        lignes, x = 1, gx
        for p in puces:
            w = largeur(fr(p), "texte", 15) + 26
            if x + w > maxx:
                lignes, x = lignes + 1, gx
            x += w + g
        rangs.append(lignes)
    d = Doc(174 + sum(n * (ph + 10) + 22 for n in rangs), theme)
    y = entete(d, 0, "06", "outils.config.ts", "Boîte à outils", "Ce qui tourne en production, et ce que j'enseigne.")
    for (lab, _, puces), n in zip(CONTENU["outils"], rangs):
        d.t(0, y + 21, lab, "mono", 12, "acc", ls=1.5)
        x, yy = gx, y
        for p in puces:
            w = largeur(fr(p), "texte", 15) + 26
            if x + w > maxx:
                x, yy = gx, yy + ph + 10
            puce(d, x, yy, p, "texte", 15, "card", "ink", h=ph, bord="line")
            x += w + g
        y += n * (ph + 10) + 22
        d.add(f'<line x1="0" y1="{y - 11}" x2="{W}" y2="{y - 11}" stroke="{d.c("line")}" stroke-dasharray="2 4"/>')
    return d


def frise(theme: str, num: str, fichier: str, titre: str, sous: str, entrees: list[tuple]) -> Doc:
    """Parcours ou formation, écrits comme un historique de commits : la date, le point, ce qui a été livré."""
    cx, tx, maxw = 196, 228, W - 228
    hauteurs = [70 + (len(couper(e[3], "texte", 15.5, maxw)) if e[3] else 0) * 22 + 26 for e in entrees]
    d = Doc(174 + sum(hauteurs) + 6, theme)
    y = entete(d, 0, num, fichier, titre, sous)
    d.add(f'<line x1="{cx}" y1="{y + 8}" x2="{cx}" y2="{y + sum(hauteurs) - 30}" stroke="{d.c("line")}" stroke-width="2"/>')
    for e, h in zip(entrees, hauteurs):
        periode, poste, lieu, desc = e[:4]
        en_cours = "aujourd'hui" in periode
        if periode:
            d.t(0, y + 24, periode, "mono", 13.5, "acc" if en_cours else "ink2")
        d.add(f'<circle cx="{cx}" cy="{y + 19}" r="{8 if en_cours else 6}" fill="{d.c("acc" if en_cours else "card2")}" '
              f'stroke="{d.c("acc")}" stroke-width="2.5"/>')
        d.t(tx, y + 26, poste, "fort", 20, "ink")
        d.t(tx, y + 52, lieu, "texte", 16, "acc")
        if desc:
            paragraphe(d, tx, y + 80, desc, "texte", 15.5, "ink2", maxw, 22)
        y += h
    return d


def bouton(theme: str, cle: str, libelle: str) -> Doc:
    bw = 270
    d = Doc(64, theme, bw)
    d.r(1, 1, bw - 2, 62, rx=14, fill="card", stroke="line", extra=' stroke-width="2"')
    icones = {
        "linkedin": '<rect x="34" y="18" width="28" height="28" rx="6" fill="{a}"/><text x="48" y="39" text-anchor="middle" font-size="17" class="fort" fill="{b}">in</text>',
        "email": '<rect x="34" y="20" width="30" height="22" rx="4" fill="none" stroke="{a}" stroke-width="2.5"/><path d="M36 23 L49 33 L62 23" fill="none" stroke="{a}" stroke-width="2.5" stroke-linejoin="round"/>',
        "whatsapp": '<circle cx="48" cy="31" r="14" fill="none" stroke="{a}" stroke-width="2.5"/><path d="M37 44 L39 37" stroke="{a}" stroke-width="2.5" stroke-linecap="round"/><path d="M43 26 q1 7 9 10" fill="none" stroke="{a}" stroke-width="2.5" stroke-linecap="round"/>',
        "site": '<circle cx="48" cy="32" r="14" fill="none" stroke="{a}" stroke-width="2.5"/><ellipse cx="48" cy="32" rx="6" ry="14" fill="none" stroke="{a}" stroke-width="2"/><line x1="34" y1="32" x2="62" y2="32" stroke="{a}" stroke-width="2"/>',
    }
    if cle == "linkedin":
        d.chars["fort"].update("in")
    d.add(icones[cle].format(a=d.c("acc"), b=d.c("card")))
    d.t(80, 39, libelle, "fort", 20, "ink")
    d.add(f'<path d="M{bw - 58} 32 H{bw - 34} M{bw - 43} 23 L{bw - 34} 32 L{bw - 43} 41" fill="none" stroke="{d.c("acc")}" '
          f'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
    return d


def seul_entete(theme: str, num, fichier, titre, sous) -> Doc:
    d = Doc(174, theme)
    entete(d, 0, num, fichier, titre, sous)
    return d


# ------------------------------------------------------------------ README et aperçus
def image(nom: str, alt: str, largeur_px: str | None = None, local: str | None = None) -> str:
    l = f' width="{largeur_px}"' if largeur_px else ""
    if local:  # aperçu : une seule image, celle du thème voulu
        return f'<img alt="{escape(alt)}" src="assets/{nom}-{local}.svg"{l}>'
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{RAW}{nom}-dark.svg?v={V}">'
            f'<img alt="{escape(alt)}" src="{RAW}{nom}-light.svg?v={V}"{l}></picture>')


def details(resume: str, corps: str) -> str:
    return f"<details>\n<summary>{resume}</summary>\n\n{corps}\n\n</details>"


def readme(local: str | None = None) -> str:
    C = CONTENU
    im = lambda n, a, w=None: image(n, a, w, local)
    p = ["<!-- Généré par outils/fabriquer.py : modifier le script, pas ce fichier. -->", ""]
    p += [im("banniere", C["banniere"]["alt"]), "", f"> {fr(C['intro'])}", "", details("English version", f"> {C['intro_en']}"), ""]
    p += [im("chiffres", "En chiffres : " + " ; ".join(f"{n} {t}" for n, t, _ in C["chiffres"])), "",
          details("En texte · English", "\n".join(f"- **{n}** {fr(t)}" for n, t, _ in C["chiffres"]) + "\n\n" +
                  "\n".join(f"- **{n.replace(' %', '%')}** {e}" for n, _, e in C["chiffres"])), ""]
    p += [im("services", "Ce que je livre : " + " ; ".join(s[0] for s in C["services"])), "",
          details("En texte · English",
                  "\n".join(f"- **{fr(s[0])}** — {fr(s[1])}" for s in C["services"]) + f"\n- **Et aussi** — {fr(C['aussi'])}\n\n" +
                  "\n".join(f"- **{s[3]}** — {s[4]}" for s in C["services"]) + f"\n- **Also** — {C['aussi_en']}"), ""]
    # Les sites en ligne : deux cartes par ligne, chacune mène au site.
    p += [im("sites", "Sites en ligne"), ""]
    vignettes = [f'<a href="https://{s[0]}">{im("site-" + s[0].replace(".", "-"), f"{s[1]} ({s[0]}) : {s[4]}", "49%")}</a>' for s in C["sites"]]
    for i in range(0, len(vignettes), 2):
        p += ["<p>", *vignettes[i:i + 2], "</p>", ""]
    p += [fr(f"**Aussi réalisés, aujourd'hui hors ligne :** {C['hors_ligne']}"), "",
          fr(f"**Applications :** {C['applis']}"), "",
          details("En texte · English",
                  "\n".join(f"- **{s[1]}** · [{s[0]}](https://{s[0]}) — {fr(s[5])}" for s in C["sites"]) + "\n\n---\n\n" +
                  "\n".join(f"- **{s[1]}** · [{s[0]}](https://{s[0]}) — {s[6]}" for s in C["sites"]) +
                  f"\n\n**Also built, now offline:** {C['hors_ligne']}\n\n**Apps:** {C['applis_en']}"), ""]
    # Data et projets : le texte complet aussi, pour Google et les IA (les images ne sont pas lues).
    for cle, titre_fr in (("data", "Data et IA"), ("projets", "Projets et outils")):
        p += [im(cle, f"{titre_fr} : " + " ; ".join(f"{x[1]} ({x[3]})" for x in C[cle])), "",
              details("En texte · English",
                      "\n".join(f"- **{fr(x[1])}** · {x[3]} — {fr(x[2])}" for x in C[cle]) + "\n\n---\n\n" +
                      "\n".join(f"- **{x[4]}** · {x[3]} — {x[5]}" for x in C[cle])), ""]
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
    p += [f'<a href="{u}">{im("bouton-" + k, lib, "210")}</a>' for k, lib, u, _ in C["contacts"]]
    p += ["</p>", "", fr(" · ".join(f"[{v}]({u})" for _, _, u, v in C["contacts"])), "",
          "<p><sub>" + fr("Profil fabriqué par un script : images en code, vraies captures des sites, polices Archivo, Geist et Geist Mono. "
                          "Thème clair et sombre suivant le réglage de GitHub.") + "</sub></p>", ""]
    return "\n".join(p)


def apercu(theme: str) -> str:
    """Aperçu local, proche du rendu GitHub (largeur 880, polices système), sans rien envoyer en ligne."""
    corps = []
    for bloc in readme(local=theme).split("\n\n"):
        b = bloc.strip()
        if not b or b.startswith("<!--"):
            continue
        b = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", b)
        b = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', b)
        if b.startswith("> "):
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
            f'img{{max-width:100%;height:auto}}main>img{{display:block;margin:16px 0}}a{{color:#4493f8}}'
            f'blockquote{{margin:0;padding:0 1em;border-left:.25em solid {bord};color:#9198a1}}details{{margin:8px 0}}'
            f'summary{{cursor:pointer}}p{{margin:0 0 12px}}p a img{{display:inline;vertical-align:top}}</style><main>{"".join(corps)}</main></html>')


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
            "sites": (seul_entete(theme, "03", "sites-en-ligne/", "Sites en ligne",
                                  "Seize sites à visiter : cliquez sur une capture pour l'ouvrir."), "Sites en ligne"),
            "data": (cartes(theme, "04", "data/", "Data et IA", "Analyses, prédictions et tableaux de bord : le métier de Data Analyst.",
                            C["data"]), "Data et IA"),
            "projets": (cartes(theme, "05", "projets/", "Projets et outils",
                               "Les outils que je construis pour travailler plus vite, en équipe et pour les clients.", C["projets"]),
                        "Projets et outils"),
            "outils": (outils(theme), "Boîte à outils"),
            "parcours": (frise(theme, "07", "parcours.md", "Parcours", "Du plus récent au plus ancien.", C["parcours"]), "Parcours"),
            "formation": (frise(theme, "08", "formation.md", "Formation", "Diplômes et certifications.", C["formation"]), "Formation"),
            "contact": (seul_entete(theme, "09", "contact.vcf", "Me joindre", "Pour un site, une refonte, un audit SEO ou une formation."), "Me joindre"),
        }
        for s in C["sites"]:
            images[f"site-{s[0].replace('.', '-')}"] = (carte_site(theme, s), f"{s[1]} ({s[0]})")
        for k, lib, _, _ in C["contacts"]:
            images[f"bouton-{k}"] = (bouton(theme, k, lib), lib)
        for nom, (doc, titre) in images.items():
            (ASSETS / f"{nom}-{theme}.svg").write_text(doc.svg(titre), encoding="utf-8", newline="\n")
        (RACINE / f"apercu-{theme}.html").write_text(apercu(theme), encoding="utf-8", newline="\n")
    (RACINE / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    tailles = sorted((p.stat().st_size // 1024, p.name) for p in ASSETS.glob("*.svg"))
    print(len(tailles), "images ;", sum(t for t, _ in tailles), "Ko au total ; la plus lourde :", tailles[-1])


if __name__ == "__main__":
    main()
