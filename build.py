"""Fabrique index.html à partir de journal.json.

Utilisation : python build.py
Aucune dépendance à installer, aucun accès à Internet.
"""

import html
import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "journal.json"
PAGE = ROOT / "index.html"

STEP_COUNT = 4
MAX_ELEMENTS = 6  # au-delà, les libellés sous les barres deviennent illisibles
RECENT_ENTRIES = 5  # les entrées plus anciennes du carnet sont repliées

MONTHS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)

# Classe CSS et libellé de chaque état. L'ordre est celui du remplissage des barres.
STATES = {"termine": "Terminé", "en-cours": "En cours", "a-venir": "À venir"}

# Valeurs reprises de la charte dbi-ai.tech / SPOCK, édition 2.2 du 12 décembre 2026.
CHARTER = {
    "--dbi-obsidienne": "#020508",  # fond sombre principal
    "--dbi-acier-nuit": "#0A141E",  # fond sombre secondaire
    "--dbi-graphite": "#344658",  # éléments de structure
    "--dbi-acier": "#93A1B1",  # légendes sur fond sombre
    "--dbi-argent": "#D5DEE8",  # texte courant sur fond sombre
    "--dbi-givre": "#F7F8FA",  # titres sur fond sombre
    "--dbi-bleu-glacier": "#A9DBFF",  # accents et liens sur fond sombre
    "--dbi-police": "'Segoe UI', Arial, sans-serif",
    # Décor seulement : la charte interdit de poser ce dégradé sur un logo.
    "--dbi-degrade-argent": "linear-gradient(to bottom, #F7F8FA 0%, #D5DEE8 50%, #93A1B1 88%, #B2BDC9 100%)",
}

# Pictogrammes dessinés pour cette page (la charte n'en fournit pas), aux angles coupés comme le logo.
ICONS = {
    "plan": "M5 3h10l4 4v14H5zM15 3v4h4M9 12h6M9 16h6",
    "fondations": "M8 4h8v7H8zM3 13h8v7H3zM13 13h8v7h-8z",
    "dialogue": "M6 4h12l3 3v7l-3 3h-6l-4 4v-4H6l-3-3V7zM8 9h8M8 12.5h5",
    "controle": "M8 3h8l5 5v8l-5 5H8l-5-5V8zM8 12.2l2.8 2.8L16 9.6",
}
PLAY_ICON = "M8 3h8l5 5v8l-5 5H8l-5-5V8zM10 8.5l5.5 3.5-5.5 3.5z"

