import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { failure, reply, route } from "@/platform/apiMock";
import { renderWithClient } from "@/platform/testing";
import { emailProblem } from "@/features/auth/emailTypo";
import { TeachersSection } from "@/features/settings/TeachersSection";
import { useStatus } from "@/features/settings/useSettingsSave";

vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const lan = { id: "t1", name: "Lan Pham", email: "lan.pham@example.com", created_at: "2026-11-01T00:00:00Z" };

function Teachers() {
  const { status, say, clear } = useStatus();
  return <TeachersSection status={status} say={say} clear={clear} />;
}

function serve(teachers = [lan]) {
  route("GET", { "/api/me/teachers": () => reply(teachers) });
  route("POST", { "/api/me/teachers": () => failure(409) });
  route("PATCH", { "/api/me/teachers/{teacher_id}": () => reply(lan) });
}

describe("S14 teachers form (AC-10.5)", () => {
  it("puts focus in the name field on open and back on the trigger on Cancel", async () => {
    serve();
    renderWithClient(<Teachers />);
    const add = await screen.findByRole("button", { name: "Add teacher" });
    fireEvent.click(add);
    expect(document.activeElement).toBe(screen.getByLabelText("Name"));
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: "Add teacher" })));
  });

  it("closes on Escape and returns focus to the teacher's Edit button", async () => {
    serve();
    renderWithClient(<Teachers />);
    fireEvent.click(await screen.findByRole("button", { name: "Edit Lan Pham" }));
    fireEvent.keyDown(screen.getByLabelText("Email"), { key: "Escape" });
    expect(screen.queryByLabelText("Email")).toBeNull();
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: "Edit Lan Pham" })));
  });

  it("clears the duplicate-email error on Cancel", async () => {
    serve();
    renderWithClient(<Teachers />);
    fireEvent.click(await screen.findByRole("button", { name: "Add teacher" }));
    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Lan" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "lan.pham@example.com" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("You already saved a teacher with this email.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(screen.queryByText("You already saved a teacher with this email.")).toBeNull();
  });

  it("explains an email that is too long", async () => {
    serve();
    renderWithClient(<Teachers />);
    fireEvent.click(await screen.findByRole("button", { name: "Add teacher" }));
    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Lan" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: `${"a".repeat(250)}@example.com` } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(screen.getByText("Use an email under 255 characters.")).toBeTruthy();
  });
});

describe("email length", () => {
  it("rejects an address longer than an email can be", () => {
    expect(emailProblem(`${"a".repeat(250)}@example.com`)).toBe("tooLong");
  });
});
