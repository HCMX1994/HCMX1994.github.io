"""Render the sidebar from the same profile, collections and metrics as the main build."""
from calendar import month_name
from html import escape
from lxml import html

NAV = {
    'journey': 'Journey', 'about': 'About', 'research': 'Research', 'publications': 'Papers',
    'teaching': 'Teaching', 'service': 'Service', 'news': 'News',
}

# Keep the primary routes in the header. Secondary links only lead to other views.
RELATED = {
    'journey': [('/#experience', 'Full history')],
    'research': [('/#projects', 'Projects')],
    'news': [('/year-archive/', 'News archive')],
}


def markup(node):
    return html.tostring(node, encoding='unicode', with_tail=False)


def txt(node):
    return escape(' '.join(node.text_content().split()))


def after_heading(node):
    return ''.join(markup(child) for child in list(node)[1:] if isinstance(child.tag, str))


def panel(anchor, section, title, body, subtitle='', action=''):
    links = ''.join(f'<a href="{url}">{label} <span aria-hidden="true">→</span></a>'
                    for url, label in RELATED.get(anchor, []))
    if links:
        action = f'<nav class="sub" aria-label="Related pages">{links}</nav>'
    heading = 'h1' if anchor == 'journey' else 'h2'
    intro = ' intro' if anchor == 'journey' else ''
    label = f'<p>{subtitle}</p>' if subtitle else ''
    return f"""<section id="{anchor}" class="pane" data-section="{section}" data-title="{title}">
<div class="heading{intro}"><div><{heading}>{title}</{heading}>{label}</div>{action}</div>
{body}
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

    def shell(self, main, key):
        def active(name):
            return ' aria-current="page"' if name == key else ''
        links = [f'<a href="/#{name}" data-nav="{name}"{active(name)}>{label}</a>'
                 for name, label in NAV.items()]
        nav = (''.join(links[:4])
               + '<button class="nav-more" type="button" aria-controls="more-links" aria-expanded="false" hidden>More</button>'
               + '<div class="more-links" id="more-links">' + ''.join(links[4:]) + '</div>')
        return f"""<div class="shell">
