# Design — عطاری (Apothecary)

The shop is read like a dispensary ledger: porcelain ground, hairline rules, a sticky index, and stock listed as rows rather than tiles. It refuses the four-up picture card grid and the decorative hero it replaced.

## Ground

- Porcelain `#f2f5f1` page, paper `#fbfdfb` for surfaces and inputs.
- Ink `#15272c` for text and the primary button; secondary `#5b706a`; rules `#d5ded8` and `#b7c6bd`.
- Colour is information, not decoration: clinical green `#1d5c46` marks the current filter, links, and focus; blue `#2b5c96` is reserved for long-form links. Nothing is filled with brand colour except the count badge.

## Form

- Rules do the layout: 1px hairlines separate every row, section, and field. No card shadows, no rounded panels beyond a 3px corner.
- A sticky index column on the left (six categories as a ruled list), offers and catalog in one column to its right.
- The catalog is a list: 84px framed thumbnail, title and key claim, an outlined inquiry stamp, then the add control — scanned top to bottom like a stock sheet.
- Type is **Shabnam** (SIL OFL, self-hosted) at 15px/1.68 with tighter display tracking; its rounder counters read like a printed leaflet rather than a web default. The monospaced voice is kept for measured data only — result counts, row numbers, quantities, totals, order codes.
- The product detail is a specification sheet: a framed plate pinned beside a ruled description and a numbered list (`01…`) of specifications, closed by a ruled action row.
- The wordmark is printed in ink, not boxed.

## Interaction

- Rows warm to paper white on hover; the title turns clinical green.
- Filters are underline tabs, not pills; the active one keeps a 2px green base.
- The cart panel is a paper document: ruled summary rows, monospaced values, square controls.

## Composition

The page is a document, not a storefront with rules added:

- **Masthead** — the title occupies the left two thirds of a ruled band, the sentence and action sit under it, and the photograph drops to a 230px-wide plate spanning the full measure beneath. There is no image-beside-copy hero.
- **Ledger** — the catalog carries a real column header (`ردیف / کالا / استعلام / افزودن`) and every row is numbered `01…14` in a 34px gutter in the monospaced voice.
- **Receipt** — the cart summary is dashed-rule paper with monospaced amounts, not a card.
- **Index** — the sticky left column stays a ruled list of categories.

## Responsive

- Below 1040px the masthead folds to one column and the plate shrinks to 200px.
- The ledger header and row numbers retire below 620px, where the action moves to its own full-width line and the thumbnail stays.

## Mobile chrome

Below 760px an ink bar pins to the bottom of the viewport with the live count in the monospaced voice and one "مشاهدهٔ سبد" action on clinical green, its top edge cut by a 2px rule. It retires while the cart dialog is open.

## Motion

Nothing translates on hover: rows warm to paper white, titles turn green, and the photograph scales inside its frame. Rules carry the state.
## Surfaces

The overlay is a **document**, 760px wide, laid out in columns.

- **Product detail** — a two-column sheet (framed plate beside a numbered specification list) closed by a ruled action row that sits at the inline-end.
- **Cart** — two columns: the item list on the left, a sticky ruled summary on the right with the actions as a stacked block.
- **Checkout** — labelled rows: a 112px label column, a full-width field, hairline separation, and actions right-aligned at the foot.
- **Favourites** — table rows with the plate, the title, and its action in three aligned columns.

