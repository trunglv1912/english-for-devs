import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { reply, route } from "@/platform/apiMock";
import { meFixture, optionsFixture, renderWithClient } from "@/platform/testing";
import { OnboardingFlow, readySummary } from "@/features/onboarding/OnboardingView";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), push: vi.fn() }) }));
vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

describe("S13 onboarding options come from the API (AC-10.6)", () => {
  it("lists the explanation languages from /api/meta/options with their lang", () => {
    renderWithClient(<OnboardingFlow me={meFixture()} options={optionsFixture} />);
    const select = screen.getByLabelText("Explain mistakes in");
    const options = within(select).getAllByRole("option");
    expect(options.map((option) => option.textContent)).toEqual(["Tiếng Việt", "English only"]);
    expect(options[0]?.getAttribute("lang")).toBe("vi");
  });

  it("renders roles as a labelled radio group with the saved role checked", () => {
    renderWithClient(<OnboardingFlow me={meFixture()} options={optionsFixture} />);
    const group = screen.getByRole("group", { name: "Your role" });
    const radios = within(group).getAllByRole("radio");
    expect(radios).toHaveLength(5);
    expect(within(group).getByRole("radio", { name: /Software engineer/ })).toHaveProperty("checked", true);
  });

  it("asks for the role in free text only for Something else", () => {
    renderWithClient(<OnboardingFlow me={meFixture()} options={optionsFixture} />);
    expect(screen.queryByLabelText("Your role (optional)")).toBeNull();
    fireEvent.click(screen.getByRole("radio", { name: /Something else/ }));
    expect(screen.getByLabelText("Your role (optional)")).toBeTruthy();
  });

  it("offers to pick up at the saved step (A8)", () => {
    renderWithClient(<OnboardingFlow me={meFixture({ onboarding: { step: 2, done: false } })} options={optionsFixture} />);
    expect(screen.getByRole("heading", { name: "Pick up where you left off" })).toBeTruthy();
    expect(screen.getByText("Step 2 of 3 · What matters most?")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByRole("heading", { name: "What matters most?" })).toBeTruthy();
  });

  it("describes the first session from the answers", () => {
    const answers = { explanation_lang: "vi", role: "software_engineer", role_other: "", goal: "clients", minutes: "10", reminder: "21:00" };
    expect(readySummary(optionsFixture, answers)).toBe("10 minutes, built for a software engineer talking to clients.");
  });
});

describe("S13 skip on a completed step", () => {
  it("keeps the answer the server kept", async () => {
    const saved = meFixture({ onboarding: { step: 3, done: false }, settings: { ...meFixture().settings, goal: "meetings" } });
    route("PATCH", { "/api/me/onboarding": () => reply(saved) });
    renderWithClient(<OnboardingFlow me={saved} options={optionsFixture} />);
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    expect(screen.getByRole("radio", { name: /Speak up in meetings/ })).toHaveProperty("checked", true);
    fireEvent.click(screen.getByRole("button", { name: "Skip" }));
    await screen.findByRole("heading", { name: "Your evening session" });
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    expect(screen.getByRole("radio", { name: /Speak up in meetings/ })).toHaveProperty("checked", true);
  });
});
