# Contributing to Stillvale

Use the development steps in the README and open a focused pull request. Include the operating system and desktop environment you tested. For visual changes, include a current screenshot. Keep the library usable offline.

## Add a wallpaper

1. Create an original landscape image at least 3840 × 2160. Keep the main subject clear of the outer edges and leave room for icons. Check the center crop at 16:10 and 21:9. Avoid franchise characters, logos, screenshots and promotional art.
2. Save a high-quality 4:4:4 JPEG in `ui/art` with a unique slug such as `snow-pass.jpg`. Add a 640 px wide JPEG with the same aspect ratio and filename in `ui/thumbs`. Use ASCII letters, numbers and hyphens. The `user-` prefix is reserved.
3. Add an object to `ui/catalog.json`. The ID matches the filename without the extension.

```json
{
  "id": "snow-pass",
  "title": "Snow Pass",
  "game": "Your game or collection",
  "tags": ["Winter", "Mountains", "Twilight"]
}
```

Optional fields include `aliases` (an array of search terms), `accent` (a light hex color for controls) and `focusY` (vertical banner crop position from 0 to 100 percent). The vertical crop sets the suggested Fill screen position. For character scenes include the fictional name in `character` and use `focusX` for horizontal framing on narrow displays. Keep both focus values between 0 and 100. The game and category menus populate automatically. The preview identifies photographs and generated illustrations. Include searchable subjects in the other tags.

4. List the filename, author, provenance, applicable license and attribution in ARTWORK.md. Disclose generated content. Only submit material you can redistribute and license. Keep existing credits intact.
5. Run the tests and check the large preview. Do not include local imports, development credentials or build products.

Code contributions are under MIT. Keep native commands narrowly scoped, pass file paths as arguments, and avoid exposing arbitrary file access to the webview.


## Add a photograph

Use an authentic photograph with explicit redistribution rights. Preserve the original JPEG, use the reserved `photo-` ID prefix and match the corresponding .jpg filename under `ui/art`. Copy the structure of the first catalog entry, including all fields in `photo`. Record the photographer, original title, location, source page, license and license URL. Verify the image-specific rights on the source page and credit the photograph in ARTWORK.md. The Photos view is reserved for photography. Check the banner and Fill screen framing at wide aspect ratios, then run the gallery and Rust tests.
