import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { apiMock, failure, reply, route, settle } from "@/platform/apiMock";
import { meFixture, optionsFixture, renderWithClient } from "@/platform/testing";
import { SettingsView } from "@/features/settings/SettingsView";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), push: vi.fn() }) }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const me = meFixture({ onboarding: { step: 3, done: true } });

function serve(patch: (body: Record<string, unknown>) => ReturnType<typeof reply>) {
  route("GET", {
    "/api/me": () => reply(me),
    "/api/meta/options": () => reply(optionsFixture),
    "/api/me/teachers": () => reply([]),
  });
  route("PATCH", { "/api/me/settings": (_path, init) => patch((init?.body ?? {}) as Record<string, unknown>) });
}

describe("S14 saving settings", () => {
  it("does not let a failed save roll back a later one (AC-10.3)", async () => {
    serve(async (body) => {
      if ("explanation_lang" in body) {
        await settle(30);
        return failure(500);
      }
      return reply({ ...me.settings, ...body });
    });
    renderWithClient(<SettingsView />);
    fireEvent.change(await screen.findByLabelText("Explain mistakes in"), { target: { value: "en" } });
    fireEvent.change(screen.getByLabelText("What matters most"), { target: { value: "meetings" } });
    await waitFor(() => expect(screen.getByLabelText("What matters most")).toHaveProperty("value", "meetings"));
    await waitFor(() => expect(screen.getByText("Updated. Your history stays.")).toBeTruthy());
    await settle(50);
    expect(screen.getByLabelText("Explain mistakes in")).toHaveProperty("value", "vi");
    expect(screen.getByLabelText("What matters most")).toHaveProperty("value", "meetings");
  });

  it("puts the theme back when saving the appearance fails (AC-10.7)", async () => {
    serve(async () => {
      await settle(10);
      return failure(500);
    });
    renderWithClient(<SettingsView />);
    fireEvent.click(await screen.findByRole("radio", { name: "Dark" }));
    await waitFor(() => expect(screen.getByText("We couldn't save that. Try again in a minute.")).toBeTruthy());
    expect(document.documentElement.dataset.theme).toBe("system");
    expect(localStorage.getItem("efd.appearance")).not.toBe("dark");
    expect(screen.getByRole("radio", { name: "System" })).toHaveProperty("checked", true);
  });

  it("shows and saves the free-text role for Something else (AC-10.6)", async () => {
    const other = meFixture({ onboarding: { step: 3, done: true }, settings: { ...me.settings, role: "other", role_other: "Data engineer" } });
    route("GET", {
      "/api/me": () => reply(other),
      "/api/meta/options": () => reply(optionsFixture),
      "/api/me/teachers": () => reply([]),
    });
    route("PATCH", { "/api/me/settings": (_path, init) => reply({ ...other.settings, ...(init?.body as object) }) });
    renderWithClient(<SettingsView />);
    const field = await screen.findByLabelText("Your role (optional)");
    expect(field).toHaveProperty("value", "Data engineer");
    fireEvent.change(field, { target: { value: "Data platform engineer" } });
    fireEvent.blur(field);
    await waitFor(() => expect(apiMock.PATCH).toHaveBeenCalledWith("/api/me/settings", { body: { role_other: "Data platform engineer" } }));
  });
});
