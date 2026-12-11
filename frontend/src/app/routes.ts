import { Routes } from "@angular/router";
import { authGuard, permissionGuard } from "./core/api";
const admin = ["administrator"];
export const routes: Routes = [
  {
    path: "login",
    loadComponent: () => import("./features/login").then((m) => m.Login),
  },
  {
    path: "",
    canActivate: [authGuard],
    loadComponent: () => import("./layouts/shell").then((m) => m.Shell),
    children: [
      {
        path: "dashboard",
        loadComponent: () =>
          import("./features/dashboard").then((m) => m.Dashboard),
      },
      {
        path: "requests/new",
        loadComponent: () =>
          import("./features/requests").then((m) => m.NewRequest),
      },
      {
        path: "requests/:id/edit",
        loadComponent: () =>
          import("./features/requests").then((m) => m.NewRequest),
      },
      {
        path: "requests/:id",
        loadComponent: () =>
          import("./features/requests").then((m) => m.RequestDetail),
      },
      {
        path: "requests",
        loadComponent: () =>
          import("./features/requests").then((m) => m.Requests),
      },
      {
        path: "tasks/:id",
        loadComponent: () =>
          import("./features/tasks").then((m) => m.TaskDetail),
      },
      {
        path: "tasks",
        loadComponent: () => import("./features/tasks").then((m) => m.Tasks),
      },
      ...["forms", "workflows"].flatMap((kind) => [
        {
          path: kind + "/:id/versions",
          data: { kind },
          loadComponent: () =>
            import("./features/definitions").then((m) => m.DefinitionDetail),
        },
        {
          path: kind + "/:id",
          data: { kind },
          loadComponent: () =>
            import("./features/definitions").then((m) => m.DefinitionDetail),
        },
        {
          path: kind,
          data: { kind },
          loadComponent: () =>
            import("./features/definitions").then((m) => m.Definitions),
        },
      ]),
      ...[
        { path: "organization/departments", kind: "departments" },
        { path: "organization/teams", kind: "teams" },
        { path: "organization/employees", kind: "users" },
        { path: "admin/users", kind: "users" },
      ].map((r) => ({
        path: r.path,
        data: { kind: r.kind, roles: admin },
        canActivate: [permissionGuard],
        loadComponent: () =>
          import("./features/organization").then((m) => m.OrganizationPage),
      })),
      ...[
        { path: "executions/:id", kind: "executions", roles: null },
        { path: "executions", kind: "executions", roles: null },
        { path: "notifications", kind: "notifications", roles: null },
        {
          path: "admin/audit",
          kind: "audit",
          roles: ["administrator", "auditor"],
        },
        { path: "admin/roles", kind: "roles", roles: admin },
      ].map((r) => ({
        path: r.path,
        data: { kind: r.kind, roles: r.roles },
        canActivate: r.roles ? [permissionGuard] : [],
        loadComponent: () =>
          import("./features/records").then((m) => m.Records),
      })),
      {
        path: "settings/profile",
        loadComponent: () =>
          import("./features/records").then((m) => m.Profile),
      },
      { path: "", pathMatch: "full", redirectTo: "dashboard" },
    ],
  },
  { path: "**", redirectTo: "dashboard" },
];
