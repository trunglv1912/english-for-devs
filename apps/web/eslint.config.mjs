import { readdirSync } from "node:fs";
import { join } from "node:path";
import js from "@eslint/js";
import react from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";

const EFFECT_HOOKS = ["useEffect", "useLayoutEffect", "useInsertionEffect"];
const EFFECT_NAMES = `/^(${EFFECT_HOOKS.join("|")})$/`;
const EFFECT_MESSAGE = "Effects live in src/platform/ (data through TanStack Query, events through handlers).";
const NETWORK_MESSAGE = "Call the API through the generated client in src/platform/api/.";
const KNOWN_FOLDERS = ["app", "features", "components", "platform"];

const layer = (...names) => names.map((name) => ({ group: [`@/${name}`, `@/${name}/**`], message: `Imports only point down: app → features → components → platform.` }));

const FEATURES = readdirSync(join(import.meta.dirname, "src", "features"), { withFileTypes: true })
  .filter((entry) => entry.isDirectory())
  .map((entry) => entry.name);
const deepFeature = (own) => ({
  group: ["@/features/*/*", ...(own ? [`!@/features/${own}/*`] : [])],
  message: "Import another feature through its index: @/features/<name>.",
});

const parentImports = { group: ["../*", "../**"], message: "Use the @/ alias across folders." };
const copyData = { group: ["@/copy/*"], message: "Read copy through t() from @/platform/copy." };

const effectImports = { name: "react", importNames: EFFECT_HOOKS, message: EFFECT_MESSAGE };
const clientImport = { name: "openapi-fetch", message: NETWORK_MESSAGE };
const effectSyntax = [
  { selector: `MemberExpression[property.name=${EFFECT_NAMES}]`, message: EFFECT_MESSAGE },
  { selector: `ObjectPattern > Property[key.name=${EFFECT_NAMES}]`, message: EFFECT_MESSAGE },
];
const hexLiteral = {
  selector: "Literal[value=/^#(?:[0-9a-fA-F]{3,4}){1,2}$/]",
  message: "Colours exist only as tokens in src/styles/tokens.css.",
};
const COPY_MESSAGE = "Text people read or hear comes from copy keys through t().";
const literalCopyProps = [
  { selector: "JSXAttribute[name.name=/^(aria-label|aria-description|aria-valuetext|aria-roledescription|placeholder|alt)$/] > Literal", message: COPY_MESSAGE },
  { selector: "JSXOpeningElement[name.name=/^[a-z]/] > JSXAttribute[name.name='title'] > Literal", message: COPY_MESSAGE },
  { selector: "JSXAttribute[name.name=/^(aria-label|placeholder|alt)$/] > JSXExpressionContainer > :matches(Literal, TemplateLiteral)", message: COPY_MESSAGE },
];
const networkSyntax = [
  { selector: "MemberExpression[property.name=/^(fetch|sendBeacon)$/]", message: NETWORK_MESSAGE },
];
const networkGlobals = ["fetch", "XMLHttpRequest", "WebSocket", "EventSource"].map((name) => ({ name, message: NETWORK_MESSAGE }));

const restrict = ({ patterns, effects = true, network = true }) => ({
  "no-restricted-imports": [
    "error",
    {
      paths: [...(effects ? [effectImports] : []), ...(network ? [clientImport] : [])],
      patterns: [parentImports, ...patterns],
    },
  ],
  "no-restricted-syntax": [
    "error",
    hexLiteral,
    ...literalCopyProps,
    ...(effects ? effectSyntax : []),
    ...(network ? networkSyntax : []),
  ],
  "no-restricted-globals": network ? ["error", ...networkGlobals] : "off",
});

const unknownFolder = {
  "no-restricted-syntax": [
    "error",
    { selector: "Program", message: `Code under src/ lives in ${KNOWN_FOLDERS.join(", ")}; add a layer rule before a new folder.` },
  ],
};

export const typescriptRules = {
  "@typescript-eslint/consistent-type-imports": "error",
  "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
  eqeqeq: "error",
};

export default tseslint.config(
  { ignores: ["node_modules/", ".next/", "out/", "next-env.d.ts", "src/platform/api/schema.d.ts", "test-results/"] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  {
    files: ["**/*.{ts,tsx}"],
    plugins: { react, "react-hooks": reactHooks },
    settings: { react: { version: "19" } },
    languageOptions: { parserOptions: { ecmaFeatures: { jsx: true } } },
    rules: {
      ...react.configs.flat.recommended.rules,
      ...react.configs.flat["jsx-runtime"].rules,
      ...reactHooks.configs.recommended.rules,
      "react/jsx-no-literals": ["error", { noStrings: true, ignoreProps: true }],
      "react/no-unknown-property": "error",
      ...typescriptRules,
    },
  },
  { files: ["src/**/*.{ts,tsx,js,jsx,mjs}"], rules: restrict({ patterns: [...layer(...KNOWN_FOLDERS), copyData] }) },
  { files: ["src/**/*.{ts,tsx,js,jsx,mjs}"], ignores: KNOWN_FOLDERS.map((name) => `src/${name}/**`), rules: unknownFolder },
  { files: ["src/app/**"], rules: restrict({ patterns: [copyData, deepFeature()] }) },
  ...FEATURES.map((name) => ({
    files: [`src/features/${name}/**`],
    rules: restrict({ patterns: [...layer("app"), copyData, deepFeature(name)] }),
  })),
  { files: ["src/components/**"], rules: restrict({ patterns: [...layer("app", "features"), copyData] }) },
  { files: ["src/platform/**"], rules: restrict({ patterns: layer("app", "features", "components"), effects: false }) },
  { files: ["src/platform/api/**"], rules: restrict({ patterns: layer("app", "features", "components"), effects: false, network: false }) },
  { files: ["src/**/*.test.{ts,tsx}", "src/platform/testing.tsx"], rules: { "react/jsx-no-literals": "off" } },
);
