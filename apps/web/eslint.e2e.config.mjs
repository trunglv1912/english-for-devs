import js from "@eslint/js";
import tseslint from "typescript-eslint";
import { typescriptRules } from "./eslint.config.mjs";

export default tseslint.config(
  { ignores: ["tests/e2e/artifacts/"] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  { files: ["tests/e2e/**/*.ts"], rules: typescriptRules },
);