STYLE = """
*, *::before, *::after { box-sizing: border-box; }
body, h1, h2, h3, p, ol, ul, dl, dd { margin: 0; padding: 0; }
ol, ul { list-style: none; }
img { display: block; max-width: 100%; height: auto; }
body {
  background: var(--dbi-obsidienne);
  color: var(--dbi-argent);
  font: 400 1rem/1.5 var(--dbi-police);
  overflow-wrap: anywhere;
}
h1, h2, h3, dd { color: var(--dbi-givre); font-weight: 600; }
h1, h2, h3 { text-wrap: balance; }
h1 { font-size: 2.25rem; line-height: 1.2222; }
h2, .lead { font-size: 1.5rem; line-height: 1.3333; }
h2 { margin-block-end: .75rem; }
h3 { font-size: 1rem; }
p { max-width: 65ch; text-wrap: pretty; }
a, summary { color: var(--dbi-bleu-glacier); font-weight: 600; }
:focus-visible { outline: 3px solid var(--dbi-bleu-glacier); outline-offset: 3px; }

.frame { width: min(100% - 2 * var(--gutter), 70rem); margin-inline: auto; }
.caption { color: var(--dbi-acier); font-size: .875rem; font-weight: 400; line-height: 1.4286; }
.unseen { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
section { padding-block: 3.5rem; }
.band { background: var(--dbi-acier-nuit); }

/* En-tête. Les marges suivent la taille du logo pour garder la zone libre de 0,5 H demandée par la charte. */
.top { position: relative; overflow: clip; padding-block: calc(3.25rem + var(--gutter)) 6rem; }
.corner { position: absolute; width: 7rem; pointer-events: none; }
.corner-start { top: 0; left: 0; }
.corner-end { right: 0; bottom: 0; rotate: 180deg; }
.logo { --logo: min(100%, 14 * var(--gutter)); }
.logo img { width: var(--logo); margin-block-end: calc(var(--logo) * .075); }
.lead { max-width: 45rem; margin-block-start: 1rem; color: var(--dbi-givre); font-weight: 600; }
h1 { margin-block: 1.75rem 1rem; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, max(13rem, 40%)), 1fr)); gap: 1.5rem 2rem; }
.facts > div { border-block-start: 1px solid var(--dbi-graphite); padding-block-start: .75rem; }
.facts + h2 { margin-block-start: 2.5rem; }
.vision { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 20rem), 1fr)); gap: 1rem 2rem; }

/* Une barre est une suite de cases aux angles coupés, comme les lettres du logo. */
.progress { --height: .875rem; padding-inline-end: var(--height); }
.cells { display: grid; grid-template-columns: repeat(var(--cells), minmax(0, 1fr)); column-gap: .375rem; }
.cell { display: block; height: var(--height); border: 1px solid; transform: skewX(-45deg); transform-origin: bottom; }
.termine { border-color: var(--dbi-argent); background: var(--dbi-degrade-argent); }
.en-cours { border-color: var(--dbi-bleu-glacier); background: repeating-linear-gradient(90deg, var(--dbi-bleu-glacier) 0 .1875rem, transparent .1875rem .4375rem); }
.a-venir { border-color: var(--dbi-acier); }
.token { --height: .625rem; flex: none; width: 1.375rem; }
.state { display: flex; align-items: center; gap: 1.125rem; }

.steps-progress { --height: 1.25rem; --cells: 4; margin-block-start: 1.5rem; }
.steps { display: grid; gap: 2rem; margin-block-start: 2rem; }
.steps > li { display: grid; grid-template-columns: 2.25rem 1fr; column-gap: 1rem; }
.icon { display: block; width: 2.25rem; height: 2.25rem; fill: none; stroke: var(--dbi-bleu-glacier); stroke-width: 1.25; stroke-linejoin: bevel; }
.steps h3 { margin-block: .25rem; }

.legend { display: flex; flex-wrap: wrap; gap: .5rem 2rem; margin-block-start: 1.25rem; }
.sites > li { display: grid; gap: 1rem; padding-block: 1.75rem; border-block-start: 1px solid var(--dbi-graphite); }
.sites { margin-block-start: 2rem; }
.labels { display: grid; gap: .5rem; margin-block-start: 1rem; font-size: .875rem; line-height: 1.4286; }
.labels li { display: flex; gap: 1.125rem; }
.labels .token { margin-block-start: .3125rem; }

.log { margin-block-start: 1.25rem; }
.log li { display: grid; gap: .25rem 2rem; padding-block: 1.25rem; border-block-start: 1px solid var(--dbi-graphite); }
summary { width: fit-content; min-height: 2.75rem; padding-block: .625rem; cursor: pointer; }

.stage { position: relative; overflow: clip; display: grid; place-content: center; justify-items: center; gap: .5rem; max-width: 34rem; aspect-ratio: 16 / 9; margin-block-start: 1.25rem; padding: 2rem 1.25rem; background: var(--dbi-obsidienne); text-align: center; }
.videos { display: grid; gap: 2.5rem; margin-block-start: 1.25rem; max-width: 45rem; }
.videos details { position: relative; margin-block: .75rem; }
.videos summary { display: block; width: auto; padding: 0; }
.videos summary::-webkit-details-marker { display: none; }
/* 52px de marge : sur téléphone, le lecteur garde les 200 pixels de haut demandés par YouTube. */
.videos .stage { max-width: none; margin: 0; padding-block: max(2rem, 52px); border: 1px solid var(--dbi-graphite); }
.videos summary:hover .stage { border-color: var(--dbi-bleu-glacier); }
.videos .icon { width: 4rem; height: 4rem; }
/* Le lecteur remplace sa couverture, qui ne réagit plus : un second appui le cacherait sans couper le son. */
.videos details[open] summary { visibility: hidden; }
.videos iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; background: var(--dbi-obsidienne); }

.bottom { padding-block: 2.5rem; }
.bottom img { width: 11rem; margin-block-end: .75rem; }

@media (min-width: 50em) {
  :root { --gutter: 2.5rem; }
  section { padding-block: 4.5rem; }
  .corner { width: 12.5rem; }
  .stage .corner { width: 8rem; }
  .logo { --logo: min(100%, 47.5rem); }
  .logo img { margin-block: calc(var(--logo) * -.03); margin-inline-start: calc(var(--logo) * -.0672); }
  .expansion { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .steps-progress { --height: 2rem; }
  .steps { grid-template-columns: repeat(4, minmax(0, 1fr)); column-gap: .375rem; }
  .steps > li { display: block; padding-inline-end: 1.5rem; }
  .steps .state { margin-block-start: .75rem; }
  .labels { grid-template-columns: repeat(var(--cells), minmax(0, 1fr)); column-gap: .375rem; margin-block-start: .625rem; }
  .labels li { padding-inline-end: .75rem; }
  .labels .token { display: none; }
  .log li { grid-template-columns: 11rem 1fr; }
}
@media (min-width: 64em) {
  .facts { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .sites > li { grid-template-columns: 16rem 1fr; column-gap: 2rem; }
}
/* Contraste élevé de Windows : sans ces règles, toutes les cases sembleraient vides. */
@media (forced-colors: active) {
  .icon { stroke: CanvasText; }
  .cell { forced-color-adjust: none; border-color: CanvasText; }
  .termine { background: CanvasText; }
  .en-cours { background: repeating-linear-gradient(90deg, CanvasText 0 .1875rem, Canvas .1875rem .4375rem); }
}
"""


