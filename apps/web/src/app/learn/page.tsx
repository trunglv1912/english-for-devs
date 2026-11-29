"use client";

import { useRedirect } from "@/platform/effects";

export default function LearnPage() {
  useRedirect("/learn/tenses/");
  return null;
}
