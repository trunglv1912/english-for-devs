const COMMON_DOMAINS = [
  "gmail.com",
  "googlemail.com",
  "yahoo.com",
  "hotmail.com",
  "outlook.com",
  "live.com",
  "icloud.com",
  "proton.me",
  "protonmail.com",
  "mail.com",
  "gmx.com",
  "aol.com",
  "yandex.com",
];

const MAX_DISTANCE = 2;

function distance(a: string, b: string): number {
  const rows = Array.from({ length: a.length + 1 }, (_, i) => Array.from({ length: b.length + 1 }, (_, j) => (i === 0 ? j : j === 0 ? i : 0)));
  const at = (i: number, j: number) => rows[i]?.[j] ?? Infinity;
  for (let i = 1; i <= a.length; i++) {
    for (let j = 1; j <= b.length; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let best = Math.min(at(i - 1, j) + 1, at(i, j - 1) + 1, at(i - 1, j - 1) + cost);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) best = Math.min(best, at(i - 2, j - 2) + 1);
      const row = rows[i];
      if (row) row[j] = best;
    }
  }
  return at(a.length, b.length);
}

export type TypoSuggestion = { domain: string; email: string };

export function suggestEmail(email: string): TypoSuggestion | null {
  const at = email.lastIndexOf("@");
  if (at < 1) return null;
  const local = email.slice(0, at);
  const domain = email.slice(at + 1).toLowerCase();
  if (domain.length < 4 || COMMON_DOMAINS.includes(domain)) return null;
  const ranked = COMMON_DOMAINS.map((known) => ({ known, d: distance(domain, known) })).sort((x, y) => x.d - y.d);
  const best = ranked[0];
  if (!best || best.d > MAX_DISTANCE) return null;
  return { domain: best.known, email: `${local}@${best.known}` };
}

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// WHY: the API validates with email-validator, which rejects addresses over 254 characters; openapi.json carries no maxLength.
export const MAX_EMAIL = 254;

export type EmailProblem = "required" | "invalid" | "tooLong" | null;

export function emailProblem(email: string): EmailProblem {
  const value = email.trim();
  if (!value) return "required";
  if (value.length > MAX_EMAIL) return "tooLong";
  return EMAIL.test(value) ? null : "invalid";
}
