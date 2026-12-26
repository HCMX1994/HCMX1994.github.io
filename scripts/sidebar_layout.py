"""Render the sidebar from the same profile, collections and metrics as the main build."""
from calendar import month_name
from html import escape
from pathlib import Path
from lxml import html

NAV = {
    'about': 'About', 'research': 'Research', 'projects': 'Projects',
    'teaching': 'Teaching', 'publications': 'Publications', 'service': 'Service & Awards', 'news': 'News',
}

# Keep the primary routes in the header. Secondary links only lead to other views.
RELATED = {
    'about': [('#experience', 'Full history')],
    'news': [('/year-archive/', 'News archive')],
}


def markup(node):
    return html.tostring(node, encoding='unicode', with_tail=False)


def txt(node):
    return escape(' '.join(node.text_content().split()))


def after_heading(node):
    return ''.join(markup(child) for child in list(node)[1:] if isinstance(child.tag, str))


def research_picture(image):
    """Select one responsive photo directly, with the original WebP as fallback."""
    name = Path(image.get('src')).stem.removesuffix('-560')
    candidates = ', '.join(f'/images/{name}-{w}.avif {w}w' for w in (400, 768, 1080))
    sizes = escape(image.get('sizes'))
    return (f'<picture><source type="image/avif" srcset="{candidates}" sizes="{sizes}">'
            f'{markup(image)}</picture>')


def panel(anchor, section, title, body):
    links = ''.join(f'<a href="{url}">{label} <span aria-hidden="true">→</span></a>'
                    for url, label in RELATED.get(anchor, []))
    related = f'<nav class="sub after-content" aria-label="Related pages">{links}</nav>' if links else ''
    # The selected navigation link labels the tab visually. Keep its heading
    # in the document outline, and show titles on secondary pages as usual.
    tag = 'h1' if anchor == 'about' else 'h2'
    if anchor in NAV or anchor == 'contact':
        heading = f'<{tag} class="visually-hidden">{title}</{tag}>'
    else:
        heading = f'<div class="heading"><{tag}>{title}</{tag}></div>'
    return f"""<section id="{anchor}" class="pane" data-section="{section}" data-title="{title}">
{heading}
{body}
{related}
</section>"""