class JournalError(Exception):
    """Erreur de saisie dans journal.json, à corriger par la personne qui le modifie."""


def refuse_repeated_names(pairs):
    """Sans ce contrôle, un bloc collé sans ses accolades serait ignoré sans avertissement."""
    names = [name for name, _ in pairs]
    for name in names:
        if names.count(name) > 1:
            first = pairs[0][1]
            place = f"le bloc qui commence par « {first} »" if isinstance(first, str) else "le même bloc"
            raise JournalError(
                f"« {name} » est écrit deux fois dans {place}. "
                "Chaque bloc doit avoir ses propres accolades { }."
            )
    return dict(pairs)


def read_journal():
    try:
        return json.loads(SOURCE.read_text(encoding="utf-8-sig"), object_pairs_hook=refuse_repeated_names)
    except FileNotFoundError:
        raise JournalError("le fichier est introuvable à côté de build.py.") from None
    except UnicodeDecodeError:
        raise JournalError("le fichier doit être enregistré en UTF-8.") from None
    except json.JSONDecodeError as error:
        if error.msg.startswith("Invalid control character"):
            raise JournalError(
                f"ligne {error.lineno} : il manque le guillemet de fin, ou le texte contient un retour à la ligne ou une tabulation. "
                "Chaque texte tient sur une seule ligne."
            ) from None
        raise JournalError(
            f"vers la ligne {error.lineno} : une virgule, un guillemet, un crochet ou une accolade manque ou est en trop, ici ou juste au-dessus."
        ) from None


def read_text(block, key, where):
    value = block.get(key) if isinstance(block, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise JournalError(f"{where} : le texte « {key} » est vide ou absent.")
    return value.strip()


def read_list(block, key, where):
    value = block.get(key) if isinstance(block, dict) else None
    if not isinstance(value, list):
        raise JournalError(f"{where} : « {key} » doit être une liste entre crochets [ ].")
    return value


def read_state(block, where):
    """Accepte « Terminé », « termine », « À VENIR »… et renvoie la classe CSS correspondante."""
    text = read_text(block, "etat", where)
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    state = "-".join(plain.split())
    if state not in STATES:
        raise JournalError(f"{where} : l'état « {text} » n'existe pas. Écrivez « terminé », « en cours » ou « à venir ».")
    return state


def read_date(block, where):
    text = read_text(block, "date", where)
    try:
        day = date.fromisoformat(text)
    except ValueError:
        raise JournalError(f"{where} : la date « {text} » doit exister et s'écrire AAAA-MM-JJ, par exemple 2026-12-23.") from None
    if day > date.today() + timedelta(days=1):  # un jour de marge pour le décalage horaire des serveurs
        raise JournalError(f"{where} : la date « {text} » est dans le futur. Vérifiez le jour, le mois et l'année.")
    return day


def read_youtube_id(block, where):
    """N'accepte que des adresses YouTube : aucune autre source n'est intégrée à la page."""
    link = read_text(block, "lien", where)
    candidate = ""
    try:
        parts = urlsplit(link)
        host = (parts.hostname or "").removeprefix("www.").removeprefix("m.")
        folders = [folder for folder in parts.path.split("/") if folder]
        if parts.scheme == "https" and host == "youtu.be" and len(folders) == 1:
            candidate = folders[0]
        elif parts.scheme == "https" and host in ("youtube.com", "youtube-nocookie.com"):
            if folders == ["watch"]:
                candidate = parse_qs(parts.query).get("v", [""])[0]
            elif len(folders) == 2 and folders[0] in ("embed", "live", "shorts"):
                candidate = folders[1]
    except ValueError:
        pass
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate):
        raise JournalError(f"{where} : « {link} » n'est pas une adresse de vidéo YouTube. Copiez-la en entier, avec « https:// ».")
    return candidate


