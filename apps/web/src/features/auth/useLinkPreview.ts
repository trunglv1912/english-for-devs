import { useQuery } from "@tanstack/react-query";
import { api, ApiError, call } from "@/platform/api/client";

type PreviewPath = "/api/auth/confirm/preview" | "/api/me/deletion/confirm/preview";
export type LinkState = "checking" | "valid" | "dead" | "failed";

export function isDeadLink(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 410 || error.status === 422);
}

export function useLinkPreview(path: PreviewPath, token: string) {
  const preview = useQuery({
    queryKey: ["preview", path, token],
    queryFn: () => call(api.POST(path, { body: { token } })),
    enabled: token.length > 0,
    retry: false,
    staleTime: Infinity,
  });
  const state: LinkState = !token || isDeadLink(preview.error) ? "dead" : preview.isError ? "failed" : preview.data ? "valid" : "checking";
  const knownEmail = preview.error instanceof ApiError ? preview.error.email : (preview.data?.email ?? null);
  return { state, email: preview.data?.email ?? null, knownEmail, retry: () => void preview.refetch() };
}
