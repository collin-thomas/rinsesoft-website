import { parse, type DefaultTreeAdapterMap } from "parse5";

/** The homepage's picture, for pages without one of their own. */
export const homePicture = "/img/scenes/road-1700.webp";

export function ogContent(source: string, file: string): { headline: string; description: string; picture: string } {
  const elements: DefaultTreeAdapterMap["element"][] = [];
  function visit(node: DefaultTreeAdapterMap["node"]): void {
    if ("tagName" in node) elements.push(node);
    if ("childNodes" in node) node.childNodes.forEach(visit);
  }
  visit(parse(source));
  const text = (node: DefaultTreeAdapterMap["node"]): string =>
    "value" in node ? node.value : "childNodes" in node ? node.childNodes.map(text).join("") : "";
  const headings = elements.filter((element) => element.tagName === "h1");
  const headline = headings.length === 1 ? text(headings[0]).replace(/\s+/g, " ").trim() : "";
  const description = elements.find((element) =>
    element.tagName === "meta" && element.attrs.some((attr) => attr.name === "name" && attr.value === "description"))
    ?.attrs.find((attr) => attr.name === "content")?.value.trim();
  if (!headline || !description) {
    throw new Error(`OG image requires exactly one nonempty h1 and a meta description: ${file}`);
  }
  // The page's first picture. The leather is a closing band, not a page's picture, and the homepage's picture has a tall version for phones.
  const found = elements.filter((element) => element.tagName === "img")
    .map((element) => element.attrs.find((attr) => attr.name === "src")?.value ?? "")
    .find((src) => src.startsWith("/img/scenes/") && !src.includes("/leather-"));
  const picture = !found || found.includes("/road-") ? homePicture : found;
  return { headline, description, picture };
}
