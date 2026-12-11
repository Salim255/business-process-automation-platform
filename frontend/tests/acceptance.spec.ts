import { test, expect, Page } from "@playwright/test";
const password = "Synthetic-browser-password-2026";
async function login(page: Page, email: string) {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in to workspace" }).click();
  await expect(page).toHaveURL(/dashboard/);
}
async function logout(page: Page) {
  await page.getByLabel("User menu").click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/login/);
}
async function createPerson(
  page: Page,
  name: string,
  email: string,
  role: string,
) {
  await page.getByRole("button", { name: "Add person" }).click();
  await page.getByLabel("Full name").fill(name);
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Initial password").fill(password);
  await page
    .getByRole("combobox", { name: "Role", exact: true })
    .selectOption(role);
  await page.getByRole("button", { name: "Create", exact: true }).click();
  await expect(
    page.getByRole("cell", { name: email, exact: false }),
  ).toBeVisible();
}

test("real organization setup → employee request → manager approval and rejection", async ({
  page,
}) => {
  await page.goto("/requests");
  await expect(page).toHaveURL(/login/);
  await login(page, "admin@example.test");
  await page.goto("/organization/employees");
  await createPerson(page, "Morgan Manager", "manager@example.test", "manager");
  await createPerson(
    page,
    "Elliot Employee",
    "employee@example.test",
    "employee",
  );
  await page.goto("/organization/departments");
  await page.getByRole("button", { name: "Create department" }).click();
  await page.getByLabel("Name", { exact: true }).fill("Engineering");
  await page
    .getByRole("combobox", { name: "Department manager", exact: true })
    .selectOption({ label: "Morgan Manager" });
  await page.getByRole("button", { name: "Create", exact: true }).click();
  await page.getByRole("button", { name: "Assign people" }).click();
  await page
    .getByRole("combobox", { name: "Person", exact: true })
    .selectOption({ label: "Elliot Employee" });
  await page.getByRole("button", { name: "Assign member" }).click();
  await expect(page.getByRole("dialog")).not.toBeVisible();
  await page.goto("/organization/employees");
  await page
    .getByRole("combobox", { name: "Employee", exact: true })
    .selectOption({ label: "Elliot Employee" });
  await page
    .getByRole("combobox", { name: "Reports to", exact: true })
    .selectOption({ label: "Morgan Manager" });
  await page
    .getByRole("button", { name: "Save reporting relationship" })
    .click();
  await expect(page.getByText("Reporting relationship saved.")).toBeVisible();
  await page.goto("/forms");
  await page.getByRole("button", { name: "New form" }).click();
  await page.getByLabel("Name", { exact: true }).fill("Purchase request");
  await page.getByRole("button", { name: "Create draft" }).click();
  await expect(page.getByLabel("Field label")).toHaveValue("Requested item");
  await page.getByRole("button", { name: "Publish version" }).click();
  await expect(
    page.getByText("Version published.", { exact: true }),
  ).toBeVisible();
  await page.goto("/workflows");
  await page.getByRole("button", { name: "New workflow" }).click();
  await page.getByLabel("Name", { exact: true }).fill("Purchase approval");
  await page
    .getByRole("combobox", { name: "Published form", exact: true })
    .selectOption({ label: "Purchase request · v1" });
  await page.getByRole("button", { name: "Create draft" }).click();
  await page.getByRole("button", { name: "Publish version" }).click();
  await expect(
    page.getByText("Version published.", { exact: true }),
  ).toBeVisible();
  await logout(page);
  for (const outcome of ["approved", "rejected"]) {
    await login(page, "employee@example.test");
    await page.goto("/requests/new");
    await page.getByLabel("Request title").fill("Laptop · " + outcome);
    await page
      .getByRole("combobox", { name: "Department", exact: true })
      .selectOption({ label: "Engineering" });
    await page
      .getByRole("combobox", { name: "Approval workflow", exact: true })
      .selectOption({ label: "Purchase approval · v1" });
    await page.getByLabel("Requested amount").fill("1200.00");
    await page
      .getByLabel("Description", { exact: true })
      .fill("Development laptop");
    await page
      .getByLabel("Business justification")
      .fill("Replace aging engineering equipment");
    await page.getByLabel("Requested item").fill("Laptop");
    await page.getByRole("button", { name: "Submit for approval" }).click();
    await expect(page.locator(".page-heading app-status")).toContainText(
      "under review",
    );
    const requestUrl = page.url();
    await expect(
      page.getByText("task assigned", { exact: true }),
    ).toBeVisible();
    await logout(page);
    await login(page, "manager@example.test");
    await page.goto("/tasks");
    await page.getByRole("link", { name: "Review", exact: true }).click();
    await expect(page).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    const taskId = page.url().split("/").pop();
    if (outcome === "rejected")
      await page.getByLabel("Decision note").fill("Outside current budget");
    await page
      .getByRole("button", {
        name: outcome === "approved" ? "Approve request" : "Reject request",
        exact: true,
      })
      .click();
    await expect(page.locator(".success")).toContainText("Request " + outcome);
    const me = await (await page.request.get("/api/v1/auth/me")).json();
    const csrf = (await page.context().cookies()).find(
      (c) => c.name === "bpa_csrf",
    )!.value;
    const duplicate = await page.request.post(
      "/api/v1/tasks/" + taskId + "/decisions",
      {
        headers: {
          "X-CSRF-Token": csrf,
          "X-Organization-ID": me.organizations[0].id,
        },
        data: { outcome, reason: "duplicate" },
      },
    );
    expect(duplicate.status(), await duplicate.text()).toBe(409);
    await logout(page);
    await login(page, "employee@example.test");
    await page.goto(requestUrl);
    await expect(page.locator(".page-heading app-status")).toContainText(
      outcome,
    );
    await expect(
      page.getByText("workflow completed", { exact: true }),
    ).toBeVisible();
    await page.goto("/notifications");
    await expect(
      page.getByRole("link", {
        name: "Request " + outcome + ": Laptop · " + outcome,
      }),
    ).toBeVisible();
    await logout(page);
  }
  await login(page, "admin@example.test");
  await page.goto("/dashboard");
  await expect(
    page
      .locator(".stat-card")
      .filter({ hasText: "Approved requests" })
      .locator("strong"),
  ).toHaveText("1");
  await expect(
    page
      .locator(".stat-card")
      .filter({ hasText: "Rejected requests" })
      .locator("strong"),
  ).toHaveText("1");
  await page.screenshot({
    path: "test-results/dashboard-desktop.png",
    fullPage: true,
    animations: "disabled",
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({
    path: "test-results/dashboard-mobile.png",
    fullPage: true,
    animations: "disabled",
  });
});

test("login errors, session restoration, persisted theme and mobile navigation", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email address").fill("admin@example.test");
  await page.getByLabel("Password", { exact: true }).fill("incorrect-password");
  await page.getByRole("button", { name: "Sign in to workspace" }).click();
  await expect(page.getByRole("alert")).toContainText("Invalid credentials");
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in to workspace" }).click();
  await expect(page).toHaveURL(/dashboard/);
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Your work, in motion." }),
  ).toBeVisible();
  await page.goto("/settings/profile");
  await page
    .getByRole("combobox", { name: "Appearance", exact: true })
    .selectOption("dark");
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(page.getByRole("status")).toContainText("Preferences saved.");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Toggle menu" }).click();
  await page.getByRole("link", { name: "Overview", exact: true }).click();
  await expect(page).toHaveURL(/dashboard/);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await expect(
    page.getByRole("heading", { name: "Recent requests", exact: true }),
  ).toBeVisible();
  await expect(page.locator(".app-layout")).not.toHaveClass(/nav-open/);
  await page.screenshot({
    path: "test-results/dashboard-dark-mobile.png",
    fullPage: true,
    animations: "disabled",
  });
});
