"""Five small built sites, one known-good blog post each, written the way five kinds of stack write their HTML (#58):

  astro      landmarks, hashed data-astro-cid attributes, the cover named by the structured data (/_astro/...)
  nextjs     <div id="__next">, CSS-module class names and no <header>/<footer> tags, next/image srcset
  hugo       a classic theme: no <main>, header/footer/content as plain divs, a cover with no structured-data image
  wordpress  the default theme's classes (site-header, entry-content, wp-block-details, wp-block-table with figcaption)
  builder    a site-builder export: every part a div with the builder's classes

The same facts on every site (example.com, a made-up author), so a seeded fault means the same thing everywhere.
`page(stack, *faults)` returns the HTML; FAULTS names what each fault changes."""
import json

LD_IMAGE = {"astro": "https://www.example.com/_astro/mowing-cover.Ab12Cd.webp", "nextjs": "https://www.example.com/images/mowing-cover.jpg",
            "wordpress": "https://www.example.com/wp-content/uploads/2026/11/mowing-cover.jpg", "hugo": None, "builder": None}

QA = [("How high should I mow?", "Three inches suits most lawns. Cut a third at most."),
      ("When is the best time to mow?", "Weekly in spring is right for most lawns. Less in summer."),
      ("Should I bag clippings?", "No, leave them on the lawn. They feed it.")]


def ld(stack):
    post = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": "Best mowing height", "dateModified": "2026-11-18",
            "author": {"@type": "Person", "name": "Pat Doe", "url": "https://www.example.com/author/pat/"}}
    if LD_IMAGE[stack]:
        post["image"] = {"@type": "ImageObject", "url": LD_IMAGE[stack]}
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in QA]}
    org = {"@context": "https://schema.org", "@type": "Organization", "@id": "https://www.example.com/#organization", "name": "Example",
           "url": "https://www.example.com/"}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.example.com/"},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": "https://www.example.com/blog/"},
        {"@type": "ListItem", "position": 3, "name": "Best mowing height"}]}
    return json.dumps([post, faq, org, crumbs])


def faq(summary_h3=True, cls=""):
    return "".join(f'<details{cls}><summary>{"<h3>" + q + "</h3>" if summary_h3 else q}</summary><p>{a}</p></details>' for q, a in QA)


TABLE = "<table><caption>Mower prices</caption><tr><th>Mower</th><th>Price</th></tr><tr><td>A</td><td>$300</td></tr></table>"
SOURCE = "Sources: each maker's price page, checked Nov 18, 2026."
CTA = '<p>Quote in a day: <a class="btn btn-primary" href="/contact/">Get a quote</a> for a lawn quote in a day.</p>'
DISCLOSURE = "We are a lawn-care partner of the mower brands below."
CRUMBS = ('<nav aria-label="Breadcrumb"><ol><li><a href="/">Home</a></li><li><a href="/blog/">Blog</a></li>'
          "<li>Best mowing height</li></ol></nav>")
LEFT = "5 min left"          # the reading aid, found by its words on every stack
NEXT_LINK = '<a href="/blog/mowing-in-spring/">Mowing in spring</a>'
# the "read next" part: by meaning (a labelled nav, aside or section) on three stacks, a plain div that the design map names on two
READ_NEXT_LABELLED = f'<aside aria-label="Read next"><h2>Read next</h2>{NEXT_LINK}</aside>'
READ_NEXT_DIV = f'<div class="related-posts"><h2>Read next</h2>{NEXT_LINK}</div>'


def _astro():
    return f"""<html><head><title>Best mowing height</title><script type="application/ld+json">{{LD}}</script></head><body>
<header class="astro-hdr" data-astro-cid-a1b2c3><a href="/">Example</a><a class="btn" href="/contact/">Get a quote</a></header>
<main data-astro-cid-a1b2c3><article data-astro-cid-z9y8>
<h1>Best mowing height</h1>
{CRUMBS}
<p>By <a rel="author" href="/author/pat/">Pat Doe</a> · Updated <time datetime="2026-11-18">Nov 18, 2026</time> · {LEFT}</p>
<p>{DISCLOSURE}</p>
<figure><img src="/_astro/mowing-cover.Ab12Cd.webp" alt="A lawn being mowed" data-astro-cid-z9y8></figure>
<h2>Prices</h2>{TABLE}<p>{SOURCE}</p>
<h2>Frequently asked questions</h2>{faq()}
<h2>Next</h2>{CTA}
{READ_NEXT_LABELLED}
</article></main>
<footer data-astro-cid-a1b2c3><a href="/about/">About</a></footer></body></html>"""


