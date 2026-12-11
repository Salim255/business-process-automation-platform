import { Component, inject, signal } from "@angular/core";
import { CommonModule } from "@angular/common";
import { FormsModule } from "@angular/forms";
import { ActivatedRoute } from "@angular/router";
import { Api, errorMessage } from "../core/api";
import { Icon, Empty, Status } from "../shared/ui";
@Component({
  standalone: true,
  imports: [CommonModule, FormsModule, Icon, Empty, Status],
  template: `<div class="page-heading">
      <div>
        <span class="eyebrow">A PLACE FOR EVERY PERSON</span>
        <h1>{{ title }}<span class="accent">.</span></h1>
        <p>
          {{
            kind === "users"
              ? "Manage your people, access, and reporting relationships."
              : "Build the structure that helps your organization work together."
          }}
        </p>
      </div>
      <button class="btn primary" (click)="show.set(!show())">
        <app-icon name="plus" />{{
          kind === "users"
            ? "Add person"
            : "Create " + (kind === "teams" ? "team" : "department")
        }}
      </button>
    </div>
    @if (error()) {
      <p role="alert" class="error">{{ error() }}</p>
    }
    @if (message()) {
      <p role="status" class="success">{{ message() }}</p>
    }
    @if (show()) {
      <section class="panel form-panel create-definition">
        <h2>
          {{
            editing
              ? kind === "teams"
                ? "Edit team"
                : "Edit department"
              : "Create " +
                (kind === "users"
                  ? "account"
                  : kind === "teams"
                    ? "team"
                    : "department")
          }}
        </h2>
        <form (ngSubmit)="save()">
          <label
            >{{ kind === "users" ? "Full name" : "Name"
            }}<input required [(ngModel)]="name" name="name" maxlength="160"
          /></label>
          @if (kind === "users") {
            <label
              >Email address<input
                type="email"
                required
                [(ngModel)]="email"
                name="email" /></label
            ><label
              >Initial password<input
                type="password"
                required
                minlength="12"
                maxlength="256"
                [(ngModel)]="password"
                name="password"
                autocomplete="new-password" /></label
            ><label
              >Role<select [(ngModel)]="role" name="role">
                @for (r of roles; track r) {
                  <option [value]="r">{{ r }}</option>
                }
              </select></label
            >
          }
          @if (kind === "departments") {
            <label
              >Parent department<select [(ngModel)]="parent" name="parent">
                <option value="">No parent</option>
                @for (d of items(); track d.id) {
                  @if (d.id !== editing?.id) {
                    <option [value]="d.id">{{ d.name }}</option>
                  }
                }
              </select></label
            ><label
              >Department manager<select [(ngModel)]="manager" name="manager">
                <option value="">Not assigned</option>
                @for (u of managers(); track u.member_id) {
                  <option [value]="u.member_id">{{ u.name }}</option>
                }
              </select></label
            >
          }
          <div class="form-actions">
            <button class="btn" type="button" (click)="close()">Cancel</button
            ><button class="btn primary" [disabled]="busy()">
              {{ editing ? "Save changes" : "Create" }}
            </button>
          </div>
        </form>
      </section>
    }
    <section class="panel">
      @if (loading()) {
        <p class="loading">Loading…</p>
      } @else if (!items().length) {
        <app-empty
          [title]="'No ' + title.toLowerCase() + ' yet'"
          text="Create the first one to get started."
          icon="users"
        />
      } @else {
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>{{ kind === "users" ? "Person" : "Name" }}</th>
                <th>
                  {{
                    kind === "users"
                      ? "Roles"
                      : kind === "departments"
                        ? "Manager"
                        : "Members"
                  }}
                </th>
                <th>{{ kind === "users" ? "Status" : "People" }}</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              @for (item of items(); track item.id) {
                <tr>
                  <td>
                    <strong>{{ item.name }}</strong>
                    @if (item.email) {
                      <small>{{ item.email }}</small>
                    }
                    @if (item.parent_id) {
                      <small
                        >Part of {{ departmentName(item.parent_id) }}</small
                      >
                    }
                  </td>
                  <td>
                    {{
                      kind === "users"
                        ? item.roles.join(", ")
                        : kind === "departments"
                          ? userName(item.manager_id)
                          : item.members.length
                    }}
                  </td>
                  <td>
                    @if (kind === "users") {
                      <app-status
                        [value]="item.active ? 'active' : 'inactive'"
                      />
                    } @else {
                      <span>{{ item.members.length }} members</span>
                    }
                  </td>
                  <td>
                    <div class="button-group">
                      @if (kind === "users") {
                        <button
                          class="btn small"
                          [disabled]="busy()"
                          (click)="toggle(item)"
                        >
                          {{ item.active ? "Deactivate" : "Activate" }}</button
                        ><select
                          aria-label="Assign role"
                          [ngModel]="item.roles[0]"
                          (ngModelChange)="changeRole(item, $event)"
                        >
                          @for (r of roles; track r) {
                            <option [value]="r">{{ r }}</option>
                          }
                        </select>
                      } @else {
                        <button class="btn small" (click)="selected.set(item)">
                          Assign people
                        </button>
                        @if (kind !== "users") {
                          <button class="btn small" (click)="edit(item)">
                            Edit
                          </button>
                        }
                      }
                    </div>
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      }
    </section>
    @if (selected(); as item) {
      <div class="modal-backdrop" (click)="selected.set(null)">
        <section
          class="modal panel form-panel"
          role="dialog"
          aria-modal="true"
          aria-labelledby="assign-heading"
          (click)="$event.stopPropagation()"
        >
          <h2 id="assign-heading">People in {{ item.name }}</h2>
          @for (id of item.members; track id) {
            <div class="assigned-member">
              <span>{{ userName(id) }}</span
              ><button
                class="btn small danger"
                [disabled]="busy()"
                (click)="remove(id)"
              >
                Remove
              </button>
            </div>
          }
          <p class="muted">Assign an organization member.</p>
          <label
            >Person<select [(ngModel)]="member">
              <option value="">Select a person</option>
              @for (u of users(); track u.member_id) {
                <option [value]="u.member_id">{{ u.name }}</option>
              }
            </select></label
          >
          <div class="form-actions">
            <button class="btn" (click)="selected.set(null)">Close</button
            ><button
              class="btn primary"
              [disabled]="!member || busy()"
              (click)="assign()"
            >
              Assign member
            </button>
          </div>
        </section>
      </div>
    }
    @if (kind === "users") {
      <section class="panel form-panel reporting-panel">
        <h2>Reporting relationships</h2>
        <p class="muted">
          Connect an employee with their manager. Department managers receive
          purchase approvals.
        </p>
        <div class="form-grid">
          <label
            >Employee<select [(ngModel)]="reportEmployee">
              <option value="">Select employee</option>
              @for (u of users(); track u.member_id) {
                <option [value]="u.member_id">{{ u.name }}</option>
              }
            </select></label
          ><label
            >Reports to<select [(ngModel)]="reportManager">
              <option value="">Select manager</option>
              @for (u of managers(); track u.member_id) {
                <option [value]="u.member_id">{{ u.name }}</option>
              }
            </select></label
          >
        </div>
        <button
          class="btn primary"
          [disabled]="!reportEmployee || !reportManager || busy()"
          (click)="report()"
        >
          Save reporting relationship
        </button>
        @for (r of reporting(); track r.employee_id) {
          <p>{{ userName(r.employee_id) }} → {{ userName(r.manager_id) }}</p>
        }
      </section>
    }`,
})
export class OrganizationPage {
  api = inject(Api);
  route = inject(ActivatedRoute);
  kind = this.route.snapshot.data["kind"] as string;
  title =
    this.kind === "users"
      ? "People"
      : this.kind === "teams"
        ? "Teams"
        : "Departments";
  items = signal<any[]>([]);
  users = signal<any[]>([]);
  reporting = signal<any[]>([]);
  loading = signal(true);
  busy = signal(false);
  error = signal("");
  message = signal("");
  show = signal(false);
  selected = signal<any>(null);
  name = "";
  email = "";
  password = "";
  role = "employee";
  parent = "";
  manager = "";
  member = "";
  reportEmployee = "";
  reportManager = "";
  editing: any = null;
  roles = [
    "administrator",
    "designer",
    "manager",
    "employee",
    "finance",
    "auditor",
  ];
  constructor() {
    this.load();
  }
  async load() {
    try {
      const [items, users] = await Promise.all([
        this.api.get<any[]>("/" + this.kind),
        this.api.get<any[]>("/users"),
      ]);
      this.items.set(items);
      this.users.set(users);
      if (this.kind === "users")
        this.reporting.set(await this.api.get("/reporting-relationships"));
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.loading.set(false);
    }
  }
  managers() {
    return this.users().filter(
      (u) =>
        u.active &&
        u.roles.some((r: string) => ["administrator", "manager"].includes(r)),
    );
  }
  userName(id: string) {
    return this.users().find((u) => u.member_id === id)?.name ?? "Not assigned";
  }
  departmentName(id: string) {
    return this.items().find((d) => d.id === id)?.name ?? "";
  }
  close() {
    this.show.set(false);
    this.editing = null;
    this.name = "";
    this.parent = "";
    this.manager = "";
    this.password = "";
  }
  edit(item: any) {
    this.editing = item;
    this.name = item.name;
    this.parent = item.parent_id ?? "";
    this.manager = item.manager_id ?? "";
    this.show.set(true);
  }
  async run(fn: () => Promise<any>, message: string) {
    this.busy.set(true);
    this.error.set("");
    try {
      await fn();
      this.message.set(message);
      await this.load();
      return true;
    } catch (e) {
      this.error.set(errorMessage(e));
      return false;
    } finally {
      this.busy.set(false);
    }
  }
  async save() {
    const body =
      this.kind === "users"
        ? {
            name: this.name,
            email: this.email,
            password: this.password,
            roles: [this.role],
          }
        : this.kind === "teams"
          ? { name: this.name }
          : {
              name: this.name,
              parent_id: this.parent || null,
              manager_id: this.manager || null,
              version: this.editing?.version ?? 1,
            };
    if (
      await this.run(
        () =>
          this.editing
            ? this.api.put("/" + this.kind + "/" + this.editing.id, body)
            : this.api.post("/" + this.kind, body),
        "Saved successfully.",
      )
    )
      this.close();
  }
  async toggle(u: any) {
    await this.run(
      () =>
        this.api.put("/users/" + u.member_id + "/activation", {
          active: !u.active,
        }),
      "Account status updated.",
    );
  }
  async changeRole(u: any, role: string) {
    await this.run(
      () => this.api.put("/users/" + u.member_id + "/roles", { roles: [role] }),
      "Role assignment updated.",
    );
  }
  async remove(id: string) {
    const item = this.selected();
    if (
      await this.run(
        () =>
          this.api.delete("/" + this.kind + "/" + item.id + "/members/" + id),
        "Member removed.",
      )
    )
      this.selected.set(this.items().find((x) => x.id === item.id));
  }
  async assign() {
    if (
      await this.run(
        () =>
          this.api.post(
            "/" + this.kind + "/" + this.selected().id + "/members",
            { member_id: this.member },
          ),
        "Member assigned.",
      )
    ) {
      this.selected.set(null);
      this.member = "";
    }
  }
  async report() {
    await this.run(
      () =>
        this.api.put("/reporting-relationships", {
          employee_id: this.reportEmployee,
          manager_id: this.reportManager,
        }),
      "Reporting relationship saved.",
    );
  }
}
