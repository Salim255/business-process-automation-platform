import { Component, inject, signal } from "@angular/core";
import { CommonModule } from "@angular/common";
import { FormsModule } from "@angular/forms";
import { RouterLink, ActivatedRoute, Router } from "@angular/router";
import { Api, Auth, errorMessage } from "../core/api";
import { Icon, Status, Empty } from "../shared/ui";

@Component({
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, Icon, Status, Empty],
  template: `<div class="page-heading">
      <div>
        <span class="eyebrow">{{
          kind === "forms"
            ? "THE RIGHT INFORMATION, FROM THE START"
            : "A CLEAR PATH FOR EVERY PROCESS"
        }}</span>
        <h1>
          {{ kind === "forms" ? "Forms" : "Workflows"
          }}<span class="accent">.</span>
        </h1>
        <p>
          {{
            kind === "forms"
              ? "Build the forms that turn ideas into actionable requests."
              : "Define and publish your team’s approval processes."
          }}
        </p>
      </div>
      @if (auth.has("administrator", "designer")) {
        <button class="btn primary" (click)="creating.set(!creating())">
          <app-icon name="plus" />New
          {{ kind === "forms" ? "form" : "workflow" }}
        </button>
      }
    </div>
    @if (error()) {
      <p class="error" role="alert">{{ error() }}</p>
    }
    @if (creating()) {
      <section class="panel form-panel create-definition">
        <h2>Create a {{ kind === "forms" ? "form" : "workflow" }}</h2>
        <label
          >Name<input
            [(ngModel)]="name"
            placeholder="e.g. Purchase request"
            maxlength="160"
        /></label>
        @if (kind === "workflows") {
          <label
            >Published form<select [(ngModel)]="formId">
              <option value="">Select a form</option>
              @for (f of forms(); track f.version_id) {
                <option [value]="f.version_id">
                  {{ f.name }} · v{{ f.number }}
                </option>
              }
            </select></label
          >
        }
        <p class="muted">
          {{
            kind === "forms"
              ? "Start with an item field, then configure the details."
              : "Start → Department manager approval → End. This is the executable V0.1 template."
          }}
        </p>
        <button
          class="btn primary"
          [disabled]="
            busy() || !name.trim() || (kind === 'workflows' && !formId)
          "
          (click)="create()"
        >
          Create draft
        </button>
      </section>
    }
    @if (loading()) {
      <p class="loading">Loading definitions…</p>
    } @else if (!items().length) {
      <section class="panel">
        <app-empty
          [title]="'No ' + kind + ' yet'"
          text="Create your first definition to get started."
          icon="flow"
        />
      </section>
    } @else {
      <div class="definition-grid">
        @for (d of items(); track d.version_id) {
          <a
            class="panel definition-card"
            [routerLink]="['/', kind, d.version_id]"
            ><div class="definition-top">
              <span class="definition-icon"
                ><app-icon [name]="kind === 'forms' ? 'file' : 'flow'" /></span
              ><app-status [value]="d.archived ? 'archived' : d.status" />
            </div>
            <h2>{{ d.name }}</h2>
            <p>
              {{
                kind === "forms"
                  ? d.schema.fields.length + " configurable fields"
                  : d.structure.activities.length +
                    " activities · Sequential approval"
              }}
            </p>
            <div class="definition-bottom">
              <span>Version {{ d.number }}</span
              ><span>Open editor <app-icon name="arrow" /></span></div
          ></a>
        }
      </div>
    }`,
})
export class Definitions {
  api = inject(Api);
  auth = inject(Auth);
  route = inject(ActivatedRoute);
  router = inject(Router);
  kind = this.route.snapshot.data["kind"] as string;
  items = signal<any[]>([]);
  forms = signal<any[]>([]);
  creating = signal(false);
  loading = signal(true);
  busy = signal(false);
  error = signal("");
  name = "";
  formId = "";
  constructor() {
    this.load();
  }
  async load() {
    try {
      this.items.set(await this.api.get("/" + this.kind));
      if (this.kind === "workflows")
        this.forms.set(
          (await this.api.get<any[]>("/forms")).filter(
            (f) => f.status === "published" && !f.archived,
          ),
        );
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.loading.set(false);
    }
  }
  async create() {
    this.busy.set(true);
    try {
      const payload =
        this.kind === "forms"
          ? {
              name: this.name,
              schema: {
                fields: [
                  {
                    key: "item",
                    label: "Requested item",
                    type: "short_text",
                    required: true,
                    max_length: 200,
                  },
                ],
              },
            }
          : {
              name: this.name,
              form_version_id: this.formId,
              structure: defaultStructure(),
            };
      const d = await this.api.post("/" + this.kind, payload);
      await this.router.navigate(["/", this.kind, d.version_id]);
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
}
function defaultStructure() {
  return {
    activities: [
      {
        key: "start",
        type: "start",
        label: "Request submitted",
        assignee: null,
      },
      {
        key: "approval",
        type: "approval",
        label: "Department manager approval",
        assignee: "department_manager",
      },
      { key: "end", type: "end", label: "Complete", assignee: null },
    ],
    transitions: [
      { source: "start", target: "approval" },
      { source: "approval", target: "end" },
    ],
  };
}
@Component({
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, Icon, Status],
  template: `<a class="back-link" [routerLink]="['/', kind]"
      >← All {{ kind }}</a
    >
    @if (error()) {
      <p class="error" role="alert">{{ error() }}</p>
    }
    @if (message()) {
      <p class="success" role="status">{{ message() }}</p>
    }
    @if (item(); as d) {
      <div class="page-heading">
        <div>
          <span class="eyebrow"
            >{{ kind === "forms" ? "FORM" : "WORKFLOW" }} DEFINITION · VERSION
            {{ d.number }}</span
          >
          <h1>{{ d.name }}</h1>
          <p>
            {{
              d.status === "published"
                ? "Published versions are immutable. Create a revision to make changes."
                : "Configure your draft, then publish when it’s ready."
            }}
          </p>
        </div>
        <div class="button-group">
          <app-status [value]="d.status" />
          @if (auth.has("administrator", "designer")) {
            @if (d.status === "draft") {
              <button class="btn" [disabled]="busy()" (click)="save()">
                Save draft</button
              ><button
                class="btn primary"
                [disabled]="busy()"
                (click)="action('publish')"
              >
                Publish version
              </button>
            } @else {
              <button
                class="btn primary"
                [disabled]="busy()"
                (click)="action('revise')"
              >
                Create revision
              </button>
            }
          }
        </div>
      </div>
      <div class="tabs page-tabs">
        <button [class.active]="!history()" (click)="history.set(false)">
          Definition</button
        ><button [class.active]="history()" (click)="loadHistory()">
          Version history
        </button>
      </div>
      @if (history()) {
        <section class="panel">
          <table>
            <thead>
              <tr>
                <th>Version</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              @for (v of versions(); track v.version_id) {
                <tr>
                  <td>Version {{ v.number }}</td>
                  <td><app-status [value]="v.status" /></td>
                  <td>
                    <a
                      [routerLink]="['/', kind, v.version_id]"
                      (click)="open(v.version_id)"
                      >Open →</a
                    >
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </section>
      } @else {
        <section class="panel form-panel">
          <fieldset
            [disabled]="
              d.status !== 'draft' || !auth.has('administrator', 'designer')
            "
          >
            <legend>
              {{ kind === "forms" ? "Form fields" : "Process activities" }}
            </legend>
            @if (kind === "forms") {
              @for (field of fields; track $index; let i = $index) {
                <div class="field-editor">
                  <div class="field-index">{{ i + 1 }}</div>
                  <div class="form-grid">
                    <label>Field label<input [(ngModel)]="field.label" /></label
                    ><label
                      >Field key<input
                        [(ngModel)]="field.key"
                        pattern="[a-z][a-z0-9_]*" /></label
                    ><label
                      >Type<select [(ngModel)]="field.type">
                        @for (t of types; track t) {
                          <option [value]="t">{{ t.replace("_", " ") }}</option>
                        }
                      </select></label
                    ><label class="checkbox-label"
                      ><input
                        type="checkbox"
                        [(ngModel)]="field.required"
                      />Required field</label
                    >
                    @if (["integer", "decimal"].includes(field.type)) {
                      <label
                        >Minimum<input
                          type="number"
                          [(ngModel)]="field.minimum" /></label
                      ><label
                        >Maximum<input
                          type="number"
                          [(ngModel)]="field.maximum"
                      /></label>
                    }
                    @if (["short_text", "long_text"].includes(field.type)) {
                      <label
                        >Maximum length<input
                          type="number"
                          [(ngModel)]="field.max_length"
                      /></label>
                    }
                    @if (field.type === "select") {
                      <label
                        >Allowed values (comma separated)<input
                          [ngModel]="field.options.join(', ')"
                          (ngModelChange)="
                            field.options = $event.split(',').map(trim)
                          "
                      /></label>
                    }
                  </div>
                  <button
                    class="icon-btn danger"
                    (click)="fields.splice(i, 1)"
                    aria-label="Remove field"
                  >
                    ×
                  </button>
                </div>
              }
              <button class="btn" (click)="addField()">
                <app-icon name="plus" />Add field
              </button>
            } @else {
              <p class="info-note">
                V0.1 executes a fixed three-step purchase approval. Other
                structures can be saved as drafts.
              </p>
              @for (a of structure.activities; track $index; let i = $index) {
                <div class="activity-editor">
                  <span class="activity-number">{{ i + 1 }}</span
                  ><label>Identifier<input [(ngModel)]="a.key" /></label
                  ><label>Activity label<input [(ngModel)]="a.label" /></label
                  ><label
                    >Type<select
                      [(ngModel)]="a.type"
                      (ngModelChange)="
                        a.assignee = ['human_task', 'approval'].includes($event)
                          ? 'department_manager'
                          : null
                      "
                    >
                      @for (
                        t of ["start", "human_task", "approval", "end"];
                        track t
                      ) {
                        <option [value]="t">{{ t }}</option>
                      }
                    </select></label
                  ><button
                    class="icon-btn"
                    [disabled]="i === 0"
                    (click)="move(i, -1)"
                    aria-label="Move up"
                  >
                    ↑</button
                  ><button
                    class="icon-btn"
                    [disabled]="i === structure.activities.length - 1"
                    (click)="move(i, 1)"
                    aria-label="Move down"
                  >
                    ↓</button
                  ><button
                    class="icon-btn danger"
                    (click)="structure.activities.splice(i, 1)"
                    aria-label="Remove activity"
                  >
                    ×
                  </button>
                </div>
              }
              <button class="btn" (click)="addActivity()">
                <app-icon name="plus" />Add activity
              </button>
              <h3>Transitions</h3>
              @for (t of structure.transitions; track $index; let i = $index) {
                <div class="transition-editor">
                  <label
                    >From<select [(ngModel)]="t.source">
                      @for (a of structure.activities; track $index) {
                        <option [value]="a.key">{{ a.key }}</option>
                      }
                    </select></label
                  ><app-icon name="arrow" /><label
                    >To<select [(ngModel)]="t.target">
                      @for (a of structure.activities; track $index) {
                        <option [value]="a.key">{{ a.key }}</option>
                      }
                    </select></label
                  ><button
                    class="icon-btn danger"
                    (click)="structure.transitions.splice(i, 1)"
                    aria-label="Remove transition"
                  >
                    ×
                  </button>
                </div>
              }
              <button
                class="btn"
                (click)="structure.transitions.push({ source: '', target: '' })"
              >
                Add transition
              </button>
            }
          </fieldset>
        </section>
        @if (auth.has("administrator", "designer") && !d.archived) {
          <div class="archive-action">
            <p>
              Archive this definition to prevent new submissions. Existing
              executions are preserved.
            </p>
            <button class="btn danger" [disabled]="busy()" (click)="archive()">
              Archive definition
            </button>
          </div>
        }
      }
    }`,
})
export class DefinitionDetail {
  api = inject(Api);
  auth = inject(Auth);
  route = inject(ActivatedRoute);
  router = inject(Router);
  kind = this.route.snapshot.data["kind"] as string;
  id = this.route.snapshot.paramMap.get("id")!;
  item = signal<any>(null);
  error = signal("");
  message = signal("");
  busy = signal(false);
  history = signal(false);
  versions = signal<any[]>([]);
  fields: any[] = [];
  structure: any = { activities: [], transitions: [] };
  types = [
    "short_text",
    "long_text",
    "integer",
    "decimal",
    "date",
    "boolean",
    "select",
  ];
  trim = (s: string) => s.trim();
  constructor() {
    this.load();
  }
  async load() {
    try {
      const d = await this.api.get("/" + this.kind + "/" + this.id);
      this.item.set(d);
      this.fields = structuredClone(d.schema?.fields ?? []);
      this.structure = structuredClone(
        d.structure ?? { activities: [], transitions: [] },
      );
      if (this.route.snapshot.url.some((x) => x.path === "versions"))
        await this.loadHistory();
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }
  addField() {
    this.fields.push({
      key: "field_" + (this.fields.length + 1),
      label: "New field",
      type: "short_text",
      required: false,
      max_length: 2000,
      options: [],
    });
  }
  addActivity() {
    this.structure.activities.push({
      key: "task_" + this.structure.activities.length,
      type: "human_task",
      label: "Human task",
      assignee: "department_manager",
    });
  }
  move(i: number, by: number) {
    const a = this.structure.activities;
    [a[i], a[i + by]] = [a[i + by], a[i]];
  }
  payload() {
    const d = this.item();
    return this.kind === "forms"
      ? { name: d.name, version: d.version, schema: { fields: this.fields } }
      : {
          name: d.name,
          version: d.version,
          form_version_id: d.form_version_id,
          structure: this.structure,
        };
  }
  async save() {
    this.busy.set(true);
    this.error.set("");
    try {
      this.item.set(
        await this.api.put("/" + this.kind + "/" + this.id, this.payload()),
      );
      this.message.set("Draft saved.");
      return true;
    } catch (e) {
      this.error.set(errorMessage(e));
      return false;
    } finally {
      this.busy.set(false);
    }
  }
  async action(action: string) {
    if (action === "publish" && !(await this.save())) return;
    this.busy.set(true);
    try {
      const d = await this.api.post(
        "/" + this.kind + "/" + this.id + "/" + action,
      );
      this.item.set(d);
      this.message.set(
        action === "publish" ? "Version published." : "Revision created.",
      );
      if (action === "revise") {
        this.id = d.version_id;
        await this.router.navigate(["/", this.kind, this.id]);
        await this.load();
      }
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
  async loadHistory() {
    this.history.set(true);
    try {
      this.versions.set(
        await this.api.get(
          "/" + this.kind + "/" + this.item().id + "/versions",
        ),
      );
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }
  open(id: string) {
    this.id = id;
    this.history.set(false);
    this.load();
  }
  async archive() {
    this.busy.set(true);
    try {
      await this.api.post("/" + this.kind + "/" + this.item().id + "/archive");
      await this.load();
      this.message.set("Definition archived.");
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
}