def show(text):
    """Applique la typographie française, puis neutralise tout code HTML."""
    text = re.sub(r"(?<=\w)'(?=\w)", "’", text)
    text = re.sub(r" (?=[?!:;»])", "\u00a0", text).replace("« ", "«\u00a0")
    return html.escape(text)


def show_date(day):
    number = "1er" if day.day == 1 else day.day
    return f'<time datetime="{day.isoformat()}">{number}\u00a0{MONTHS[day.month - 1]} {day.year}</time>'


def draw_icon(path):
    return f'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="{path}"/></svg>'


def draw_bar(states):
    cells = "".join(f'<span class="cell {state}"></span>' for state in states)
    return f'<div class="cells" aria-hidden="true">{cells}</div>'


def draw_token(state):
    return f'<span class="cell token {state}" aria-hidden="true"></span>'


def count_states(states):
    """« 1 terminé, 3 en cours » : un décompte réel, jamais un pourcentage estimé."""
    parts = []
    for state, label in STATES.items():
        count = states.count(state)
        if count:
            plural = "s" if state == "termine" and count > 1 else ""
            parts.append(f"{count} {label.lower()}{plural}".replace(" ", "\u00a0"))
    return ", ".join(parts)


def read_presentation(journal):
    """Le premier paragraphe dit ce qu'est SPOCK, les suivants décrivent la vision du projet."""
    paragraphs = read_list(journal, "presentation", "données générales")
    if not paragraphs:
        raise JournalError("presentation : la liste est vide.")
    for rank, text in enumerate(paragraphs, 1):
        if not isinstance(text, str) or not text.strip():
            raise JournalError(f"presentation, n° {rank} : écrivez un paragraphe entre guillemets, sans accolades. Il ne doit pas être vide.")
    return [text.strip() for text in paragraphs]


def render_vision(paragraphs):
    if not paragraphs:
        return ""
    texts = "\n".join(f"<p>{show(text)}</p>" for text in paragraphs)
    return f'<h2 id="vision">La vision du projet</h2>\n<div class="vision">\n{texts}\n</div>\n'


def render_facts(journal, steps, last_update):
    unfinished = [step for state in ("en-cours", "a-venir") for step in steps if step["state"] == state]
    current = unfinished[0] if unfinished else steps[-1]
    facts = (
        (f"Étape actuelle, {steps.index(current) + 1} sur {STEP_COUNT}", show(current["title"])),
        ("Dernier essai réussi", show(read_text(journal, "dernier_essai_reussi", "données générales"))),
        ("Disponibilité", show(read_text(journal, "disponibilite", "données générales"))),
        ("Dernière mise à jour", show_date(last_update)),
    )
    return "\n".join(f'<div><dt class="caption">{label}</dt><dd>{value}</dd></div>' for label, value in facts)


def read_steps(journal):
    steps = []
    for rank, block in enumerate(read_list(journal, "etapes", "données générales"), 1):
        where = f"etapes, n° {rank}"
        icon = read_text(block, "icone", where)
        if icon not in ICONS:
            raise JournalError(f"{where} : l'icône « {icon} » n'existe pas. Choix possibles : {', '.join(ICONS)}.")
        steps.append({
            "title": read_text(block, "titre", where),
            "sentence": read_text(block, "phrase", where),
            "state": read_state(block, where),
            "icon": icon,
        })
    if len(steps) != STEP_COUNT:
        raise JournalError(f"etapes : il en faut exactement {STEP_COUNT}, il y en a {len(steps)}.")
    return steps


def render_steps(steps):
    items = "\n".join(
        f'<li>{draw_icon(ICONS[step["icon"]])}<div>'
        f'<p class="caption state">{draw_token(step["state"])}{STATES[step["state"]]}</p>'
        f'<h3>{rank}. {show(step["title"])}</h3><p>{show(step["sentence"])}</p></div></li>'
        for rank, step in enumerate(steps, 1)
    )
    bar = draw_bar([step["state"] for step in steps])
    return f'<div class="progress steps-progress">{bar}</div>\n<ol class="steps" role="list">\n{items}\n</ol>'


