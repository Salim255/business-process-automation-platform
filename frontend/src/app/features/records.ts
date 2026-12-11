import { Component, inject, signal } from "@angular/core";
import { CommonModule } from "@angular/common";
import { FormsModule } from "@angular/forms";
import { ActivatedRoute, RouterLink } from "@angular/router";
import { Api, Auth, errorMessage } from "../core/api";
import { Icon, Status, Empty, Timeline } from "../shared/ui";
@Component({
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterLink,
    Icon,
    Status,
    Empty,
    Timeline,
  ],
  template: `<div class="page-heading">
      <div>
        <span class="eyebrow">{{
          kind === "notifications"
            ? "STAY IN THE LOOP"
            : "A RECORD YOU CAN RELY ON"
        }}</span>
        <h1>{{ title }}<span class="accent">.</span></h1>
        <p>
          {{
            kind === "executions"
              ? "Follow the progress and outcome of each process."
              : kind === "audit"
                ? "Accountable actions across your organization."
                : kind === "roles"
                  ? "Organization-scoped access, with clear responsibilities."
                  : "Updates on the work that matters to you."
          }}
        </p>
      </div>
    </div>
    @if (error()) {
      <p role="alert" class="error">{{ error() }}</p>
    }
    @if (detail()) {
      <section class="panel form-panel">
        <div class="button-group">
          <app-status [value]="detail().status" /><app-status
            [value]="detail().outcome || 'in_progress'"
          /><a
            class="text-link"
            [routerLink]="['/requests', detail().request_id]"
            >View request →</a
          >
        </div>
        <app-timeline [events]="detail().events" />
      </section>
    } @else if (loading()) {
      <p class="loading">Loading…</p>
    } @else if (!items().length) {
      <section class="panel">
        <app-empty
          [title]="'No ' + title.toLowerCase() + ' yet'"
          text="Records will appear here as your team works."
        />
      </section>
    } @else {
      <section class="panel">
        @switch (kind) {
          @case ("notifications") {
            @for (n of items(); track n.id) {
              <div class="notification-row" [class.unread]="!n.read">
                <span class="preview-icon"><app-icon name="bell" /></span>
                <div>
                  <a [routerLink]="['/requests', n.request_id]">{{
                    n.message
                  }}</a
                  ><small>{{ n.created_at | date: "medium" }}</small>
                </div>
                @if (!n.read) {
                  <button class="btn small" (click)="markRead(n)">
                    Mark read
                  </button>
                } @else {
                  <app-icon name="check" />
                }
              </div>
            }
          }
          @case ("roles") {
            @for (r of items(); track r.name) {
              <div class="role-row">
                <span class="preview-icon"><app-icon name="shield" /></span>
                <div>
                  <h3>{{ r.label }}</h3>
                  <p>
                    {{
                      r.permissions.join(" · ") ||
                        "Personal requests and explicitly assigned tasks"
                    }}
                  </p>
                </div>
              </div>
            }
          }
          @case ("executions") {
            <div class="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Execution</th>
                    <th>Status</th>
                    <th>Outcome</th>
                    <th>Started</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  @for (e of items(); track e.id) {
                    <tr>
                      <td>
                        <a [routerLink]="['/executions', e.id]">{{
                          e.id.slice(0, 8)
                        }}</a>
                      </td>
                      <td><app-status [value]="e.status" /></td>
                      <td>{{ e.outcome || "Awaiting decision" }}</td>
                      <td>{{ e.created_at | date: "medium" }}</td>
                      <td>
                        <a [routerLink]="['/executions', e.id]">Timeline →</a>
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
          @default {
            <div class="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Action</th>
                    <th>Entity</th>
                    <th>Actor</th>
                    <th>Timestamp</th>
                    <th>Correlation</th>
                  </tr>
                </thead>
                <tbody>
                  @for (e of items(); track e.id) {
                    <tr>
                      <td>{{ e.event_type }}</td>
                      <td class="mono">{{ e.entity_id.slice(0, 8) }}</td>
                      <td class="mono">
                        {{ e.actor_id?.slice(0, 8) || "System" }}
                      </td>
                      <td>{{ e.created_at | date: "medium" }}</td>
                      <td class="mono">{{ e.correlation_id.slice(0, 8) }}</td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
        }
      </section>
      @if (kind !== "roles") {
        <div class="pagination">
          <span>Page {{ page }}</span>
          <div>
            <button
              class="btn"
              [disabled]="page === 1"
              (click)="load(page - 1)"
            >
              Previous</button
            ><button
              class="btn"
              [disabled]="items().length < size"
              (click)="load(page + 1)"
            >
              Next
            </button>
          </div>
        </div>
      }
    }`,
})
export class Records {
  api = inject(Api);
  route = inject(ActivatedRoute);
  kind = this.route.snapshot.data["kind"] as string;
  title =
    this.kind === "audit"
      ? "Audit log"
      : this.kind === "roles"
        ? "Roles & permissions"
        : this.kind === "notifications"
          ? "Notifications"
          : "Executions";
  items = signal<any[]>([]);
  detail = signal<any>(null);
  loading = signal(true);
  error = signal("");
  page = 1;
  size = 30;
  constructor() {
    this.load();
  }
  async load(page = 1) {
    this.page = page;
    try {
      const id = this.route.snapshot.paramMap.get("id");
      if (id) this.detail.set(await this.api.get("/executions/" + id));
      else
        this.items.set(
          await this.api.get(
            "/" + this.kind + "?page=" + page + "&size=" + this.size,
          ),
        );
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.loading.set(false);
    }
  }
  async markRead(n: any) {
    try {
      await this.api.post("/notifications/" + n.id + "/read");
      await this.load(this.page);
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }
}
@Component({
  standalone: true,
  imports: [FormsModule],
  template: `<div class="page-heading">
      <div>
        <span class="eyebrow">MAKE YOURSELF AT HOME</span>
        <h1>Profile & settings<span class="accent">.</span></h1>
        <p>Your account, your preferences.</p>
      </div>
    </div>
    @if (error()) {
      <p class="error" role="alert">{{ error() }}</p>
    }
    @if (message()) {
      <p class="success" role="status">{{ message() }}</p>
    }
    <div class="detail-grid">
      <section class="panel form-panel">
        <h2>Personal details</h2>
        <form (ngSubmit)="save()">
          <label
            >Full name<input
              required
              maxlength="160"
              [(ngModel)]="name"
              name="name" /></label
          ><label>Email<input [value]="auth.user()?.email" disabled /></label
          ><label
            >Appearance<select [(ngModel)]="theme" name="theme">
              <option value="light">Light</option>
              <option value="dark">Dark</option>
            </select></label
          ><button class="btn primary" [disabled]="busy()">
            Save preferences
          </button>
        </form>
      </section>
      <section class="panel form-panel">
        <h2>Change password</h2>
        <p class="muted">
          Changing your password signs out all active sessions.
        </p>
        <form (ngSubmit)="change()">
          <label
            >Current password<input
              type="password"
              required
              [(ngModel)]="oldPassword"
              name="old"
              autocomplete="current-password" /></label
          ><label
            >New password<input
              type="password"
              required
              minlength="12"
              maxlength="256"
              [(ngModel)]="newPassword"
              name="new"
              autocomplete="new-password" /></label
          ><button class="btn" [disabled]="busy()">Change password</button>
        </form>
      </section>
    </div>
    @if (auth.has("administrator")) {
      <section class="panel form-panel reporting-panel">
        <h2>Organization settings</h2>
        <div class="form-grid">
          <form (ngSubmit)="organization(false)">
            <label
              >Workspace name<input
                required
                maxlength="160"
                [(ngModel)]="orgName"
                name="orgName" /></label
            ><button class="btn" [disabled]="busy()">Rename workspace</button>
          </form>
          <form (ngSubmit)="organization(true)">
            <label
              >New workspace name<input
                required
                maxlength="160"
                [(ngModel)]="newOrgName"
                name="newOrgName" /></label
            ><button class="btn primary" [disabled]="busy()">
              Create organization
            </button>
          </form>
        </div>
      </section>
    }`,
})
export class Profile {
  api = inject(Api);
  auth = inject(Auth);
  name = this.auth.user()?.name ?? "";
  theme = this.auth.user()?.theme ?? "light";
  orgName = this.auth.org()?.name ?? "";
  newOrgName = "";
  oldPassword = "";
  newPassword = "";
  busy = signal(false);
  error = signal("");
  message = signal("");
  async save() {
    this.busy.set(true);
    try {
      this.auth.accept(
        await this.api.put("/auth/profile", {
          name: this.name,
          theme: this.theme,
        }),
      );
      this.message.set("Preferences saved.");
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
  async organization(create: boolean) {
    this.busy.set(true);
    this.error.set("");
    try {
      if (create)
        await this.api.post("/organizations", { name: this.newOrgName });
      else await this.api.put("/organizations/current", { name: this.orgName });
      this.auth.accept(await this.api.get("/auth/me"));
      this.message.set(
        create
          ? "Organization created. Select it from the workspace menu."
          : "Organization renamed.",
      );
      this.newOrgName = "";
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
  async change() {
    this.busy.set(true);
    try {
      await this.api.post("/auth/password", {
        old_password: this.oldPassword,
        new_password: this.newPassword,
      });
      this.auth.user.set(null);
      await this.auth.router.navigateByUrl("/login");
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
}
