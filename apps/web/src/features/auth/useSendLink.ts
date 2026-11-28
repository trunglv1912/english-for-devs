import { useMutation } from "@tanstack/react-query";
import { api, call } from "@/platform/api/client";

export function useSendLink() {
  return useMutation({ mutationFn: (email: string) => call(api.POST("/api/auth/link", { body: { email } })) });
}