def read_sites(journal):
    sites = []
    for rank, block in enumerate(read_list(journal, "chantiers", "données générales"), 1):
        where = f"chantiers, n° {rank}"
        elements = [
            {"name": read_text(element, "nom", f"{where}, élément {index}"),
             "state": read_state(element, f"{where}, élément {index}")}
            for index, element in enumerate(read_list(block, "elements", where), 1)
        ]
        if not 1 <= len(elements) <= MAX_ELEMENTS:
            raise JournalError(f"{where} : prévoyez de 1 à {MAX_ELEMENTS} éléments, il y en a {len(elements)}.")
        elements.sort(key=lambda element: list(STATES).index(element["state"]))
        sites.append({"name": read_text(block, "nom", where), "elements": elements})
    if not sites:
        raise JournalError("chantiers : la liste est vide.")
    return sites


def render_site(site):
    states = [element["state"] for element in site["elements"]]
    labels = "\n".join(
        f'<li>{draw_token(element["state"])}<span>{show(element["name"])}'
        f'<span class="unseen">, {STATES[element["state"]].lower()}</span></span></li>'
        for element in site["elements"]
    )
    return (
        f'<li><div><h3>{show(site["name"])}</h3><p class="caption">{count_states(states)}</p></div>\n'
        f'<div class="progress">{draw_bar(states)}\n<ul class="labels" role="list">\n{labels}\n</ul></div></li>'
    )


def read_entries(journal):
    entries = []
    for rank, block in enumerate(read_list(journal, "carnet", "données générales"), 1):
        where = f"carnet, n° {rank}"
        entries.append({
            "day": read_date(block, where),
            "title": read_text(block, "titre", where),
            "text": read_text(block, "texte", where),
        })
    if not entries:
        raise JournalError("carnet : la liste est vide.")
    if len(entries) > 1 and entries[0]["day"] < entries[1]["day"]:
        raise JournalError(
            "carnet, n° 1 : sa date est plus ancienne que celle du bloc du dessous. Corrigez-la, ou placez ce bloc plus bas."
        )
    return sorted(entries, key=lambda entry: entry["day"], reverse=True)


def render_log(entries):
    def render(selection):
        items = "\n".join(
            f'<li><p class="caption">{show_date(entry["day"])}</p>'
            f'<div><h3>{show(entry["title"])}</h3><p>{show(entry["text"])}</p></div></li>'
            for entry in selection
        )
        return f'<ol class="log" role="list">\n{items}\n</ol>'

    older = entries[RECENT_ENTRIES:]
    if not older:
        return render(entries)
    label = "Voir la mise à jour précédente" if len(older) == 1 else f"Voir les {len(older)} mises à jour précédentes"
    return f"{render(entries[:RECENT_ENTRIES])}\n<details><summary>{label}</summary>\n{render(older)}\n</details>"


def draw_stage(tag, content):
    """Cadre 16:9 aux angles de la charte : emplacement vide ou couverture d'une vidéo."""
    corners = "\n".join(
        f'<img class="corner corner-{side}" src="assets/angle-glacier.svg" width="340" height="210" alt="">'
        for side in ("start", "end")
    )
    return f'<{tag} class="stage">{corners}\n{draw_icon(PLAY_ICON)}{content}</{tag}>'


def render_videos(journal):
    """Un clic sur la couverture ouvre le lecteur.

    loading="lazy" évite de contacter YouTube avant ce geste, sauf sans JavaScript ou dans un navigateur ancien.
    """
    videos = []
    for rank, block in enumerate(read_list(journal, "videos", "données générales"), 1):
        where = f"videos, n° {rank}"
        title, text = show(read_text(block, "titre", where)), show(read_text(block, "texte", where))
        video = read_youtube_id(block, where)
        about = f'<span class="unseen">\u00a0: {title}</span>'
        videos.append(
            f'<li><h3>{title}</h3><p>{text}</p>\n'
            f'<details><summary>{draw_stage("span", f"Lire la vidéo{about}")}</summary>\n'
            # rel=0 : les vidéos proposées par YouTube viennent de la même chaîne.
            f'<iframe src="https://www.youtube-nocookie.com/embed/{video}?autoplay=1&amp;rel=0" title="{title}" loading="lazy" '
            f'referrerpolicy="strict-origin-when-cross-origin" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></details>\n'
            f'<a href="https://www.youtube.com/watch?v={video}">Voir sur YouTube{about}</a></li>'
        )
    if videos:
        return (
            '<p class="caption">Les vidéos sont hébergées par YouTube, qui appartient à Google. Si vous en lancez une, Google reçoit '
            'des données sur votre visite et peut en enregistrer dans votre navigateur. '
            '<a href="https://policies.google.com/privacy?hl=fr">Règles de confidentialité de Google</a></p>\n'
            '<ul class="videos" role="list">\n' + "\n".join(videos) + "\n</ul>"
        )
    return draw_stage("div", '<h3>Aucune vidéo pour le moment</h3><p class="caption">Les vidéos du projet seront publiées ici.</p>')


