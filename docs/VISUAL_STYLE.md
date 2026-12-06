# Visual style: Can I Even Apply?

How the site should look and sound. Read this before changing anything in app/templates/ or app/static/. This file is about style only. It is not the project's DESIGN.md.

## 1. Visual Theme & Atmosphere

A calm, trusted, sharp tool for one anxious moment: an international student on F-1, usually a recent grad or about to graduate, staring at a job posting and wondering if they are even allowed to apply. The site answers that one question, shows its evidence, and gets out of the way.

It feels like a data explainer from a good newsroom set next to clean developer docs. Think of an NYT Upshot piece printed on good paper, where every claim has its source sitting right beside it, like a code sample in Stripe's docs.

It does not resemble:
- a job board (no feeds, filters, badges, or "recommended for you")
- a visa or immigration law firm (no seals, flags, navy and gold, or stock handshakes)
- a government form (no dense boxes, no fine print walls)
- a SaaS dashboard (no tiles, KPIs, sidebars, or traffic-light status chips)

One rule runs through everything: **our words are set in serif, anything quoted or counted is set in mono.** A student should be able to tell at a glance what the tool is saying and what the posting or the data actually says.

## 2. Color Palette & Roles

Warm paper and dark ink, one accent, no traffic lights. The verdict is carried by words and type weight, not by red and green.

| Hex | Name | Role |
|---|---|---|
| `#F3EFE7` | Paper | Page background |
| `#FBF9F4` | Sheet | Background of the verdict sheet, chart panels, and the paste box |
| `#1E1C19` | Ink | All primary text, verdict text, headlines |
| `#5F5A51` | Graphite | Secondary text: sources, captions, axis labels, helper text |
| `#D8D1C4` | Rule | Lines: borders, dividers, chart gridlines |
| `#2F5D5B` | Deep teal | Data: Level I bars and lines in charts, links |
| `#B9C7C3` | Mist | Data: "other wage levels" and any secondary series in charts |
| `#B4532A` | Clay | Accent: the "Check this posting" button, the one highlighted phrase in the evidence quote, and the hand-drawn underline under "what they do" |

Rules:
- No gradients anywhere.
- Clay appears in three places only: the main button, the highlighted words inside the quoted evidence, and the underline under "what they do".
- Charts use only Deep teal and Mist, with Rule for gridlines and Graphite for labels.
- Verdict differences come from wording, not color. Every verdict uses Ink.

## 3. Typography Rules

Two fonts, both free on Google Fonts, both with full Latin support.

- **Newsreader** (serif) for headlines, explanations, and body text. Editorial and readable, close in spirit to the NYT without its licensed fonts. The verdict is the exception: it is a passport stamp set in IBM Plex Mono, because it is a mark rather than a sentence.
- **IBM Plex Mono** for anything quoted from the posting, numbers in tables, SQL, chart labels, source names, and fetch dates. It plays the same role as Stripe's code blocks: the evidence.

| Use | Font | Desktop | Phone | Weight |
|---|---|---|---|---|
| Verdict stamp ("Open, with risk") | IBM Plex Mono | 15px / 1.25 | 13px / 1.25 | 500 |
| Section headline | Newsreader | 30px / 1.2 | 24px / 1.25 | 600 |
| Subheading | Newsreader | 22px / 1.3 | 19px / 1.3 | 500 |
| Body | Newsreader | 19px / 1.55 | 17px / 1.55 | 400 |
| Evidence quote, data, SQL | IBM Plex Mono | 16px / 1.5 | 15px / 1.5 | 400 |
| Captions, sources, axis labels | IBM Plex Mono | 13px / 1.4 | 12px / 1.4 | 400 |

- Sentence case everywhere. Verdicts are written as words, not shouted: "Closed", "Open, with risk", "Not mentioned".
- Body text line length stays between 60 and 75 characters.
- Numbers in tables are right-aligned mono.

## 4. Component Stylings