def _nextjs():
    return f"""<html><head><title>Best mowing height</title><script type="application/ld+json">{{LD}}</script></head><body><div id="__next">
<div class="SiteHeader_root__a1B2c"><a href="/">Example</a><a class="btn" href="/contact/">Get a quote</a></div>
<main class="Page_main__q7W2e"><div class="Post_body__m3N4o">
<h1 class="Post_title__p0">Best mowing height</h1>
{CRUMBS}
<div class="PostMeta_row__k8"><a class="Byline_author__u1" href="/author/pat/">Pat Doe</a> · Updated <time datetime="2026-11-18T09:00:00.000Z">Nov 18, 2026</time> <span class="ReadTime_left__x1">{LEFT}</span></div>
<p>{DISCLOSURE}</p>
<img alt="A lawn being mowed" srcset="/_next/image?url=%2Fimages%2Fmowing-cover.jpg&amp;w=640&amp;q=75 1x, /_next/image?url=%2Fimages%2Fmowing-cover.jpg&amp;w=1080&amp;q=75 2x" src="/_next/image?url=%2Fimages%2Fmowing-cover.jpg&amp;w=1080&amp;q=75">
<h2>Prices</h2><div class="Table_wrap__t5">{TABLE}</div><p class="Table_source__s6">{SOURCE}</p>
<h2>Common questions</h2><div class="Faq_list__f2">{faq()}</div>
<h2>Next</h2>{CTA}
<nav class="ReadNext_root__r2" aria-label="Read next"><h2>Read next</h2>{NEXT_LINK}</nav>
</div></main>
<div class="SiteFooter_root__z9Y8x"><a href="/about/">About</a></div></div></body></html>"""


def _hugo():
    return f"""<html><head><title>Best mowing height</title><script type="application/ld+json">{{LD}}</script></head><body>
<div class="masthead"><a class="site-title" href="/">Example</a><a class="btn" href="/contact/">Get a quote</a></div>
<div id="content" class="content"><div class="post-single">
{CRUMBS}
<h1 class="post-title">Best mowing height</h1>
<div class="post-meta">By <a href="/author/pat/">Pat Doe</a> · Updated <time datetime="2026-11-18">Nov 18, 2026</time> · {LEFT}</div>
<p>{DISCLOSURE}</p>
<div class="featured"><img src="/images/lawn-at-dawn.jpg" alt="A lawn being mowed"></div>
<div class="post-body">
<h2>Prices</h2>{TABLE}<p>{SOURCE}</p>
<h2>FAQ</h2>{faq()}
<h2>Next</h2>{CTA}
</div>{READ_NEXT_DIV}</div></div>
<div class="colophon"><a href="/about/">About</a></div></body></html>"""


def _wordpress():
    return f"""<html><head><title>Best mowing height</title><script type="application/ld+json">{{LD}}</script></head><body class="post-template-default single">
<div id="page" class="site"><header id="masthead" class="site-header"><a href="/" rel="home">Example</a><a class="wp-block-button__link btn" href="/contact/">Get a quote</a></header>
<main id="main" class="site-main"><article id="post-12" class="post-12 post type-post status-publish hentry">
{CRUMBS}
<header class="entry-header"><h1 class="entry-title">Best mowing height</h1>
<div class="entry-meta"><span class="byline">By <span class="author vcard"><a class="url fn n" href="/author/pat/">Pat Doe</a></span></span>
<span class="posted-on">Updated <time class="entry-date published updated" datetime="2026-11-18T09:00:00+00:00">November 18, 2026</time></span> <span class="reading-time">{LEFT}</span></div></header>
<div class="post-thumbnail"><img class="attachment-post-thumbnail wp-post-image" src="/wp-content/uploads/2026/11/mowing-cover-1024x683.jpg" alt="A lawn being mowed"></div>
<div class="entry-content"><p>{DISCLOSURE}</p>
<h2 class="wp-block-heading">Prices</h2><figure class="wp-block-table">{TABLE}<figcaption class="wp-element-caption">{SOURCE}</figcaption></figure>
<h2 class="wp-block-heading">Frequently Asked Questions</h2>{faq(summary_h3=False, cls=' class="wp-block-details"')}
<h2 class="wp-block-heading">Next</h2>{CTA}
</div></article>
<nav class="navigation post-navigation" aria-label="Read next"><h2 class="screen-reader-text">Read next</h2>{NEXT_LINK}</nav></main>
<footer id="colophon" class="site-footer"><a href="/about/">About</a></footer></div></body></html>"""