def render_page(journal):
    steps, sites, entries = read_steps(journal), read_sites(journal), read_entries(journal)
    presentation = read_presentation(journal)
    all_states = [element["state"] for site in sites for element in site["elements"]]
    variables = "\n".join(f"  {name}: {value};" for name, value in CHARTER.items())
    cells = max(len(site["elements"]) for site in sites)
    legend = "\n".join(f'<li class="caption state">{draw_token(state)}{label}</li>' for state, label in STATES.items())
    site_items = "\n".join(render_site(site) for site in sites)
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src * data:; frame-src https://www.youtube-nocookie.com; base-uri 'none'; form-action 'none'">
<title>Où en est SPOCK\u00a0? Suivi du développement</title>
<meta name="description" content="{show(presentation[0])}">
<meta name="text-scale" content="scale">
<meta name="theme-color" content="{CHARTER['--dbi-obsidienne']}">
<link rel="icon" href="data:,">
<!-- Page fabriquée par build.py à partir de journal.json : ne pas la modifier à la main. -->
<style>
:root {{
  color-scheme: dark;
{variables}
  --gutter: clamp(1.25rem, 5vw, 2.5rem);
  --cells: {cells};
}}{STYLE}</style>
</head>
<body>
<header class="top">
<img class="corner corner-start" src="assets/angle-glacier.svg" width="340" height="210" alt="">
<img class="corner corner-end" src="assets/angle-glacier.svg" width="340" height="210" alt="">
<div class="frame">
<picture class="logo">
<source media="(min-width: 50em)" srcset="assets/spock-complet.png" width="1536" height="512">
<img src="assets/spock-nom.png" width="1044" height="166" alt="SPOCK" fetchpriority="high">
</picture>
<p class="caption expansion">Système Personnel Offline Computing Knowledge</p>
<p class="lead">{show(presentation[0])}</p>
<h1>Où en est SPOCK\u00a0?</h1>
<dl class="facts">
{render_facts(journal, steps, entries[0]["day"])}
</dl>
{render_vision(presentation[1:])}</div>
</header>
<main>
<section><div class="frame">
<h2 id="etapes">Les quatre grandes étapes</h2>
{render_steps(steps)}
</div></section>
<section class="band"><div class="frame">
<h2 id="chantiers">L’avancement par chantier</h2>
<p>Chaque case est un élément suivi dans le projet. Au total\u00a0: {count_states(all_states)}. «\u00a0En cours\u00a0» signifie que le travail a commencé, pas que la fonction est utilisable.</p>
<ul class="legend" role="list">
{legend}
</ul>
<ul class="sites" role="list">
{site_items}
</ul>
</div></section>
<section><div class="frame">
<h2 id="carnet">Le carnet de suivi</h2>
{render_log(entries)}
</div></section>
<section class="band"><div class="frame">
<h2 id="videos">En vidéo</h2>
{render_videos(journal)}
</div></section>
</main>
<footer class="bottom"><div class="frame">
<img src="assets/dbi-nom.png" width="789" height="116" alt="dbi-ai.tech" loading="lazy">
<p class="caption">Éditeur de SPOCK</p>
</div></footer>
</body>
</html>
"""


def main():
    try:
        page = render_page(read_journal())
    except JournalError as error:
        print(f"journal.json, {error}", file=sys.stderr)
        return 1
    if PAGE.exists() and PAGE.read_text(encoding="utf-8") == page:
        print("index.html était déjà à jour.")
    else:
        PAGE.write_text(page, encoding="utf-8", newline="\n")
        print("index.html a été mis à jour.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
