# Contributing to Stillvale

Use the development steps in the README and open a focused pull request. Include the operating system and desktop environment you tested. For visual changes, include a current screenshot. Keep the library usable offline.

## Add a wallpaper

1. Create an original landscape PNG. Keep the main subject clear of the outer edges and leave room for icons. Check the center crop at 16:10 and 21:9. Avoid franchise characters, logos, screenshots and promotional art.
2. Save the image in `ui/art` as a unique slug such as `snow-pass.png`. Use ASCII letters, numbers and hyphens. The `user-` prefix is reserved.
3. Add an object to `ui/catalog.json`. The ID matches the filename without the extension.

```json
{
  "id": "snow-pass",
  "title": "Snow Pass",
  "game": "Your game or collection",
  "tags": ["Winter", "Mountains", "Twilight"]
}
```

Optional fields include `aliases` (an array of search terms), `accent` (a light hex color for controls) and `focusY` (vertical banner crop position from 0 to 100 percent). These fields only affect the gallery. The game and category menus populate automatically. The first tag appears in the preview. Include searchable subjects in the other tags.

4. List the filename, author, provenance, applicable license and attribution in ARTWORK.md. Disclose generated content. Only submit material you can redistribute and license. Keep existing credits intact.
5. Run the tests and check the large preview. Do not include local imports, development credentials or build products.

Code contributions are under MIT. Keep native commands narrowly scoped, pass file paths as arguments, and avoid exposing arbitrary file access to the webview.
