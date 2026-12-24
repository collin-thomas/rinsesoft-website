// The main navigation, in one place. The current page is marked at build time, so it needs no script.
import { html, type SafeHtml } from "@bascik/bascik/html";

const links = [
  { label: "Services", href: "/services", style: "nav-link" },
  { label: "How we work", href: "/how-we-work", style: "nav-link" },
  { label: "About", href: "/about", style: "nav-link" },
  { label: "Resources", href: "/resources", style: "nav-link" },
  { label: "Let’s talk", href: "/contact", style: "nav-link contact-link" },
];

export function navLinks(pagePath = "/"): SafeHtml {
  return html`${links.map(({ label, href, style }) => {
    const testId = `site-header-${href.slice(1)}`;
    return pagePath === href
      ? html`<a href="${href}" class="${style}" aria-current="page" data-testid="${testId}">${label}</a>`
      : html`<a href="${href}" class="${style}" data-testid="${testId}">${label}</a>`;
  })}`;
}
