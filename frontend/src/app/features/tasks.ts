import { Component, inject, signal } from "@angular/core";
import { CommonModule } from "@angular/common";
import { FormsModule } from "@angular/forms";
import { RouterLink, ActivatedRoute } from "@angular/router";
import { Api, errorMessage } from "../core/api";
import { Icon, Status, Empty, Pagination, Timeline } from "../shared/ui";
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
        <span class="eyebrow">THE NEXT STEP STARTS WITH YOU</span>
        <h1>My inbox<span class="accent">.</span></h1>
        <p>Your assigned tasks, ready for a thoughtful decision.</p>
      </div>
    </div>
    <section class="panel">
      <div class="toolbar">
        <div class="tabs">
          <button
            [class.active]="status === 'pending'"
            (click)="status = 'pending'; load(1)"
          >
            Pending</button
          ><button
            [class.active]="status === 'completed'"
            (click)="status = 'completed'; load(1)"
          >
            Completed</button
          ><button
            [class.active]="status === ''"
            (click)="status = ''; load(1)"
          >
            All tasks
          </button>
        </div>
        <div class="search-input">
          <app-icon name="search" /><input
            aria-label="Search tasks"
            placeholder="Search tasks…"
            [(ngModel)]="q"
            (keyup.enter)="load(1)"
          />
        </div>
      </div>
      @if (error()) {
        <p role="alert" class="error">{{ error() }}</p>
      }
      @if (loading()) {
        <p class="loading">Loading your tasks…</p>
      } @else if (!items().length) {
        <app-empty
          title="You're all caught up"
          text="Tasks assigned to you will appear here."
          icon="check"
        />
      } @else {
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Approval task</th>
                <th>Assigned</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              @for (t of items(); track t.id) {
                <tr>
                  <td>
                    <a class="row-title" [routerLink]="['/tasks', t.id]">{{
                      t.title
                    }}</a
                    ><small>Manager approval</small>
                  </td>
                  <td>{{ t.assigned_at | date: "medium" }}</td>
                  <td><app-status [value]="t.status" /></td>
                  <td>
                    <a class="btn small" [routerLink]="['/tasks', t.id]"
                      >Review<app-icon name="arrow"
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
export class Tasks {
  api = inject(Api);
  items = signal<any[]>([]);
  total = signal(0);
  error = signal("");
  loading = signal(true);
  status = "pending";
  q = "";
  page = 1;
  constructor() {
    this.load();
  }
  async load(page = 1) {
    this.page = page;
    this.loading.set(true);
    try {
      const r = await this.api.get(
        "/tasks?page=" +
          page +
          "&status=" +
          this.status +
          "&q=" +
          encodeURIComponent(this.q),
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
  imports: [CommonModule, FormsModule, RouterLink, Icon, Status, Timeline],
  template: `<a class="back-link" routerLink="/tasks">← My inbox</a>
    @if (error()) {
      <p class="error" role="alert">{{ error() }}</p>
    }
    @if (task(); as t) {
      <div class="page-heading">
        <div>
          <span class="eyebrow">MANAGER APPROVAL</span>
          <h1>{{ t.title }}</h1>
          <p>
            Assigned to {{ t.assigned_to }} ·
            {{ t.assigned_at | date: "medium" }}
          </p>
        </div>
        <app-status [value]="t.status" />
      </div>
      <div class="detail-grid">
        <section class="panel form-panel">
          @if (request(); as r) {
            <div class="detail-amount">
              {{ r.amount | currency: r.currency }}
            </div>
            <p class="muted">
              {{ r.requester_name }} · {{ r.department_name }}
            </p>
            <h3>Description</h3>
            <p>{{ r.description }}</p>
            <h3>Business justification</h3>
            <p>{{ r.justification }}</p>
            <a class="text-link" [routerLink]="['/requests', r.id]"
              >View full request<app-icon name="arrow"
            /></a>
          }
          @if (t.status === "pending") {
            <hr />
            <h2>Your decision</h2>
            <label
              >Decision note <span class="muted">(required for rejection)</span
              ><textarea
                [(ngModel)]="reason"
                maxlength="2000"
                placeholder="Add context to your decision…"
              ></textarea>
            </label>
            <div class="form-actions">
              <button
                class="btn danger"
                [disabled]="busy() || !reason.trim()"
                (click)="decide('rejected')"
              >
                Reject request</button
              ><button
                class="btn primary"
                [disabled]="busy()"
                (click)="decide('approved')"
              >
                <app-icon name="check" />Approve request
              </button>
            </div>
          } @else if (t.decision) {
            <div class="success">
              <strong>Request {{ t.decision.outcome }}</strong>
              <p>{{ t.decision.reason }}</p>
              <small>{{ t.completed_at | date: "medium" }}</small>
            </div>
          }
        </section>
        <section class="panel form-panel">
          <h2>Execution history</h2>
          <app-timeline [events]="events()" />
        </section>
      </div>
    } @else if (!error()) {
      <p class="loading">Loading task…</p>
    }`,
})
export class TaskDetail {
  api = inject(Api);
  route = inject(ActivatedRoute);
  id = this.route.snapshot.paramMap.get("id")!;
  task = signal<any>(null);
  request = signal<any>(null);
  events = signal<any[]>([]);
  error = signal("");
  busy = signal(false);
  reason = "";
  constructor() {
    this.load();
  }
  async load() {
    try {
      const t = await this.api.get("/tasks/" + this.id);
      this.task.set(t);
      const [r, e] = await Promise.all([
        this.api.get("/requests/" + t.request_id),
        this.api.get("/executions/" + t.instance_id),
      ]);
      this.request.set(r);
      this.events.set(e.events);
    } catch (e) {
      this.error.set(errorMessage(e));
    }
  }
  async decide(outcome: string) {
    this.busy.set(true);
    try {
      await this.api.post("/tasks/" + this.id + "/decisions", {
        outcome,
        reason: this.reason,
      });
      this.error.set("");
      await this.load();
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
}
