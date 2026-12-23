# moonweft

<a href="https://github.com/mel-edo/moonweft"><img align="right" src="https://img.shields.io/github/repo-size/mel-edo/moonweft?style=for-the-badge&color=68217a&labelColor=1a1a24" alt="Repo Size" /></a>
Welcome to **moonweft**! This is my personal website,

I'm building this space to serve as a creative outlet and a living collection of my projects, notes, and diverse interests. The goal is to make it as cool and expressive as possible!

> Check out the live site [here](https://meledo.me/)

## Notes

- **Blog posts**: write Markdown in `content/`, then run `python3 scripts/bake.py`. The script generates posts with reading time, a table of contents, syntax highlighting, and next/previous post links.
- **Gallery captions & locations**: add entries by photo id (filename stem) in `data/gallery-meta.json`, e.g.:

  ```json
  {
    "PXL_20261024_184929622": {
      "caption": "A quiet evening",
      "location": "Somewhere nice"
    }
  }
  ```

  Then run `scripts/gallery_upload.py` when processing photos (or edit `data/gallery-data.json` directly).
- **Fonts**: self-hosted under `assets/fonts/` and declared in `styles/fonts.css`. No Google Fonts requests at runtime.
- **SEO**: `robots.txt`, `sitemap.xml`, Open Graph/Twitter metadata, and a themed `404.html` are included.