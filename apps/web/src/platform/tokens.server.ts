import { readFileSync } from "node:fs";
import { join } from "node:path";

const source = readFileSync(join(process.cwd(), "src/styles/tokens.css"), "utf8");

function block(selector: string): string {
  const start = source.indexOf(selector);
  const open = source.indexOf("{", start);
  return start < 0 ? "" : source.slice(open, source.indexOf("}", open));
}

function value(css: string, name: string): string {
  const match = new RegExp(`--${name}:\\s*([^;]+);`).exec(css);
  if (!match?.[1]) throw new Error(`token --${name} missing from tokens.css`);
  return match[1].trim();
}

export function tokenColor(name: string, theme: "light" | "dark"): string {
  return value(block(theme === "light" ? '[data-theme="light"]' : '[data-theme="dark"]'), name);
}
