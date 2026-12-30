# Bloodletter

A static site generator for blogs, written in [Blood](https://github.com/anomalyco/blood).
Posts are Markdown, layouts are templates, and mistakes in either stop the build with a
message saying where.

You need [Blood 0.0.25](https://github.com/anomalyco/blood) to build it. Blood is pre-alpha, so other
versions may not work.

```sh
blood build -o bloodletter
./bloodletter serve SITE [PORT]       # preview on http://localhost:4000, rebuilding on changes
./bloodletter build SITE OUT [TIME]   # TIME, e.g. "2026-12-28 16:23:02 +00:00", repeats an earlier build
./bloodletter markdown FILE           # render one Markdown file
```

Try it with `./bloodletter serve example`. To run it from anywhere:

```sh
ln -s "$PWD/bloodletter" ~/.local/bin/bloodletter
```

## A site

```
bloodletter.yml      settings
src/*.md, *.html     pages; about.md is at /about/
src/_posts/          a collection, if the settings name it
src/_layouts/        templates that go around a page
src/_partials/       pieces that templates include
src/_data/           JSON and YAML files for templates
src/anything else    copied as it is
```

`bloodletter.yml` needs a `url`. The rest is optional:

```yaml
title: The Soup Notebook
url: https://soup.example
description: Three soups and how to make them.
locale: en_US
twitter: {username: soup}

collections:
  recipes:
    permalink: /recipes/:slug/    # :year :month :day :slug, or :name for the exact file name
    layout: recipe
  suppliers:                      # no permalink, so only templates use these

defaults: {image: /soup.jpg}      # for pages that don't set an image

feed: {collection: recipes, limit: 10, generator_url: https://example.com}

assets:
  manifest: manifest.json         # from asset names to built file names
  url: /static/
  build: node esbuild.config.js   # `serve` runs these two
  watch: node esbuild.config.js --watch
  touch: styles/refresh.css       # `serve` rewrites this after a change, for Tailwind

atproto:                          # see "standard.site records"
  did: did:plc:abc
  collection: recipes
  since: 2020-01-01               # leaves out older pages
  icon: /icon.png                 # square, at least 256 pixels and at most 1 MB
```

Any other setting is there for templates, as `site.name`.

### Pages

Front matter can set `title`, `date`, `layout`, `description`, `image`, `tags`, `permalink`,
`author`, `excerpt` and anything else a template wants. `published: false` leaves a page out.
`draft: true` builds it, but leaves it out of lists, the feed and the sitemap.

A page can list a collection, a few at a time:

```yaml
paginate: {collection: posts, per_page: 10}
```

Or be written once for each tag:

```yaml
title: Posts tagged with :prototype-term
permalink: /tags/:term
prototype: {collection: posts, term: tags}
paginate: {per_page: 10}
```

The Markdown is the part of kramdown that one blog needed. Anything else, such as a table,
stops the build.

## Templates

A small part of Jinja:

```html
{# A comment #}
<h1>{{ page.title }}</h1>
{% if page.tags %}
  {% for tag in page.tags %}{{ tag }}{% if not loop.last %}, {% endif %}{% endfor %}
{% elif page.draft %}
  Draft
{% endif %}
{% include "card" post=page %}
{{ content | raw }}
```

- Values are escaped unless they end in `| raw`.
- Conditions use `and`, `or`, `not`, `==`, `!=`, `<` and `>`. Nothing, `false`, blank text and
  empty lists count as false.
- A tag alone on a line leaves no blank line behind.
- A layout's front matter can name the layout it goes inside.
- Partials see everything the template around them does, plus the values they are given.
- An unknown name, filter or partial stops the build. So does a field no page has.

| Name | What it is |
|---|---|
| `page` | `title`, `url`, `date`, `description`, `image`, `tags`, `draft`, `collection`, `layout`, `content`, `webmentions`, `atproto_uri` and its front matter |
| `content` | the page's HTML, or that of the layout inside this one |
| `seo` | the title, description and social tags for the `<head>` |
| `site` | `bloodletter.yml`, plus `host` and `atproto_uri` |
| `collections` | each collection's pages, newest first, without drafts |
| `data` | the files in `_data`, by name |
| `paginator` | on a page that lists: `items`, `page`, `total_pages`, `total`, `previous`, `next` |
| `loop` | in a `for`: `index` (from 1), `first`, `last`, `length` |
| `now`, `preview` | the build time, and whether this is `serve` |

| Filter | |
|---|---|
| `date: "%-d %B %Y"` | formats a date |
| `default: "x"` | used when the value counts as false |
| `join: ", "`, `size`, `first`, `take: 2`, `drop: 2` | for lists |
| `by_year` | groups pages into records with `year` and `items` |
| `number` | `12345` as `12,345` |
| `slug` | text made safe for a URL |
| `asset` | the built address of an asset in the manifest |
| `first_paragraph` | the first `<p>` in some HTML |
| `json` | JSON that is safe inside a `<script>` |
| `raw` | leaves HTML as it is |

## Webmentions and GitHub contributions

`build` and `serve` never use the network. Two separate programs save data for them:

```sh
blood build webmentions.main -o bl-webmentions
blood build contributions.main -o bl-contributions
./bl-webmentions HOST SITE/src/_data/webmentions.json       # needs WEBMENTION_IO_TOKEN
./bl-contributions USER SITE/src/_data/contributions.json
```

Both need `curl`, and keep the saved file if they can't reach the network. Bloodletter matches
saved webmentions to pages as `page.webmentions`, with `total`, `replies`, `likes` and
`reposts`. Contributions are ordinary data, with positions worked out ready to draw.

## standard.site records

[standard.site](https://standard.site) records tell Bluesky and other ATProto apps about a
blog and its posts. With `atproto` in the settings, a build works out each record's address and
writes `.well-known/site.standard.publication`. The layout needs to link to the records:

```html
{% if page.atproto_uri %}
<link rel="site.standard.document" href="{{ page.atproto_uri }}">
{% endif %}
{% if page.atproto_uri or page.url == "/" %}
<link rel="site.standard.publication" href="{{ site.atproto_uri }}">
{% endif %}
```

A separate program publishes them:

```sh
blood build atproto.main -o bl-atproto
./bl-atproto SITE --dry-run       # shows what would change
./bl-atproto SITE                 # needs ATPROTO_APP_PASSWORD
```

- It needs `curl`. It only sends records that have changed, and keeps fields other tools add.
- Drafts have no records. It never deletes a record, but lists those whose page is gone.
- A record's address comes from the page's URL and date, so changing either makes a new record.
- Run it in the same time zone as the build, for example with `TZ=UTC`, because dates without a
  zone use the machine's.

## Good to know

- `serve` builds into `SITE/output`. If a build fails, the page shows why and the last good
  build stays up. Pages for deleted posts stay in `output` until you clear it.
- `serve` runs the commands in the site's `assets` settings, so only serve sites you trust.
- Dates without a zone use the machine's time zone.
- `python3 tools/compare.py WANT GOT` compares two builds.
- `tools/build-linux.sh DIR` builds all four programs for Linux. It needs a clang wrapper with
  an Ubuntu 22.04 sysroot and `ld.lld`; see Blood's `docs/targets.md`.

## License

MIT. The highlighting rules come from [Rouge](https://github.com/rouge-ruby/rouge) and the
Markdown behaviour from [kramdown](https://kramdown.gettalong.org); see `THIRD_PARTY_LICENSES`.
