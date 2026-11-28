"use client";

import type { ReactNode } from "react";
import { Loading } from "@/components/Status/Status";
import { useOptions, type Options } from "@/platform/api/queries";
import { t } from "@/platform/copy";
import { PageError } from "@/features/session/SessionGate";

type OptionsGateProps = { frame?: (content: ReactNode) => ReactNode; children: (options: Options) => ReactNode };

export function OptionsGate({ frame = (content) => content, children }: OptionsGateProps) {
  const options = useOptions();
  if (options.isError) return frame(<PageError onRetry={() => void options.refetch()} />);
  if (!options.data) return frame(<Loading label={t("common.loading")} />);
  return children(options.data);
}
