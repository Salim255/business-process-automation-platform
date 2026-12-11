import { Component, inject, signal } from "@angular/core";
import {
  RouterOutlet,
  RouterLink,
  RouterLinkActive,
  Router,
  NavigationEnd,
} from "@angular/router";
import { FormsModule } from "@angular/forms";
import { Auth, Api, errorMessage } from "../core/api";
import { Icon } from "../shared/ui";
@Component({
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive, FormsModule, Icon],
  template: ` <div class="app-layout" [class.nav-open]="mobile()">
    <aside class="sidebar">
      <a routerLink="/dashboard" class="brand"
        ><span class="brand-symbol"><app-icon name="flow" /></span>flowline<span
          class="brand-period"
          >.</span
        ></a
      >
      <div class="workspace-picker">
        <span class="workspace-avatar">{{
          auth.org()?.name?.slice(0, 1)
        }}</span>
        <div>
          <small>WORKSPACE</small
          ><select
            aria-label="Organization"
            [ngModel]="auth.org()?.id"
            (ngModelChange)="switchOrg($event)"
          >
            @for (org of auth.user()?.organizations; track org.id) {
              <option [value]="org.id">{{ org.name }}</option>
            }
          </select>
        </div>
      </div>
      <nav aria-label="Main navigation" (click)="mobile.set(false)">
        <span class="nav-caption">WORKSPACE</span>
        @for (link of links; track link.path) {
          @if (true) {
            <a
              [routerLink]="link.path"
              routerLinkActive="selected"
              (click)="mobile.set(false)"
              ><app-icon [name]="link.icon" /><span>{{ link.label }}</span>
              @if (link.path === "/tasks" && pending()) {
                <b class="nav-count">{{ pending() }}</b>
              }
            </a>
          }
        }
        <span class="nav-caption">ORGANIZATION</span>
        @if (auth.has("administrator")) {
          <a routerLink="/organization/departments" routerLinkActive="selected"
            ><app-icon name="building" />Departments</a
          ><a routerLink="/organization/teams" routerLinkActive="selected"
            ><app-icon name="users" />Teams</a
          ><a routerLink="/organization/employees" routerLinkActive="selected"
            ><app-icon name="users" />People</a
          ><a routerLink="/admin/invitations" routerLinkActive="selected"><app-icon name="users"/>Invitations</a>
              <a routerLink="/admin/roles" routerLinkActive="selected"
            ><app-icon name="shield" />Roles & permissions</a
          >
        }
        @if (auth.has("administrator", "auditor")) {
          <a routerLink="/admin/audit" routerLinkActive="selected"
            ><app-icon name="clock" />Audit log</a
          >
        }
      </nav>
      <div class="sidebar-bottom">
        <div class="workspace-note">
          <span class="live-dot"></span>Local workspace<small
            >Your data stays with you.</small
          >
        </div>
        <a routerLink="/settings/profile" class="profile-link"
          ><span class="avatar">{{ initials() }}</span>
          <div>
            <strong>{{ auth.user()?.name }}</strong
            ><small>{{ auth.org()?.roles?.[0] }}</small>
          </div>
          <app-icon name="settings"
        /></a>
      </div>
    </aside>
    <div class="main-area">
      <header class="topbar">
        <div class="breadcrumb">
          <button
            class="icon-btn mobile-menu"
            (click)="mobile.set(!mobile())"
            aria-label="Toggle menu"
          >
            <app-icon name="menu" /></button
          ><span>Workspace</span><span class="slash">/</span
          ><strong>{{ section() }}</strong>
        </div>
        <div class="header-actions">
          <span class="environment"
            ><span class="live-dot"></span>All systems local</span
          ><button class="icon-btn" (click)="theme()" aria-label="Toggle theme">
            <app-icon name="sun" /></button
          ><a
            class="icon-btn notification-link"
            routerLink="/notifications"
            aria-label="Notifications"
            ><app-icon name="bell" />
            @if (unread()) {
              <i></i>
            }
          </a>
          <details class="profile-menu">
            <summary class="avatar" aria-label="User menu">
              {{ initials() }}
            </summary>
            <div>
              <a routerLink="/settings/profile">Profile & settings</a
              ><button (click)="logout()">Sign out</button>
            </div>
          </details>
        </div>
      </header>
      @if (error()) {
        <div class="error" role="alert">{{ error() }}</div>
      }
      <main><router-outlet /></main>
      <footer class="app-footer">
        <span>Clarity in every step.</span><span>FLOWLINE / V0.1</span>
      </footer>
    </div>
  </div>`,
})
export class Shell {
  auth = inject(Auth);
  api = inject(Api);
  router = inject(Router);
  mobile = signal(false);
  section = signal("Overview");
  unread = signal(0);
  pending = signal(0);
  error = signal("");
  links = [
    { path: "/dashboard", label: "Overview", icon: "grid", roles: null },
    { path: "/tasks", label: "My inbox", icon: "inbox", roles: null },
    { path: "/requests", label: "Requests", icon: "file", roles: null },
    { path: "/workflows", label: "Workflows", icon: "flow", roles: null },
    { path: "/forms", label: "Forms", icon: "file", roles: null },
    { path: "/executions", label: "Executions", icon: "clock", roles: null },
  ];
  constructor() {
    this.refresh();
    this.router.events.subscribe((e) => {
      if (e instanceof NavigationEnd) {
        this.section.set(this.label(e.urlAfterRedirects));
        this.refresh();
      }
    });
  }
  label(url: string) {
    const parts = url.split("/").filter(Boolean);
    return parts[0] === "dashboard"
      ? "Overview"
      : parts
          .map((p) => (p.length > 30 ? "Detail" : p.replaceAll("-", " ")))
          .join(" / ");
  }
  initials() {
    return this.auth
      .user()
      ?.name.split(" ")
      .map((s) => s[0])
      .slice(0, 2)
      .join("");
  }
  async refresh() {
    try {
      const [notifications, tasks] = await Promise.all([
        this.api.get<any[]>("/notifications"),
        this.api.get("/tasks?status=pending"),
      ]);
      this.unread.set(notifications.filter((n) => !n.read).length);
      this.pending.set(tasks.total);
    } catch {}
  }
  async switchOrg(id: string) {
    this.auth.org.set(
      this.auth.user()!.organizations.find((o) => o.id === id)!,
    );
    await this.router.navigateByUrl("/dashboard");
    location.reload();
  }
  theme() {
    document.documentElement.dataset["theme"] =
      document.documentElement.dataset["theme"] === "dark" ? "light" : "dark";
  }
  async logout() {
    try {
      await this.auth.logout();
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }
}