class Sidebar:
    def __init__(self, source):
        self.index = html.fragment_fromstring(source, create_parent='div')
        self.byid = self.index.get_element_by_id
        self.name = txt(self.index.find('.//span[@class="hero-person-name"]'))
        self.credentials = txt(self.index.find('.//span[@class="hero-name-credentials"]'))
        self.roles = ''.join(
            f'<a href="{escape(item.find("dt/a").get("href"))}">'
            f'<strong>{txt(item.find("dt"))}</strong><span>{txt(item.find("dd"))}</span></a>'
            for item in self.index.findall('.//dl[@class="hero-appointment"]')
        )

    def shell(self, main, key, home_path='/'):
        def active(name):
            return ' aria-current="page"' if name == key else ''
        links = [f'<a href="{home_path}#{name}" data-nav="{name}"{active(name)}>{escape(label)}</a>'
                 for name, label in NAV.items()]
        nav = ('<button class="nav-toggle" type="button" aria-controls="nav-links" aria-expanded="false" hidden>'
               f'<span class="nav-current">{escape(NAV[key])}</span>'
               '<span class="nav-icon" aria-hidden="true"></span></button>'
               '<div class="nav-links" id="nav-links">' + ''.join(links) + '</div>')
        return f"""<div class="shell">
<aside class="identity" aria-label="Profile"><div class="rail">
<picture class="portrait">
  <source type="image/webp"
          srcset="/images/xuekang-liu-480.webp 480w, /images/xuekang-liu-768.webp 768w,
                  /images/xuekang-liu-1200.webp 1200w, /images/xuekang-liu-1680.webp 1680w"
          sizes="(max-width: 599px) 46vw, (max-width: 759px) 235px, (orientation: portrait) 33vw, min(43vw, 84vh)">
  <img src="/images/xuekang-liu-768.jpg" fetchpriority="high" width="768" height="512" alt="{self.name}">
</picture>
<div class="name" id="hero-title"><span>{self.name}</span><p>{self.credentials}</p></div>
<div class="roles" id="roles">{self.roles}</div>
<nav class="rail-links" aria-label="Profile links">
<button type="button" class="role-toggle" aria-controls="roles" aria-expanded="false">All roles</button>
<a class="connect" href="{home_path}#contact">Get in touch <span aria-hidden="true">→</span></a>
</nav>
</div></aside>
<div class="body-pane"><header class="nav"><nav aria-label="Main navigation">{nav}</nav></header>
<main id="main" tabindex="-1">{main}</main>
<footer>© {self.name}</footer>
</div></div>"""

    def journey(self):
        rows = []
        jobs = self.index.findall('.//article[@class="timeline-item"]')
        entries = [
            [self.byid('lancaster-lecturer'), self.byid('lancaster-postdoc')],
            [self.byid('imperial-honorary'), self.byid('imperial-postdoc')],
            [self.byid('kent-phd')],
            [self.byid('xidian-masters'), jobs[-1]],
        ]
        titles = [('Lecturer (Assistant Professor)', 'Former postdoc'),
                  ('Honorary Research Fellow', 'Former postdoc'),
                  ('PhD in Engineering',), ('Master’s', 'BEng')]
        schools = self.byid('academic-journey').findall('.//li')
        for i, (li, records, labels) in enumerate(zip(schools, entries, titles, strict=True)):
            title = txt(li.find('a/strong'))
            logo = markup(li.find('a/span/img'))
            details = []
            # Pair each role with its own dates in both wide and narrow cards.
            compact = []
            for entry, label in zip(records, labels, strict=True):
                period = entry[0].text.strip()
                short = ' '.join(w[:3] if w in month_name else w for w in period.split())
                date_html = escape(short).replace('Present', '<span class="present">Present</span>')
                compact.append(f'<span><span>{escape(label)}</span><time>{date_html}</time></span>')
                detail = ''.join(markup(p) for p in entry.findall('./p')
                                 if p.get('class') not in ('small-label', 'supervisor-credentials'))
                details.append(f'<article><time>{escape(period)}</time>{detail}</article>')
            rows.append(f"""<details class="university" id="school-{i}">
<summary class="school-card">
<strong class="visually-hidden">{title}</strong>
<span class="crest" aria-hidden="true">{logo}</span>
<span class="school-more" aria-hidden="true"></span>
<span class="school-records">{''.join(compact)}</span></summary>
<div class="info">{''.join(details)}</div></details>""")
        return '<div id="academic-journey" role="group" aria-label="Appointments and education">' + ''.join(rows) + '</div>'

    def research(self):
        titles = ['Reconfigurable Circuits and Surfaces', 'Antennas and Arrays',
                  'W-Band and <span>Sub-THz</span> Systems']
        articles = self.byid('research').findall('.//article[@class="research-card"]')
        cards = []
        for name, card in zip(titles, articles, strict=True):
            image = research_picture(card.find('.//img'))
            caption = txt(card.find('.//p'))
            cards.append(f'<article class="topic">{image}<div><h3>{name}</h3>'
                         f'<p>{caption}</p></div></article>')
        return ''.join(cards)

    def home(self, visitors):
        get = self.byid
        pubs = get('publications')
        service = self.index.find('.//section[@class="section recognition-section"]')
        contact = after_heading(get('contact').find('div[@class="contact-copy"]'))
        panes = [
            panel('about', 'about', 'About', markup(get('about')[1]) + self.journey()),
            panel('experience', 'about', 'Experience &amp; education', markup(get('experience')[1])),
            panel('research', 'research', 'Research', self.research()),
            panel('projects', 'projects', 'Research projects', after_heading(get('projects'))),
            panel('teaching', 'teaching', 'Teaching', after_heading(get('teaching'))),
            panel('publications', 'publications', 'Selected publications', after_heading(pubs)),
            panel('service', 'service', escape(NAV['service']),
                  '<div id="recognition-title">' + after_heading(service) + '</div>'),
            panel('news', 'news', 'News', after_heading(get('news'))),
            panel('contact', 'contact', 'Get in touch', f'<div class="contact-copy">{contact}</div>' + visitors),
        ]
        # Fragment-only links preserve an incoming query and avoid a second pageview.
        return self.shell('\n'.join(panes), 'about', home_path='')

    def article(self, route, inner):
        key = {'portfolio': 'research', 'posts': 'news', 'year-archive': 'news',
               'teaching': 'teaching'}.get(route.split('/')[1], 'about')
        return self.shell('<div class="article-view">' + inner + '</div>', key)
