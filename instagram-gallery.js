/* Instagram gallery: optimized responsive images with original fallback. */
(async () => {
  const section = document.getElementById('instagram-gallery');
  const grid = document.getElementById('instagram-gallery-grid');
  if (!section || !grid) return;

  const safe = (value, instagram = false) => {
    try {
      const u = new URL(value);
      return u.protocol === 'https:' &&
        (!instagram || /(^|\.)instagram\.com$/.test(u.hostname))
        ? u.href : null;
    } catch {
      return null;
    }
  };

  const local = value =>
    typeof value === 'string' &&
    /^images\/instagram\/\d+-(360|720)\.webp$/.test(value)
      ? value : null;

  try {
    const response = await fetch('instagram-feed.json', {
      cache: 'no-cache'
    });

    if (!response.ok) return;

    const feed = await response.json();

    if (
      feed.username !== 'electrontattoos' ||
      !Array.isArray(feed.posts)
    ) return;

    for (const post of feed.posts.slice(0, 12)) {
      const href = safe(post.permalink, true);
      const original = safe(post.image);
      const small = local(post.image_360);
      const large = local(post.image_720);

      if (!href || !(small || large || original)) continue;

      const figure = document.createElement('figure');
      figure.className = 'gallery-tile';

      const a = document.createElement('a');
      a.href = href;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';

      const img = document.createElement('img');

      img.loading = 'lazy';
      img.decoding = 'async';
      img.alt = (
        post.caption || 'Tattoo work by Electron Tattoos'
      ).slice(0, 160);

      if (post.width > 0 && post.height > 0) {
        img.width = post.width;
        img.height = post.height;
      }

      if (
        small && large &&
        post.width_360 > 0 &&
        post.width_720 > post.width_360
      ) {
        img.sizes = '(max-width: 850px) calc(46vw - 6px), (max-width: 1217px) calc(23vw - 9px), 271px';
        img.srcset =
          `${small} ${post.width_360}w, ` +
          `${large} ${post.width_720}w`;
      }

      let fallbackUsed = !(small || large);

      img.addEventListener('error', () => {
        if (!fallbackUsed && original) {
          fallbackUsed = true;
          img.removeAttribute('srcset');
          img.removeAttribute('sizes');
          img.src = original;
          return;
        }

        figure.remove();
        section.hidden = !grid.children.length;
      });

      img.src = small || large || original;

      const caption = document.createElement('figcaption');

      caption.textContent = (
        post.type === 'VIDEO' ? '▶ Reel · ' :
        post.type === 'CAROUSEL_ALBUM' ? '▧ Carousel · ' : ''
      ) + (
        post.caption || 'View on Instagram'
      ).slice(0, 130);

      a.append(img, caption);
      figure.append(a);
      grid.append(figure);
    }

    section.hidden = !grid.children.length;

  } catch {
    /* Keep existing static portfolio visible. */
  }
})();