**Main button ("Check this posting").** Clay fill, Sheet-colored text, Newsreader 18px 600, 14px by 28px padding, 6px corner radius, no shadow, no icon. Hover darkens Clay by 8%. Disabled state is Rule fill with Graphite text, and the label changes to "Checking…" while a check runs. Every other button is a text button in Ink with an underline on hover.

**The intro.** The headline is one sentence, "The posting tells you what they say. Their H-1B filings tell you what they do.", with a hand-drawn Clay underline under "what they do". Under it, one smaller Graphite line: "Most postings never say whether they hire international applicants. When this one doesn't, we show you what the company has actually done." "What's an H-1B?" is a small teal link that expands the explanation. It is closed on arrival.

**The form.** One large paste box on Sheet with a 1px Rule border and a 2px Deep teal border on focus. While the box is empty and not focused, a Graphite IBM Plex Mono line cycles through three real posting snippets: a citizenship requirement, a "now or in the future" line, and a line that welcomes OPT/CPT. The cycle stops on focus. When the person prefers reduced motion, the first snippet stays still. Under the box, a "Try one" row of three text links (Silent, Closed, Welcoming) fills the box with a saved posting and selects the matching situation. It does not submit. The situation picker is three separate pills, CPT, OPT, and STEM OPT, each with one short line under the name: "During your degree", "After you graduate", "The 24-month extension". The selected pill is Ink with Sheet text. No dropdowns, no extra fields.

**The verdict sheet.** One Sheet panel with a 1px Rule border. Inside, in order: the verdict as a passport stamp, one sentence on what it means for this student's situation, then the evidence quote in a mono block with a 3px Ink left rule, the deciding words highlighted in Clay. The stamp is sentence-case IBM Plex Mono inside a rough double ring, rotated about seven degrees, in Ink for every verdict. A short press animation plays once. Reduced motion leaves the stamp still. Under the quote, one Graphite mono caption: "From the employer's text" or "From a job-board field, not the employer's text."

**Chart panels.** Each chart sits in a Sheet panel with its title in Newsreader 22px saying exactly what it counts and which fiscal years. Above the charts, a two- to three-sentence company takeaway in body text. Bars are flat, no rounded tops, horizontal axis labels, gridlines in Rule only on the value axis. The lottery note sits under the chart as a Graphite caption, not a banner.

**Follow-up box.** Directly under the charts. A single-line input with three example questions under it as plain text links (one about this employer, one comparing companies, one about the rules). Answers appear below in the same column: one sentence in body text, then a mono table or chart, then sources.

**About block (the person behind the tool).** Short, near the bottom: "Built by Valentina, an F-1 student who spent this semester asking the same question about every internship posting." No photo. One line linking to how it was tested.

**How it was tested (in place of testimonials).** No quotes from users. Instead, three plain facts in mono: postings and sentences tested, false "open" results, and cost per check. Example: "196 test cases · 0 told a student they could apply when they couldn't · about 2 cents per check." Each fact links to the method.

**Rules panel.** Collapsed by default, titled "Rules for CPT (3)" with the subtitle "What official USCIS and DHS pages say about your situation." When opened, two or three short bullets in body text, each with a mono source tag (site name and fetch date) that links out.

## 5. Layout Principles

- One reading column of 720px for text, widening to 1040px only for chart rows. Generous side margins on desktop, 20px on phone.
- No two neighbouring sections use the same layout. The sequence on a result page is:
  1. Form: full-width paste box with the picker under it
  2. Verdict sheet: one bordered panel, text-led
  3. Company takeaway and charts: two charts side by side on desktop, no panel around the takeaway
  4. Alternatives (only on Closed): a single comparison chart with employer names as the axis, no cards
  5. Follow-up: a plain input on the page background, no panel
  6. Rules: collapsed list
  7. About and testing: two short columns, then the footer
