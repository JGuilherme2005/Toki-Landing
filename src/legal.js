/**
 * Interactive & motion controller for Sylviae Legal Pages (/terms and /privacy)
 * - Reading progress bar (--read-progress)
 * - Sticky Table of Contents active-section highlighting + gliding indicator
 * - Section reveal on scroll (IntersectionObserver, once, safe fallback)
 * - Anchor smooth scroll with brief target heading highlight
 * - Collapsible mobile TOC behavior
 * - Floating Back-to-Top button
 * - Respects prefers-reduced-motion: reduce
 */

document.addEventListener('DOMContentLoaded', () => {
  const reducedMotionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
  const isReducedMotion = () => reducedMotionQuery.matches;

  const flashTarget = (target) => {
    if (!target || isReducedMotion()) return;
    const section = target.closest('section, .legal-story') || target;
    section.classList.remove('is-targeted');
    void section.offsetWidth;
    section.classList.add('is-targeted');
    window.setTimeout(() => section.classList.remove('is-targeted'), 1450);
  };

  const scrollToFragment = (href, onAfterScroll) => {
    if (!href || !href.startsWith('#')) return false;
    const target = document.querySelector(href);
    if (!target) return false;
    target.scrollIntoView({
      behavior: isReducedMotion() ? 'auto' : 'smooth',
      block: 'start'
    });
    history.pushState(null, '', href);
    flashTarget(target);
    if (onAfterScroll) onAfterScroll();
    return true;
  };

  // 1. Heading anchors & desktop TOC smooth scroll + target highlight
  const anchorSelectors = '.heading-anchor, .legal-toc a';
  document.querySelectorAll(anchorSelectors).forEach((anchor) => {
    anchor.addEventListener('click', (e) => {
      const href = anchor.getAttribute('href');
      if (scrollToFragment(href)) {
        e.preventDefault();
      }
    });
  });

  if (window.location.hash) {
    const initialTarget = document.querySelector(window.location.hash);
    if (initialTarget) {
      window.setTimeout(() => flashTarget(initialTarget), 250);
    }
  }

  // 2. Reading progress bar + Back to top button (single rAF scroll listener)
  const progressBar = document.querySelector('.legal-progress-bar');
  const backToTopBtn = document.getElementById('backToTop');
  let scrollTicking = false;

  const updateScrollUI = () => {
    const scrollY = window.scrollY || document.documentElement.scrollTop || 0;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    if (progressBar) {
      const ratio = docHeight > 0 ? Math.min(1, Math.max(0, scrollY / docHeight)) : 0;
      progressBar.style.setProperty('--read-progress', ratio.toFixed(4));
    }
    if (backToTopBtn) {
      backToTopBtn.classList.toggle('is-visible', scrollY > 350);
    }
    scrollTicking = false;
  };

  window.addEventListener('scroll', () => {
    if (!scrollTicking) {
      window.requestAnimationFrame(updateScrollUI);
      scrollTicking = true;
    }
  }, { passive: true });
  window.addEventListener('resize', updateScrollUI, { passive: true });
  updateScrollUI();

  if (backToTopBtn) {
    backToTopBtn.addEventListener('click', () => {
      window.scrollTo({
        top: 0,
        behavior: isReducedMotion() ? 'auto' : 'smooth'
      });
      const main = document.getElementById('main');
      if (main) {
        main.focus({ preventScroll: true });
      }
    });
  }

  // 3. Table of Contents active highlighting + gliding indicator
  const tocNav = document.querySelector('.legal-toc-nav');
  const tocList = tocNav?.querySelector('ul');
  const tocLinks = document.querySelectorAll('.legal-toc a, .legal-toc-mobile a');
  const sections = document.querySelectorAll('.legal-prose section[id], .legal-prose h2[id], .legal-story[id]');

  let tocIndicator = null;
  if (tocNav && tocList && !isReducedMotion()) {
    tocIndicator = document.createElement('span');
    tocIndicator.className = 'legal-toc-indicator';
    tocIndicator.setAttribute('aria-hidden', 'true');
    tocList.prepend(tocIndicator);
    tocNav.classList.add('has-indicator');
  }

  const moveIndicatorToLink = (link) => {
    if (!tocIndicator || !link) return;
    const top = link.offsetTop;
    const height = link.offsetHeight;
    if (height <= 0) return;
    tocIndicator.style.transform = `translate3d(0, ${top}px, 0)`;
    tocIndicator.style.height = `${height}px`;
    tocIndicator.classList.add('is-ready');
  };

  if (sections.length > 0 && 'IntersectionObserver' in window) {
    const activeSectionMap = new Map();

    const syncActiveSection = (currentActiveId) => {
      if (!currentActiveId) return;
      let activeDesktopLink = null;
      tocLinks.forEach((link) => {
        const isTarget = link.getAttribute('href') === `#${currentActiveId}`;
        if (isTarget) {
          link.classList.add('is-active');
          link.setAttribute('aria-current', 'true');
          if (link.closest('.legal-toc-nav')) {
            activeDesktopLink = link;
          }
        } else {
          link.classList.remove('is-active');
          link.removeAttribute('aria-current');
        }
      });
      if (activeDesktopLink) {
        moveIndicatorToLink(activeDesktopLink);
      }
    };

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        activeSectionMap.set(entry.target.id, entry.isIntersecting);
      });

      let currentActiveId = null;
      for (const section of sections) {
        if (activeSectionMap.get(section.id)) {
          currentActiveId = section.id;
          break;
        }
      }
      syncActiveSection(currentActiveId);
    }, {
      rootMargin: '-10% 0px -70% 0px',
      threshold: 0
    });

    sections.forEach((section) => observer.observe(section));

    const firstDesktopLink = tocNav?.querySelector('a');
    if (firstDesktopLink) {
      moveIndicatorToLink(firstDesktopLink);
    }
    window.addEventListener('resize', () => {
      const active = tocNav?.querySelector('a.is-active') || firstDesktopLink;
      if (active) moveIndicatorToLink(active);
    }, { passive: true });
  }

  // 4. Mobile TOC auto-collapse when a link is clicked
  const mobileToc = document.querySelector('.legal-toc-mobile');
  if (mobileToc) {
    mobileToc.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', (e) => {
        const href = link.getAttribute('href');
        if (scrollToFragment(href, () => mobileToc.removeAttribute('open'))) {
          e.preventDefault();
        }
      });
    });
  }

  // 5. Section reveal on scroll (fade+slide once; never hides content if observer fails)
  const revealTargets = document.querySelectorAll('.legal-prose section, .privacy-highlight-card');
  if (revealTargets.length > 0 && !isReducedMotion() && 'IntersectionObserver' in window) {
    document.documentElement.classList.add('js-motion');
    const foldLimit = window.innerHeight * 0.94;

    const revealObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-revealed');
          revealObserver.unobserve(entry.target);
        }
      });
    }, {
      rootMargin: '0px 0px -6% 0px',
      threshold: 0.01
    });

    revealTargets.forEach((el) => {
      el.classList.add('legal-reveal');
      const rect = el.getBoundingClientRect();
      if (rect.top <= foldLimit) {
        el.classList.add('is-revealed');
      } else {
        revealObserver.observe(el);
      }
    });

    // Safety fallback: ensure nothing remains hidden if IntersectionObserver stalls
    window.setTimeout(() => {
      revealTargets.forEach((el) => el.classList.add('is-revealed'));
    }, 3500);
  }
});
