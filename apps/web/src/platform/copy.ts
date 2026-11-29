import { createElement, Fragment, type ReactNode } from "react";
import en from "@/copy/en.json";
import { productName } from "@/platform/product";

export type CopyKey = keyof typeof en;
export type CopyVars = Record<string, string | number>;

const TOKEN = /\{([a-zA-Z.]+)\}/g;
const strings: Record<string, string> = en;

export function isCopyKey(key: string): key is CopyKey {
  return Object.hasOwn(strings, key);
}

export function t(key: CopyKey, vars: CopyVars = {}): string {
  const values: CopyVars = { "product.name": productName, ...vars };
  return en[key].replace(TOKEN, (match, name: string) => {
    const value = values[name];
    return value === undefined ? match : String(value);
  });
}

type PluralKey = { [K in CopyKey]: K extends `${infer Base}.one` ? Base : never }[CopyKey];

export function tPlural(key: PluralKey, count: number, vars: CopyVars = {}): string {
  return t(`${key}.${count === 1 ? "one" : "other"}` as CopyKey, vars);
}

export function tOr(key: string, fallback: string): string {
  return isCopyKey(key) ? t(key) : fallback;
}

export function tRich(key: CopyKey, nodes: Record<string, ReactNode>, vars: CopyVars = {}): ReactNode {
  const parts = t(key, vars).split(/(\{[a-zA-Z]+\})/);
  const children = parts.map((part) => nodes[part.slice(1, -1)] ?? part);
  return createElement(Fragment, null, ...children);
}