<aside class="identity" aria-label="Profile"><div class="rail">
<div class="portrait"><img src="/images/xuekang-liu-airport.jpg" fetchpriority="high" width="5273" height="3515" alt="{self.name}"></div>
<div class="name" id="hero-title"><span>{self.name}</span><p>{self.credentials}</p></div>
<div class="roles" id="roles">{self.roles}</div>
<nav class="rail-links" aria-label="Profile links">
<button type="button" class="role-toggle" aria-controls="roles" aria-expanded="false">All roles</button>
<a class="connect" href="/#contact">Get in touch <span aria-hidden="true">→</span></a>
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
        prior_role = ' <span class="prior-role"><span aria-hidden="true">· </span>Former&nbsp;postdoc</span>'
        titles = [('Lecturer (Assistant Professor)', 'Former postdoc'),
                  ('Honorary Research Fellow', 'Former postdoc'),
                  ('PhD in Engineering',), ('Master’s', 'BEng')]
        desc = [titles[0][0] + prior_role, titles[1][0] + prior_role,
                titles[2][0], ' &amp; '.join(titles[3])]
        schools = self.byid('academic-journey').findall('.//li')
        for i, (li, records, summary) in enumerate(zip(schools, entries, desc, strict=True)):
            title = txt(li.find('a/strong'))
            date = txt(li.find('a/span[@class="overview-date"]'))
            if records[0].get('id') == 'lancaster-lecturer':
                # The Lancaster appointments are separated by a year at Imperial.
                previous = escape(records[1][0].text.strip().replace('June ', 'Jun '))
                date += f' <span class="prior-date"><span aria-hidden="true">· </span>{previous}</span>'
            logo = markup(li.find('a/span/img'))
            details = []
            # On phone cards, put each role directly above its dates.
            compact = []
            for number, (entry, label) in enumerate(zip(records, titles[i], strict=True)):
                period = entry[0].text.strip()
                short = ' '.join(w[:3] if w in month_name else w for w in period.split())
                # Give the two current appointments the same two-line rhythm.
                role = escape(label)
                if number == 0 and i in (0, 1):
                    role = role.replace(' ', '<br>', 1)
                compact.append(f'<span><span>{role}</span><time>{escape(short)}</time></span>')
                detail = ''.join(markup(p) for p in entry.findall('./p')
                                 if p.get('class') not in ('small-label', 'supervisor-credentials'))
                details.append(f'<article><time>{escape(period)}</time>{detail}</article>')
            rows.append(f"""<details class="university" id="school-{i}">
<summary class="school-card">
<span class="org"><time>{date}</time><strong>{title}</strong><span>{summary}</span></span>
<span class="crest" aria-hidden="true">{logo}</span>
<span class="school-more" aria-hidden="true"></span>
<span class="school-records">{''.join(compact)}</span></summary>
<div class="info">{''.join(details)}</div></details>""")
        return '<div id="academic-journey" role="group" aria-label="Appointments and education">' + ''.join(rows) + '</div>'

    def research(self):
        topics = [
            ('Reconfigurable circuits and surfaces', None, 0),
            ('Antennas and arrays', '/portfolio/portfolio-4/', 2),
            ('W-band and sub-THz systems', '/portfolio/portfolio-1/', None),
        ]
        cards = []
        papers = self.byid('publications').findall('.//article')
        articles = self.byid('research').findall('.//article[@class="research-card"]')
        for (name, prototype, number), card in zip(topics, articles, strict=True):
            image = markup(card.find('.//img'))
            caption = txt(card.find('.//p'))
            actions = []
            if prototype:
                actions.append(f'<a class="action" href="{prototype}">View prototype →</a>')
            if number is not None:
                url = escape(papers[number].find('.//h3/a').get('href'))
                actions.append(f'<a class="action" href="{url}">Related paper ↗</a>')
            else:
                actions.append('<a class="action" href="/#hasc-project">HASC project →</a>')
            cards.append(f"""<article class="topic">{image}<div><h3>{name}</h3><p>{caption}</p>
<div class="actions">{''.join(actions)}</div></div></article>""")
        return ''.join(cards)

    def home(self, visitors):
        get = self.byid
        pubs = get('publications')
        service = self.index.find('.//section[@class="section recognition-section"]')
        contact = after_heading(get('contact').find('div[@class="contact-copy"]'))
        panes = [
            panel('journey', 'journey', 'Academic journey', self.journey()),
            panel('about', 'about', 'About', markup(get('about')[1]),
                  txt(self.index.find('.//div[@class="hero-intro"]/p'))),
            panel('experience', 'journey', 'Experience &amp; education', markup(get('experience')[1])),
            panel('research', 'research', 'Research', self.research()),
            panel('projects', 'research', 'Research projects', after_heading(get('projects'))),
            panel('publications', 'publications', 'Selected papers', after_heading(pubs),
                  action=markup(pubs[0].find('a'))),
            panel('teaching', 'teaching', 'Teaching', after_heading(get('teaching'))),
            panel('service', 'service', 'Academic service &amp; recognition',
                  '<div id="recognition-title">' + after_heading(service) + '</div>'),
            panel('news', 'news', 'News', after_heading(get('news'))),
            panel('contact', 'contact', 'Get in touch', f'<div class="contact-copy">{contact}</div>' + visitors),
        ]
        return self.shell('\n'.join(panes), 'journey')

    def article(self, route, inner):
        key = {'portfolio': 'research', 'posts': 'news', 'year-archive': 'news',
               'teaching': 'teaching'}.get(route.split('/')[1], 'journey')
        return self.shell('<div class="article-view">' + inner + '</div>', key)
