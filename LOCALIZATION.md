# Website translations

English HTML is the source. Install dependencies with `python3 -m pip install -r requirements.txt` in a virtual environment and run `python3 scripts/build-static-site.py`. Serve the resulting dist directory with Wrangler for live guide updates, or use serve.sh for the static fallback.

## Editing text

Use the complete English phrase as the key in every locales/*.json file. Numbered slots like `{0}` hold inline markup, links or filenames. They can move but must occur exactly once for each occurrence in the original. Never put markup into a translation. Menu text, metadata, accessibility labels and structured data are included. Keep the product spelling and file paths unchanged.

Run `python3 -m unittest discover -s tests` and `node --test tests/*.cjs ai-languages/worker.test.mjs` before release. When adding a locale, update LOCALES and Open Graph locales in scripts/localize.py, the guide routes in wrangler.json and the supported codes in ai-languages/worker.mjs.

## Language choice

A language-specific link opens directly. A supported app query such as `/support/?lang=uk` opens the matching path. On the English entry pages, a saved manual choice takes priority over browser preferences when suggesting another language. A suggestion never redirects visitors automatically. Storage is optional. English is the default. The page language is independent of the model languages Apple supports.

## Review

Every translated legal page links to the English original. For a noindex review build use a separate empty directory with --preview-legal --output /tmp/tidytick-legal-review. Deploy the default build only.
