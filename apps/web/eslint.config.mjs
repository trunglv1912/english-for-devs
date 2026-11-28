import js from "@eslint/js";
import react from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";

const EFFECT_HOOKS = ["useEffect", "useLayoutEffect", "useInsertionEffect"];
const EFFECT_MESSAGE = "Effects live in src/platform/ (data through TanStack Query, events through handlers).";

const layer = (...names) => names.map((name) => ({ group: [`@/${name}`, `@/${name}/**`], message: `Imports only point down: app → features → components → platform.` }));

const parentImports = { group: ["../*", "../**"], message: "Use the @/ alias across folders." };
const copyData = { group: ["@/copy/*"], message: "Read copy through t() from @/platform/copy." };

const effectImports = { name: "react", importNames: EFFECT_HOOKS, message: EFFECT_MESSAGE };
const effectMember = {
  selector: `MemberExpression[object.name='React'][property.name=/^(${EFFECT_HOOKS.join("|")})$/]`,
  message: EFFECT_MESSAGE,
};
const hexLiteral = {
  selector: "Literal[value=/^#(?:[0-9a-fA-F]{3,4}){1,2}$/]",
  message: "Colours exist only as tokens in src/styles/tokens.css.",
};
const fetchMember = {
  selector: "MemberExpression[object.name=/^(window|globalThis|self)$/][property.name='fetch']",
  message: "Call the API through the generated client in src/platform/api/.",
};
const fetchGlobal = { name: "fetch", message: fetchMember.message };

const restrict = ({ patterns = [], effects = true, fetch = true }) => ({
  "no-restricted-imports": [
    "error",
    { paths: effects ? [effectImports] : [], patterns: [parentImports, ...patterns] },
  ],
  "no-restricted-syntax": ["error", hexLiteral, ...(effects ? [effectMember] : []), ...(fetch ? [fetchMember] : [])],
  "no-restricted-globals": ["error", ...(fetch ? [fetchGlobal] : [])],
});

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
      "@typescript-eslint/consistent-type-imports": "error",
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
      eqeqeq: "error",
    },
  },
  { files: ["src/app/**"], rules: restrict({ patterns: [copyData] }) },
  { files: ["src/features/**"], rules: restrict({ patterns: [...layer("app"), copyData] }) },
  { files: ["src/components/**"], rules: restrict({ patterns: [...layer("app", "features"), copyData] }) },
  { files: ["src/platform/**"], rules: restrict({ patterns: layer("app", "features", "components"), effects: false }) },
  { files: ["src/platform/api/**"], rules: restrict({ patterns: layer("app", "features", "components"), effects: false, fetch: false }) },
  { files: ["src/**/*.test.{ts,tsx}"], rules: { "react/jsx-no-literals": "off" } },
);