- Every screen has one strong visual element. The first screen is the paste box. After a check, it's the verdict line, then the charts, then the follow-up answer's chart.
- The page must not look like a text document. Break long text with the quote block, a chart, or a mono table before it reaches 120 words.
- Spacing uses an 8px scale. Sections are separated by 64px on desktop and 40px on phone, never by decorative dividers.

## 6. Depth & Elevation

Flat. Depth comes from the Paper vs Sheet contrast and 1px Rule borders, never from shadows.

- No drop shadows on cards, panels, or buttons.
- The only raised element is the paste box on focus, shown with a border change, not a shadow.
- Nothing floats, sticks, or overlaps content, apart from a small "Back to top" text link on phone.
- Corner radius is 6px on the button and inputs, 10px on panels, 0 on charts.

## 7. Do's and Don'ts

**Do**
- Quote the posting's exact words for every verdict.
- Say what each chart counts and which years, in its title.
- Put the most important thing first on every screen.
- Keep the student's next step obvious: paste, check, then ask a follow-up.

**Don't: how the page looks**
- No small labels or numbers above headings ("VERDICT", "01", "STEP 2").
- No huge all-caps headlines, including the verdict.
- No rows of identical cards. The sample postings are text links, not a card grid.
- No big numbers used as decoration. A number appears only inside a sentence, table, or chart.
- No traffic-light colors (red, amber, green) for verdicts.
- No generated photos of people, no stock photos, no illustrations, no logo mark, no emoji. The Clay underline and the stamp ring are the two drawn marks.
- No panels inside panels.

**Don't: how it moves**
- No confetti or celebration when the verdict is Open.
- No fake progress bars and no timer that advances on its own. While a check runs, the lines wait until that stage actually starts: "Reading the fine print", "Asking three times to be sure", "Pulling four years of filings", "Checking the official rules". A closed posting never marks the last two, because those stages do not run.
- No parallax, scroll-triggered fades, or bouncing elements.
- No auto-playing anything, except the empty paste box cycling three quoted lines until it is focused. That cycle does not run when the person prefers reduced motion. The stamp plays one short press and then stays still. Charts appear without animation.

**Don't: how the copy sounds**
- No italic one-liners between sections.
- No two short phrases set against each other ("Less guessing. More applying.").
- No hype words: "unlock", "empower", "seamless", "AI-powered", "magic".
- No exclamation marks.
- No advice the tool can't stand behind. History describes what a company did; it never says "you should apply."
- Closed is stated calmly and directly, without warning icons or alarm words. Open is stated plainly, without celebration.

## 8. Responsive Behavior

- Design for 390px first. Most students will paste from their phone after reading a posting on Handshake or LinkedIn.
- Phone: one column. The situation picker stays as a three-part row. The verdict sheet fills the width. Charts stack, 240px tall, with horizontal axis labels kept short (FY23, FY24). Tables scroll sideways inside their own area, never the whole page.
- Tablet (600 to 1024px): one column, charts side by side only above 800px.
- Desktop: the 720px text column and the 1040px chart row described in section 5.
- Tap targets are at least 44px tall. The evidence quote never truncates. It wraps.

## 9. Agent Prompt Guide

When you change the page:
- Do not change the meaning of any copy, the verdict wording, the order of the sections, or where any button or link leads. Ask first if a change seems needed.
- Use only the colors in section 2, in their stated roles, and only the two fonts in section 3.
- Our words in Newsreader, the posting's words and all data in IBM Plex Mono. Check every new element against that rule.
- Keep verdict logic, the card schema, and the JSON card from POST /check untouched. A request that accepts a stream may also receive progress events for the stages the check actually runs. Everything else on the page lives in app/templates/ and app/static/.
- Use the saved demo cards to check every state: Open, Open with risk, Closed, Not mentioned, Unclear, a Closed card with alternatives, and a card with no history.
- At the end, go through section 7 line by line, fix anything that breaks it, and list in the pull request description each rule you checked.
- Attach screenshots at 1280px and 390px wide.
