/**
 * Interactive controller for Sylviae Legal Pages (/terms and /privacy)
 * - Sticky Table of Contents active-section highlighting via IntersectionObserver
 * - Collapsible mobile TOC behavior
 * - Floating Back-to-Top button
 * - Anchored headings with direct fragment updates
 * - Respects prefers-reduced-motion: reduce
 */

document.addEventListener('DOMContentLoaded', () => {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  
  // 1. Heading anchors & copy-to-clipboard or navigation
  const headingAnchors = document.querySelectorAll('.heading-anchor');
  headingAnchors.forEach((anchor) => {
    anchor.addEventListener('click', (e) => {
      const href = anchor.getAttribute('href');
      if (href && href.startsWith('#')) {
        const target = document.querySelector(href);
        if (target) {
          e.preventDefault();
          target.scrollIntoView({
            behavior: reducedMotion ? 'auto' : 'smooth',
            block: 'start'
          });
          history.pushState(null, '', href);
        }
      }
    });
  });

  // 2. Table of Contents active highlighting
  const tocLinks = document.querySelectorAll('.legal-toc a, .legal-toc-mobile a');
  const sections = document.querySelectorAll('.legal-prose section[id], .legal-prose h2[id], .legal-story[id]');

  if (sections.length > 0 && 'IntersectionObserver' in window) {
    const activeSectionMap = new Map();

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        activeSectionMap.set(entry.target.id, entry.isIntersecting);
      });

      // Find the first intersecting section or the top-most visible one
      let currentActiveId = null;
      for (const section of sections) {
        if (activeSectionMap.get(section.id)) {
          currentActiveId = section.id;
          break;
        }
      }

      if (currentActiveId) {
        tocLinks.forEach((link) => {
          const href = link.getAttribute('href');
          const isTarget = href === `#${currentActiveId}`;
          if (isTarget) {
            link.classList.add('is-active');
            link.setAttribute('aria-current', 'true');
          } else {
            link.classList.remove('is-active');
            link.removeAttribute('aria-current');
          }
        });
      }
    }, {
      rootMargin: '-10% 0px -70% 0px',
      threshold: 0
    });

    sections.forEach((section) => observer.observe(section));
  }

  // 3. Mobile TOC auto-collapse when a link is clicked
  const mobileToc = document.querySelector('.legal-toc-mobile');
  if (mobileToc) {
    const mobileLinks = mobileToc.querySelectorAll('a');
    mobileLinks.forEach((link) => {
      link.addEventListener('click', (e) => {
        const href = link.getAttribute('href');
        if (href && href.startsWith('#')) {
          const target = document.querySelector(href);
          if (target) {
            e.preventDefault();
            mobileToc.removeAttribute('open');
            target.scrollIntoView({
              behavior: reducedMotion ? 'auto' : 'smooth',
              block: 'start'
            });
            history.pushState(null, '', href);
          }
        }
      });
    });
  }

  // 4. Back to top button
  const backToTopBtn = document.getElementById('backToTop');
  if (backToTopBtn) {
    let ticking = false;

    const toggleButtonVisibility = () => {
      const scrollY = window.scrollY || document.documentElement.scrollTop;
      if (scrollY > 350) {
        backToTopBtn.classList.add('is-visible');
      } else {
        backToTopBtn.classList.remove('is-visible');
      }
      ticking = false;
    };

    window.addEventListener('scroll', () => {
      if (!ticking) {
        window.requestAnimationFrame(toggleButtonVisibility);
        ticking = true;
      }
    }, { passive: true });

    backToTopBtn.addEventListener('click', () => {
      window.scrollTo({
        top: 0,
        behavior: reducedMotion ? 'auto' : 'smooth'
      });
      const main = document.getElementById('main');
      if (main) {
        main.focus({ preventScroll: true });
      }
    });

    toggleButtonVisibility();
  }
});
