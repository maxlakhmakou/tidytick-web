# TidyTick Website Design Review

## Scope reviewed

- `index.html`
- `support/index.html`
- `privacy/index.html`
- `styles.css`

## Executive assessment

The website has strong foundational messaging and structure for conversion:

- clear outcome-based hero
- meaningful feature hierarchy
- practical FAQ and support routes
- visual style aligned with app's premium tone

Main remaining design risk is not visual quality, but production hardening (real screenshots, legal copy, and final brand assets).

## Findings and decisions

### High priority

1. **Keyboard accessibility states**
   - Issue: interactive controls lacked explicit focus-visible treatment.
   - Action taken: added global `:focus-visible` outline styles for links, buttons, and FAQ summary controls.

2. **Motion sensitivity support**
   - Issue: transitions could feel uncomfortable for motion-sensitive users.
   - Action taken: added `prefers-reduced-motion` override to minimize animation/transition effects.

3. **Cross-page behavioral consistency**
   - Issue: secondary pages did not include site script, so analytics/year behavior was inconsistent.
   - Action taken: added `site.js` to support and privacy pages.

### Medium priority

1. **Content credibility**
   - Replace text-only "Example" card with real app screenshots as soon as assets are available.
2. **Proof density**
   - Add user quotes, star rating, or install social proof near primary CTA.
3. **Legal confidence**
   - Replace privacy placeholder with legal-approved policy prior to launch.

### Low priority

1. **Brand polish**
   - Replace temporary `TT` mark with final app icon glyph.
2. **Performance polish**
   - Inline critical CSS for above-the-fold hero on very slow networks.

## Recommended next design iteration

1. Add real UI screenshots for hero and "How it works".
2. Introduce one trust row near hero CTA (App Store rating, number of users, or media mention).
3. Tighten copy to keep most paragraphs <= 2 lines on mobile.
4. Run an accessibility pass with keyboard-only navigation and contrast tooling.
