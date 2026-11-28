import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Queries from "@/platform/api/queries";
import { meFixture, optionsFixture, renderWithClient } from "@/platform/testing";
import { SettingsForm } from "@/features/settings/SettingsView";
import { teacherProblem } from "@/features/settings/TeachersSection";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), push: vi.fn() }) }));
vi.mock("@/platform/api/queries", async (load) => ({
  ...(await load<typeof Queries>()),
  useTeachers: () => ({ isPending: false, isError: false, data: [] }),
}));

describe("S14 settings", () => {
  it("renders the sections from the board, without the report-sharing switch (F-17)", () => {
    renderWithClient(<SettingsForm me={meFixture()} options={optionsFixture} />);
    const titles = screen.getAllByRole("heading", { level: 2 }).map((heading) => heading.textContent);
    expect(titles).toEqual(["Language and appearance", "Your work", "Evening session", "Teachers", "Data and privacy", "Account"]);
    expect(screen.getAllByRole("switch").map((control) => control.getAttribute("aria-describedby") !== null)).toEqual([true]);
    expect(screen.queryByText(/Share progress report/)).toBeNull();
  });

  it("offers the appearance choices as one radio group", () => {
    renderWithClient(<SettingsForm me={meFixture()} options={optionsFixture} />);
    const group = screen.getByRole("group", { name: "Appearance" });
    expect(within(group).getAllByRole("radio").map((radio) => radio.parentElement?.textContent)).toEqual(["System", "Light", "Dark"]);
    expect(within(group).getByRole("radio", { name: "System" })).toHaveProperty("checked", true);
  });

  it("describes the export as one JSON file", () => {
    renderWithClient(<SettingsForm me={meFixture()} options={optionsFixture} />);
    expect(screen.getByText(/JSON file/)).toBeTruthy();
    expect(document.body.textContent).not.toContain("ZIP");
  });
});

describe("teacher form validation (AC-10.5)", () => {
  it("needs a name and a valid email", () => {
    expect(teacherProblem({ name: "", email: "lan.pham@example.com" })).toBe(true);
    expect(teacherProblem({ name: "Lan Pham", email: "lan.pham" })).toBe(true);
    expect(teacherProblem({ name: "x".repeat(81), email: "lan.pham@example.com" })).toBe(true);
    expect(teacherProblem({ name: "Lan Pham", email: "lan.pham@example.com" })).toBe(false);
  });
});
