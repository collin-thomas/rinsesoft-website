// The menu opens and closes without this script (popover). It adds two things: the open menu starts at the
// header's bottom edge wherever the page is scrolled, and it closes when the window becomes wide enough for the links.
const header = document.getElementById("header") as HTMLElement;
const nav = document.getElementById("navigation") as HTMLElement;

nav.addEventListener("beforetoggle", (event) => {
  if ((event as ToggleEvent).newState === "open") {
    nav.style.top = `${Math.max(0, header.getBoundingClientRect().bottom)}px`;
  }
});

window.matchMedia("(min-width: 800px)").addEventListener("change", (wide) => {
  if (wide.matches && nav.matches(":popover-open")) nav.hidePopover();
});
