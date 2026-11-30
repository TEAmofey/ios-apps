"""Render GitHub Pages and the matching offline policy resource for the iOS package."""
import argparse
import json
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
LANGUAGE_NAMES = {"ru": "Русский", "en": "English", "zh-Hans": "简体中文", "fr": "Français", "es": "Español", "de": "Deutsch"}
BASE = "/ios-apps/"


def generate(data, offline):
    projects = data["projects"]
    locales = data["locales"]
    policies = {}

    def page(lang, app, view):
        local = locales[lang]
        ui = local["ui"]
        apps = local["apps"]
        product = apps[app]
        def url(language, slug, mode):
            if mode == "privacy":
                return f"{BASE}{language}/privacy/#{slug}"
            suffix = "support/" if mode == "support" else ""
            return f"{BASE}{language}/{slug}/{suffix}"
        def spot(language, slug, mode):
            return escape(url(language, slug, mode), quote=True)
        def link(mode, caption):
            return f'<a href="{spot(lang, app, mode)}">{escape(caption)}</a>'
        def paragraphs(items):
            return "".join(f"<p>{escape(t)}</p>" for t in items)
        nav = "".join(f'<a href="{spot(lang, slug, "home")}"' +
                      (' aria-current="page"' if slug == app and view != "privacy" else "") +
                      f'><img src="{BASE}assets/{slug}-icon.png" alt="" width="26" height="26">{escape(apps[slug]["shortName"])}</a>' for slug in projects)
        switch = "".join(f'<a hreflang="{code}" lang="{code}" data-locale="{code}" href="{spot(code, app, view)}"' +
                         (' aria-current="true"' if code == lang else "") + f'>{LANGUAGE_NAMES[code]}</a>' for code in locales)
        alternate = "".join(f'<link rel="alternate" hreflang="{code}" href="{spot(code, app, view)}">' for code in locales)
        if view == "home":
            title, description = product["name"], product["description"]
            features = "".join(f"<li>{escape(t)}</li>" for t in product["features"])
            main = f'''<div class="hero"><div class="copy"><img class="app-icon" src="{BASE}assets/{app}-icon.png" width="76" height="76" alt="">
<h1>{escape(title)}</h1><p class="lead">{escape(description)}</p><ul class="features">{features}</ul><div class="links">{link("support",ui["support"])} {link("privacy",ui["privacy"])}</div></div>
<figure><img class="screen" src="{BASE}assets/{app}-screen.webp" alt="{escape(product["imageAlt"])}"></figure></div>'''
        elif view == "support":
            title, description = ui["support"], product["name"]
            contact = data["contacts"][app]
            href = "mailto:" + contact + "?subject=" + quote(product["name"])
            main = f'''<article><a class="crumb" href="{spot(lang, app, "home")}">{escape(product["name"])}</a>
<h1>{escape(title)}</h1><p class="lead">{escape(product["help"])}</p><p><a class="contact" href="{escape(href)}">{escape(contact)}</a></p>
<div class="links">{link("privacy",ui["privacy"])}</div></article>'''
        else:
            policy = local["policy"]
            title, description = ui["privacy"], policy["intro"]
            toc = "".join(f'<a href="#{slug}">{escape(apps[slug]["shortName"])}</a>' for slug in policy["apps"])
            shared = "".join(f'<section><h2>{escape(s["title"])}</h2>{paragraphs(s["paragraphs"])}</section>' for s in policy["common"])
            products = "".join(f'<section id="{slug}"><div class="doc-title"><img src="{BASE}assets/{slug}-icon.png" alt="" height="36" width="36"><h2>{escape(apps[slug]["name"])}</h2></div>{paragraphs(items)}<a href="{spot(lang, slug, "support")}">{escape(ui["support"])}</a></section>' for slug, items in policy["apps"].items())
            references = data["references"]
            services = " · ".join(f'<a href="{escape(references[key])}">{name}</a>' for key, name in [
                ("githubPages", "GitHub Pages"), ("githubPrivacy", "GitHub Privacy"), ("gameCenter", "Apple Game Center")
            ])
            main = f'''<article><p class="date">{escape(ui["updated"])} <time datetime="{data["updated"]}">{data["updated"]}</time></p><h1>{escape(title)}</h1><p class="lead">{escape(description)}</p><nav class="toc" aria-label="{escape(ui["apps"])}">{toc}</nav>{shared}{products}<p>{services}</p></article>'''
        credit = f' <a href="{BASE}assets/sky-credits.txt">{escape(ui["credits"])}</a>' if app == "sky" and view != "privacy" else ""
        return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark">
<title>{escape(title)} · {escape(ui["siteTitle"])}</title><meta name="description" content="{escape(description)}">{alternate}<link rel="icon" href="{BASE}assets/{app}-icon.png"><link rel="stylesheet" href="{BASE}assets/style.css"><script defer src="{BASE}assets/navigation.js"></script></head>
<body data-app="{app}" data-view="{view}"><a href="#main" class="skip">{escape(ui["skip"])}</a><header><div class="top"><a class="brand" href="{spot(lang, projects[0], "home")}">{escape(ui["siteTitle"])}</a><details id="languages"><summary aria-label="{escape(ui["language"])} · {LANGUAGE_NAMES[lang]}">{LANGUAGE_NAMES[lang]}</summary><div>{switch}</div></details></div><nav class="tabs" aria-label="{escape(ui["apps"])}">{nav}</nav></header>
<main id="main">{main}</main><footer><span>{escape(ui["developer"])}</span><div>{link("privacy",ui["privacy"])}{credit}</div></footer></body></html>
'''
    for lang, local in locales.items():
        policy = local["policy"]
        if lang not in LANGUAGE_NAMES or set(local["apps"]) != set(projects):
            raise ValueError(f"Incomplete app or language list in {lang}")
        policies[lang] = {"intro": policy["intro"], "common": policy["common"], "apps": {
            slug: {"name": local["apps"][slug]["name"], "contact": data["contacts"][slug], "paragraphs": items} for slug, items in policy["apps"].items()
        }}
        for slug in projects:
            for view in ["home", "support"]:
                rel = Path(lang) / slug
                if view == "support":
                    rel /= "support"
                target = OUT / rel / "index.html"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(page(lang, slug, view))
        target = OUT / lang / "privacy" / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page(lang, projects[0], "privacy"))
    (OUT / "index.html").write_text(page("ru", projects[0], "home"))
    (OUT / ".nojekyll").touch()
    if offline:
        offline.write_text(json.dumps(policies, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", type=Path, help="Write the corresponding AppSettingsKit policy resource")
    generate(json.loads((ROOT / "content.json").read_text()), parser.parse_args().offline)
