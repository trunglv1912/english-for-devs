import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type * as Client from "@/platform/api/client";
import { apiMock, failure, reply, route } from "@/platform/apiMock";
import { renderWithClient } from "@/platform/testing";
import { ReminderView } from "@/features/reminder/ReminderView";

vi.mock("@/platform/api/client", async (load) => ({
  ...(await load<typeof Client>()),
  api: (await import("@/platform/apiMock")).apiMock,
}));

const READ = "/api/account/reminder-link/read";
const CHANGE = "/api/account/reminder-link/change";
const TOKEN = "v1.token";
const OPTIONS = ["20:30", "21:00", "21:30"];

function changes(): unknown[] {
  return apiMock.POST.mock.calls.filter(([path]) => path === CHANGE).map(([, init]) => (init as { body: unknown }).body);
}

describe("T8 reminder page", () => {
  it("reads the link and changes nothing until a button is pressed (AC-10.12, BR-37)", async () => {
    route("POST", { [READ]: () => reply({ reminder_time: "21:00", options: OPTIONS }) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    expect(await screen.findByText("You get a reminder at 21:00 when you have not started a session.")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 1, name: "Your reminder" })).toBeTruthy();
    expect(screen.getByRole("radio", { name: "21:00" })).toHaveProperty("checked", true);
    expect(apiMock.POST).toHaveBeenCalledWith(READ, { body: { token: TOKEN } });
    expect(changes()).toEqual([]);
    expect(document.activeElement).toBe(document.body);
  });

  it("saves another time and says so", async () => {
    route("POST", { [READ]: () => reply({ reminder_time: "21:00", options: OPTIONS }), [CHANGE]: () => reply({ reminder_time: "20:30", options: OPTIONS }) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    fireEvent.click(await screen.findByRole("radio", { name: "20:30" }));
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Saved. Your reminder is at 20:30.")).toBeTruthy();
    expect(changes()).toEqual([{ token: TOKEN, reminder_time: "20:30" }]);
    expect(screen.getByText("You get a reminder at 20:30 when you have not started a session.")).toBeTruthy();
  });

  it("focuses Stop from the footer's stop link and stops reminders", async () => {
    route("POST", { [READ]: () => reply({ reminder_time: "21:30", options: OPTIONS }), [CHANGE]: () => reply({ reminder_time: null, options: OPTIONS }) });
    renderWithClient(<ReminderView token={TOKEN} focusStop />);
    const stop = await screen.findByRole("button", { name: "Stop reminders" });
    await waitFor(() => expect(document.activeElement).toBe(stop));
    fireEvent.click(stop);
    expect(await screen.findByText("Reminders are off. You can turn them back on in Settings.")).toBeTruthy();
    expect(changes()).toEqual([{ token: TOKEN, reminder_time: null }]);
    expect(screen.getByText("Reminders are off.")).toBeTruthy();
  });

  it("says the link no longer works and offers sign-in for a bad or expired link", async () => {
    route("POST", { [READ]: () => failure(400, { error: { code: "reminder_link_invalid" } }) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    expect(await screen.findByText("This link no longer works. Sign in to change your reminder in Settings.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Sign in" }).getAttribute("href")).toMatch(/^\/signin\/?$/);
    expect(screen.queryByRole("button", { name: "Stop reminders" })).toBeNull();
  });

  it("treats a 422 on the read as a link that no longer works", async () => {
    route("POST", { [READ]: () => failure(422) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    expect(await screen.findByText("This link no longer works. Sign in to change your reminder in Settings.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  });

  it("does not post a failed read again, on its own or on focus or reconnect", async () => {
    route("POST", { [READ]: () => failure(503) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    expect(await screen.findByRole("button", { name: "Try again" })).toBeTruthy();
    window.dispatchEvent(new Event("focus"));
    window.dispatchEvent(new Event("online"));
    document.dispatchEvent(new Event("visibilitychange"));
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(apiMock.POST.mock.calls.filter(([path]) => path === READ)).toHaveLength(1);
  });

  it("removes the token from the address after the first read and keeps stop", async () => {
    window.history.replaceState(null, "", `/reminder/?t=${TOKEN}&stop=1`);
    route("POST", { [READ]: () => reply({ reminder_time: "21:00", options: OPTIONS }), [CHANGE]: () => reply({ reminder_time: null, options: OPTIONS }) });
    renderWithClient(<ReminderView token={TOKEN} focusStop />);
    await screen.findByRole("button", { name: "Stop reminders" });
    await waitFor(() => expect(window.location.search).toBe("?stop=1"));
    expect(window.location.pathname).toBe("/reminder/");
    fireEvent.click(screen.getByRole("button", { name: "Stop reminders" }));
    await screen.findByText("Reminders are off. You can turn them back on in Settings.");
    expect(changes()).toEqual([{ token: TOKEN, reminder_time: null }]);
    window.history.replaceState(null, "", "/");
  });

  it("announces a link that stops working on Save and moves focus to the heading", async () => {
    route("POST", { [READ]: () => reply({ reminder_time: "21:00", options: OPTIONS }), [CHANGE]: () => failure(400, { error: { code: "reminder_link_invalid" } }) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    fireEvent.click(await screen.findByRole("button", { name: "Save" }));
    expect((await screen.findByRole("alert")).textContent).toBe("This link no longer works. Sign in to change your reminder in Settings.");
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("heading", { level: 1, name: "Your reminder" })));
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("does not call the API without a token", () => {
    renderWithClient(<ReminderView token="" focusStop={false} />);
    expect(screen.getByText("This link no longer works. Sign in to change your reminder in Settings.")).toBeTruthy();
    expect(apiMock.POST).not.toHaveBeenCalled();
  });

  it("offers Retry when the link cannot be read for another reason", async () => {
    let calls = 0;
    route("POST", { [READ]: () => (++calls === 1 ? failure(503) : reply({ reminder_time: null, options: OPTIONS })) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Reminders are off.")).toBeTruthy();
    expect(screen.getAllByRole("radio").filter((radio) => (radio as HTMLInputElement).checked)).toEqual([]);
  });

  it("when reminders are off, preselects no time, holds Save until one is picked and offers no Stop", async () => {
    route("POST", { [READ]: () => reply({ reminder_time: null, options: OPTIONS }), [CHANGE]: () => reply({ reminder_time: "21:00", options: OPTIONS }) });
    renderWithClient(<ReminderView token={TOKEN} focusStop />);
    const save = await screen.findByRole("button", { name: "Save" });
    expect(screen.getAllByRole("radio").filter((radio) => (radio as HTMLInputElement).checked)).toEqual([]);
    expect(screen.queryByRole("button", { name: "Stop reminders" })).toBeNull();
    expect(save.getAttribute("aria-disabled")).toBe("true");
    fireEvent.click(save);
    expect(changes()).toEqual([]);
    fireEvent.click(screen.getByRole("radio", { name: "21:00" }));
    expect(save.getAttribute("aria-disabled")).toBe("false");
    fireEvent.click(save);
    expect(await screen.findByText("Saved. Your reminder is at 21:00.")).toBeTruthy();
    expect(changes()).toEqual([{ token: TOKEN, reminder_time: "21:00" }]);
    expect(screen.getByRole("button", { name: "Stop reminders" })).toBeTruthy();
  });

  it("keeps focus on the pressed button while saving and ignores a second press", async () => {
    let answer: () => void = () => undefined;
    const saved = reply({ reminder_time: "21:00", options: OPTIONS });
    route("POST", {
      [READ]: () => reply({ reminder_time: "21:00", options: OPTIONS }),
      [CHANGE]: () => new Promise((resolve) => (answer = () => resolve(saved))),
    });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    const save = await screen.findByRole("button", { name: "Save" });
    save.focus();
    fireEvent.click(save);
    await waitFor(() => expect(save.getAttribute("aria-disabled")).toBe("true"));
    fireEvent.click(save);
    fireEvent.click(screen.getByRole("button", { name: "Stop reminders" }));
    expect(document.activeElement).toBe(save);
    expect(changes()).toHaveLength(1);
    answer();
    expect(await screen.findByText("Saved. Your reminder is at 21:00.")).toBeTruthy();
    expect(document.activeElement).toBe(save);
  });

  it("moves focus to Save once Stop has turned reminders off", async () => {
    route("POST", { [READ]: () => reply({ reminder_time: "21:00", options: OPTIONS }), [CHANGE]: () => reply({ reminder_time: null, options: OPTIONS }) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    fireEvent.click(await screen.findByRole("button", { name: "Stop reminders" }));
    expect(await screen.findByText("Reminders are off. You can turn them back on in Settings.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Stop reminders" })).toBeNull();
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: "Save" })));
  });

  it("keeps the form and says so when a save fails", async () => {
    route("POST", { [READ]: () => reply({ reminder_time: "21:00", options: OPTIONS }), [CHANGE]: () => failure(422) });
    renderWithClient(<ReminderView token={TOKEN} focusStop={false} />);
    fireEvent.click(await screen.findByRole("button", { name: "Save" }));
    expect(await screen.findByText("We couldn't save that. Try again in a minute.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Stop reminders" })).toBeTruthy();
  });
});
