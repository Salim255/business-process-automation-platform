import { Component, inject, signal } from "@angular/core";
import { CommonModule } from "@angular/common";
import {
  FormsModule,
  ReactiveFormsModule,
  FormBuilder,
  FormRecord,
  FormControl,
  Validators,
} from "@angular/forms";
import { RouterLink, ActivatedRoute, Router } from "@angular/router";
import { Api, Auth, errorMessage } from "../core/api";
import { Icon, Status, Empty, Pagination, Timeline } from "../shared/ui";
import { DynamicForm, Field } from "../shared/dynamic-form";

@Component({
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterLink,
    Icon,
    Status,
    Empty,
    Pagination,
  ],
  template: `<div class="page-heading">
      <div>
        <span class="eyebrow">FROM IDEA TO APPROVAL</span>
        <h1>Requests<span class="accent">.</span></h1>
        <p>A clear home for the things your team needs.</p>
      </div>
      <a routerLink="/requests/new" class="btn primary"
        ><app-icon name="plus" />New request</a
      >
    </div>
    <section class="panel">
      <div class="toolbar">
        <div class="search-input">
          <app-icon name="search" /><input
            aria-label="Search requests"
            placeholder="Search requests…"
            [(ngModel)]="q"
            (keyup.enter)="load(1)"
          />
        </div>
        <select
          aria-label="Filter by status"
          [(ngModel)]="status"
          (change)="load(1)"
        >
          <option value="">All statuses</option>
          @for (
            s of ["draft", "under_review", "approved", "rejected", "cancelled"];
            track s
          ) {
            <option [value]="s">{{ s.replace("_", " ") }}</option>
          }</select
        ><button class="btn" (click)="load(1)">Search</button>
      </div>
      @if (error()) {
        <p role="alert" class="error">{{ error() }}</p>
      }
      @if (loading()) {
        <p class="loading">Loading requests…</p>
      } @else if (!items().length) {
        <app-empty
          title="No requests found"
          text="Create a request or adjust your filters."
        />
      } @else {
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Request / requester</th>
                <th>Department</th>
                <th>Amount</th>
                <th>Status</th>
                <th>Created</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              @for (r of items(); track r.id) {
                <tr>
                  <td>
                    <a class="row-title" [routerLink]="['/requests', r.id]">{{
                      r.title
                    }}</a
                    ><small>{{ r.requester_name }}</small>
                  </td>
                  <td>{{ r.department_name }}</td>
                  <td class="money">{{ r.amount | currency: r.currency }}</td>
                  <td><app-status [value]="r.status" /></td>
                  <td>{{ r.created_at | date: "MMM d, y" }}</td>
                  <td>
                    <a
                      class="icon-btn"
                      [routerLink]="['/requests', r.id]"
                      aria-label="Open request"
                      ><app-icon name="arrow"
                    /></a>
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      }
      <app-pagination [page]="page" [total]="total()" (change)="load($event)" />
    </section>`,
})
export class Requests {
  api = inject(Api);
  items = signal<any[]>([]);
  total = signal(0);
  loading = signal(true);
  error = signal("");
  q = "";
  status = "";
  page = 1;
  constructor() {
    this.load();
  }
  async load(page = 1) {
    this.page = page;
    this.loading.set(true);
    try {
      const r = await this.api.get(
        "/requests?page=" +
          page +
          "&q=" +
          encodeURIComponent(this.q) +
          "&status=" +
          this.status,
      );
      this.items.set(r.items);
      this.total.set(r.total);
      this.error.set("");
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.loading.set(false);
    }
  }
}
@Component({
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink, Icon, DynamicForm],
  template: `<a class="back-link" routerLink="/requests">← All requests</a>
    <div class="page-heading">
      <div>
        <span class="eyebrow">LET'S GET THE DETAILS RIGHT</span>
        <h1>
          {{ draftId ? "Edit draft" : "New purchase request"
          }}<span class="accent">.</span>
        </h1>
        <p>Tell your manager what you need, and why it matters.</p>
      </div>
    </div>
    @if (error()) {
      <p class="error" role="alert">{{ error() }}</p>
    }
    <form [formGroup]="form" (ngSubmit)="save(true)" class="request-editor">
      <section class="panel form-panel">
        <h2>The essentials</h2>
        <p class="muted">A descriptive title makes the next decision easier.</p>
        <div class="form-grid">
          <label class="full"
            >Request title<input
              formControlName="title"
              placeholder="e.g. Laptop for engineering work"
              maxlength="200" /></label
          ><label
            >Department<select formControlName="department_id">
              <option value="">Select your department</option>
              @for (d of departments(); track d.id) {
                <option [value]="d.id">{{ d.name }}</option>
              }
            </select></label
          ><label
            >Approval workflow<select
              formControlName="workflow_version_id"
              (change)="selectWorkflow()"
            >
              <option value="">Select a published workflow</option>
              @for (w of workflows(); track w.version_id) {
                <option [value]="w.version_id">
                  {{ w.name }} · v{{ w.number }}
                </option>
              }
            </select></label
          ><label
            >Requested amount<input
              type="number"
              step="0.01"
              min="0.01"
              formControlName="amount"
              placeholder="1200.00" /></label
          ><label
            >Currency<select formControlName="currency">
              <option>EUR</option>
              <option>USD</option>
              <option>GBP</option>
              <option>CHF</option>
            </select></label
          ><label class="full"
            >Description<textarea
              formControlName="description"
              placeholder="What are you requesting?"
            ></textarea></label
          ><label class="full"
            >Business justification<textarea
              formControlName="justification"
              placeholder="How will this help your work?"
            ></textarea>
          </label>
        </div>
        @if (fields().length) {
          <hr />
          <h2>Additional information</h2>
          <app-dynamic-form [fields]="fields()" [group]="dynamic" />
        }
        <div class="form-actions">
          <button
            class="btn"
            type="button"
            [disabled]="busy()"
            (click)="save(false)"
          >
            Save draft</button
          ><button
            class="btn primary"
            [disabled]="busy() || form.invalid || dynamic.invalid"
          >
            {{ busy() ? "Saving…" : "Submit for approval"
            }}<app-icon name="arrow" />
          </button>
        </div>
      </section>
      <aside class="panel request-guide">
        <span class="preview-icon"><app-icon name="flow" /></span>
        <h3>What happens next?</h3>
        <ol>
          <li>Your request is validated and saved.</li>
          <li>Your department manager receives an approval task.</li>
          <li>You’re notified when a decision is made.</li>
        </ol>
        <p>Every step is recorded in your request’s timeline.</p>
        <div class="info-note">
          No purchases or payments are made through Flowline.
        </div>
      </aside>
    </form>`,
})
export class NewRequest {
  api = inject(Api);
  auth = inject(Auth);
  router = inject(Router);
  route = inject(ActivatedRoute);
  draftVersion = 1;
  fb = inject(FormBuilder);
  departments = signal<any[]>([]);
  workflows = signal<any[]>([]);
  fields = signal<Field[]>([]);
  error = signal("");
  busy = signal(false);
  draftId: string | null = null;
  dynamic = new FormRecord<FormControl<any>>({});
  form = this.fb.nonNullable.group({
    title: ["", [Validators.required, Validators.maxLength(200)]],
    department_id: ["", Validators.required],
    workflow_version_id: ["", Validators.required],
    amount: ["", [Validators.required, Validators.min(0.01)]],
    currency: ["EUR", Validators.required],
    description: ["", Validators.required],
    justification: ["", Validators.required],
  });
  constructor() {
    this.draftId = this.route.snapshot.paramMap.get("id");
    this.init();
  }
  async init() {
    try {
      const [d, w] = await Promise.all([
        this.api.get<any[]>("/departments"),
        this.api.get<any[]>("/workflows"),
      ]);
      this.departments.set(
        d.filter((x) => x.members.includes(this.auth.org()?.member_id)),
      );
      this.workflows.set(
        w.filter(
          (x) => x.status === "published" && x.executable && !x.archived,
        ),
      );
      if (this.draftId) {
        const r = await this.api.get("/requests/" + this.draftId);
        this.form.patchValue(r);
        this.draftVersion = r.version;
        await this.selectWorkflow();
        setTimeout(() => this.dynamic.patchValue(r.form_values), 0);
      }
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }
  async selectWorkflow() {
    try {
      const w = this.workflows().find(
        (x) => x.version_id === this.form.controls.workflow_version_id.value,
      );
      const f = w ? await this.api.get("/forms/" + w.form_version_id) : null;
      this.fields.set(f?.schema.fields ?? []);
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }
  async save(submit: boolean) {
    this.form.markAllAsTouched();
    this.dynamic.markAllAsTouched();
    if (this.form.invalid || (submit && this.dynamic.invalid)) return;
    this.busy.set(true);
    this.error.set("");
    try {
      let r: any;
      if (this.draftId) {
        r = await this.api.put("/requests/" + this.draftId, {
          ...this.form.getRawValue(),
          form_values: this.dynamic.getRawValue(),
          version: this.draftVersion,
        });
        this.draftVersion = r.version;
      } else {
        r = await this.api.post("/requests", {
          ...this.form.getRawValue(),
          form_values: this.dynamic.getRawValue(),
        });
        this.draftId = r.id;
      }
      if (submit) await this.api.post("/requests/" + r.id + "/submit");
      await this.router.navigate(["/requests", r.id]);
    } catch (e) {
      this.error.set(errorMessage(e));
      if (this.draftId)
        await this.router.navigate(["/requests", this.draftId], {
          state: { error: this.error() },
        });
    } finally {
      this.busy.set(false);
    }
  }
}
@Component({
  standalone: true,
  imports: [CommonModule, RouterLink, Icon, Status, Timeline],
  template: `<a class="back-link" routerLink="/requests">← All requests</a>
    @if (error()) {
      <p role="alert" class="error">{{ error() }}</p>
    }
    @if (request(); as r) {
      <div class="page-heading">
        <div>
          <span class="eyebrow">PURCHASE REQUEST / {{ r.id.slice(0, 8) }}</span>
          <h1>{{ r.title }}</h1>
          <p>Requested by {{ r.requester_name }} · {{ r.department_name }}</p>
        </div>
        <app-status [value]="r.status" />
      </div>
      <div class="detail-grid">
        <section class="panel form-panel">
          <div class="detail-amount">{{ r.amount | currency: r.currency }}</div>
          <h3>Description</h3>
          <p class="preserve">{{ r.description }}</p>
          <h3>Business justification</h3>
          <p class="preserve">{{ r.justification }}</p>
          @if (Object.keys(r.form_values).length) {
            <h3>Form response</h3>
            <dl class="details-list">
              @for (pair of r.form_values | keyvalue; track pair.key) {
                <dt>{{ pair.key }}</dt>
                <dd>{{ pair.value }}</dd>
              }
            </dl>
          }
          <dl class="details-list">
            <dt>Created</dt>
            <dd>{{ r.created_at | date: "medium" }}</dd>
            <dt>Submitted</dt>
            <dd>
              {{
                r.submitted_at
                  ? (r.submitted_at | date: "medium")
                  : "Not submitted"
              }}
            </dd>
          </dl>
          @if (
            r.requester_id === auth.org()?.member_id &&
            ["draft", "under_review"].includes(r.status)
          ) {
            <div class="form-actions">
              @if (r.status === "draft") {
                <a class="btn" [routerLink]="['/requests', r.id, 'edit']"
                  >Edit draft</a
                ><button
                  class="btn primary"
                  [disabled]="busy()"
                  (click)="action('submit')"
                >
                  Submit for approval
                </button>
              }
              <button
                class="btn danger"
                [disabled]="busy()"
                (click)="action('cancel')"
              >
                Cancel request
              </button>
            </div>
          }
          @for (t of r.tasks; track t.id) {
            <div class="task-summary">
              <app-icon name="users" />
              <div>
                <strong>{{ t.assigned_to }}</strong
                ><small
                  >{{ t.status }} · Assigned
                  {{ t.assigned_at | date: "medium" }}</small
                >
                @if (t.decision) {
                  <p>{{ t.decision.outcome }} {{ t.decision.reason }}</p>
                }
              </div>
              <a [routerLink]="['/tasks', t.id]" class="text-link"
                >Task details →</a
              >
            </div>
          }
        </section>
        <section class="panel form-panel">
          <h2>Execution timeline</h2>
          <p class="muted">The persisted history of this request.</p>
          @if (execution()) {
            <app-status [value]="execution().status" /><app-timeline
              [events]="execution().events"
            />
          } @else {
            <p class="muted">
              Your timeline starts when you submit this request.
            </p>
          }
        </section>
      </div>
    } @else if (!error()) {
      <p class="loading">Loading request…</p>
    }`,
})
export class RequestDetail {
  api = inject(Api);
  auth = inject(Auth);
  route = inject(ActivatedRoute);
  router = inject(Router);
  request = signal<any>(null);
  execution = signal<any>(null);
  error = signal("");
  busy = signal(false);
  Object = Object;
  id = this.route.snapshot.paramMap.get("id")!;
  constructor() {
    this.error.set(
      this.router.getCurrentNavigation()?.extras.state?.["error"] ?? "",
    );
    this.load();
  }
  async load() {
    try {
      const r = await this.api.get("/requests/" + this.id);
      this.request.set(r);
      if (r.instance_id)
        this.execution.set(await this.api.get("/executions/" + r.instance_id));
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }
  async action(action: string) {
    this.busy.set(true);
    try {
      await this.api.post("/requests/" + this.id + "/" + action);
      this.error.set("");
      await this.load();
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
}