def _builder():
    return f"""<html><head><title>Best mowing height</title><script type="application/ld+json">{{LD}}</script></head><body>
<div class="page-wrapper"><div class="navbar w-nav"><a class="brand w-nav-brand" href="/">Example</a><a class="button w-button" href="/contact/">Get a quote</a></div>
<div class="main-content"><div class="blog-post-wrap w-container">
{CRUMBS}
<h1 class="heading-xl">Best mowing height</h1>
<div class="post-info">By <a class="author-link" href="/author/pat/">Pat Doe</a> · Updated <time datetime="2026-11-18">Nov 18, 2026</time> · {LEFT}</div>
<p class="paragraph">{DISCLOSURE}</p>
<div class="blog-hero"><img class="image-cover" src="https://cdn.example.com/66a1f0/lawn-photo.jpg" alt="A lawn being mowed"></div>
<div class="rich-text w-richtext">
<h2>Prices</h2>{TABLE}<p>{SOURCE}</p>
<h2>Got questions?</h2>{faq()}
<h2>Next</h2>{CTA}
</div>{READ_NEXT_DIV}</div></div>
<div class="footer-section"><a class="footer-link" href="/about/">About</a></div></div></body></html>"""


BUILDERS = {"astro": _astro, "nextjs": _nextjs, "hugo": _hugo, "wordpress": _wordpress, "builder": _builder}
STACKS = list(BUILDERS)

# fault -> (the check that must FAIL, [(old, new) swaps]). "{old}" swaps are applied to the page's own HTML.
FAULTS = {
    "missing alt": ("post.cover", [('alt="A lawn being mowed"', 'alt=""')]),
    "FAQ mismatch": ("faq.schema-equal", [("Less in summer.</p>", "Less in late summer, and never in a drought.</p>")]),
    "stale date": ("geo.updated", [('datetime="2026-11-18', 'datetime="2025-03-02')]),
    "raw booking link": ("cta.one-path", [(CTA, CTA + '<p><a href="https://calendly.com/example/intro">Pick a time</a></p>')]),
    "missing source line": ("geo.table-sources", [(SOURCE, "")]),
}
# what each seeded fault's FAIL must say, so a FAIL for some other reason never passes for the fault (#58)
FAULT_SAYS = {
    "missing alt": r"the cover has no alt text",
    "FAQ mismatch": r"A2 differs from the markup",
    "stale date": r"dateModified 2026-11-18 differs from the shown 2025-03-02",
    "raw booking link": r"raw booking link https://calendly\.com/example/intro",
    "missing source line": r"table 'Mower prices' lacks a source",
}
CFG = {"house_components": False,   # the fixtures are sites with their own design: the kit's house components are recommendations
       "site_url": "https://www.example.com", "name": "Example", "product": "Example",
       "default_author": {"name": "Pat Doe", "path": "/author/pat/", "slug": "pat"},
       "disclosure_pattern": r"\bwe are a [\w-]+ partner\b", "conversion_path": "/contact/",
       "cta": {"label": "Get a quote", "contact_path": "/contact/", "reason_words": "quote|day"}}


def page(stack, *faults, title="Best mowing height"):
    html = BUILDERS[stack]().replace("{LD}", ld(stack)).replace("Best mowing height", title)
    for f in faults:
        for old, new in FAULTS[f][1]:
            assert old in html, (stack, f, old)
            html = html.replace(old, new)
    return html


def approve_design(project):
    """The owner's signed approval of the project's design.json (what `growth approve design` records): the gate reads the learned
    map and names only after it. A test stands in for the owner's terminal here by calling the library the command uses."""
    import approvals
    import site_design
    d = site_design.read_json(project / "design.json")
    return approvals.record(project / "docs", "design", "design", approvals.design_content(d), "test: the owner approved the design")
