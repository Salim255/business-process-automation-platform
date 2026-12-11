import { Component, inject, signal } from "@angular/core";
import { CommonModule } from "@angular/common";
import { RouterLink } from "@angular/router";
import { Auth, Api, Row, errorMessage } from "../core/api";
import { Icon, Status, Empty } from "../shared/ui";
@Component({
  standalone: true,
  imports: [CommonModule, RouterLink, Icon, Status, Empty],
  template: `
    <div class="page-heading">
      <div>
        <span class="eyebrow">A CLEAR VIEW OF WHAT'S NEXT</span>
        <h1>Your work, in motion<span class="accent">.</span></h1>
        <p>
          Welcome back, {{ auth.user()?.name?.split(" ")?.[0] }}. Here’s where
          things stand.
        </p>
      </div>
      <a class="btn primary" routerLink="/requests/new"
        ><app-icon name="plus" />New request</a
      >
    </div>
    <div class="overview-meta">
      <span class="scope-label"
        ><app-icon name="building" />{{ auth.org()?.name
        }}<span class="dot-separator">·</span
        >{{ data()?.scope || "workspace" }} overview</span
      ><span>{{ today | date: "EEEE, MMMM d, y" }}</span>
    </div>
    @if (error()) {
      <p role="alert" class="error">
        {{ error() }} <button class="btn" (click)="load()">Retry</button>
      </p>
    }
    @if (loading()) {
      <p class="loading">Loading your workspace…</p>
    }
    @if (data()) {
      <div class="stats-grid">
        @for (stat of stats(); track stat.key) {
          <div class="stat-card">
            <div>
              <span>{{ stat.label }}</span
              ><app-icon [name]="stat.icon" />
            </div>
            <strong>{{ stat.value | number }}</strong
            ><small
              ><span class="mini-dot" [style.background]="stat.color"></span
              >{{ stat.caption }}</small
            >
          </div>
        }
      </div>
      @if (data().scope === "organization") {
        <div class="workspace-facts" aria-label="Organization statistics">
          <span
            ><app-icon name="users" /><strong>{{
              data().counts.active_users
            }}</strong>
            active users</span
          >
          <span
            ><app-icon name="building" /><strong>{{
              data().counts.departments
            }}</strong>
            departments</span
          >
          <span
            ><app-icon name="flow" /><strong>{{
              data().counts.published_workflows
            }}</strong>
            published workflows</span
          >
          <span
            ><app-icon name="clock" /><strong>{{
              data().counts.pending_approvals
            }}</strong>
            pending approvals</span
          >
        </div>
      }
      <div class="dashboard-grid">
        <section class="panel recent-panel">
          <div class="panel-heading">
            <div>
              <h2>Recent requests</h2>
              <p>The latest work moving through your workspace.</p>
            </div>
            <a routerLink="/requests" class="text-link"
              >View all<app-icon name="arrow"
            /></a>
          </div>
          @if (!data().recent.length) {
            <app-empty
              title="Make room for your next idea"
              text="Submit your first purchase request to start a clear, traceable approval process."
              icon="file"
              ><a routerLink="/requests/new" class="btn"
                >Create a request<app-icon name="arrow" /></a
            ></app-empty>
          } @else {
            <div class="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Request</th>
                    <th>Amount</th>
                    <th>Status</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  @for (r of data().recent; track r.id) {
                    <tr>
                      <td>
                        <a
                          [routerLink]="['/requests', r.id]"
                          class="row-title"
                          >{{ r.title }}</a
                        ><small
                          >{{ r.requester_name }} ·
                          {{ r.department_name }}</small
                        >
                      </td>
                      <td class="money">
                        {{ r.amount | currency: r.currency }}
                      </td>
                      <td><app-status [value]="r.status" /></td>
                      <td>
                        <a
                          [routerLink]="['/requests', r.id]"
                          class="icon-btn"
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
        </section>
        <section class="panel workload-panel">
          <div class="panel-heading">
            <div>
              <h2>Approval snapshot</h2>
              <p>Every decision, accounted for.</p>
            </div>
            <app-icon name="flow" />
          </div>
          <div class="donut" [style.background]="donut()">
            <div>
              <strong>{{ total() }}</strong
              ><span>submitted</span>
            </div>
          </div>
          <div class="chart-legend">
            @for (s of breakdown(); track s.key) {
              <div>
                <span><i [style.background]="s.color"></i>{{ s.label }}</span
                ><strong>{{ s.value }}</strong>
              </div>
            }
          </div>
          <a routerLink="/tasks" class="inbox-callout"
            ><span class="preview-icon"><app-icon name="inbox" /></span>
            <div>
              <strong
                >{{ data().counts.pending_tasks }} tasks need your
                attention</strong
              ><small>Open your personal inbox</small>
            </div>
            <app-icon name="arrow"
          /></a>
        </section>
      </div>
      <section class="getting-started">
        <div>
          <span class="eyebrow">FROM REQUEST TO RESOLUTION</span>
          <h2>A good process keeps everyone moving.</h2>
          <p>
            Define what’s needed. Bring in the right people. Follow every
            decision.
          </p>
        </div>
        <div class="steps">
          <a routerLink="/forms"
            ><span>01</span><app-icon name="file" /><strong
              >Capture the details</strong
            ><small>Configurable business forms</small></a
          ><a routerLink="/workflows"
            ><span>02</span><app-icon name="flow" /><strong
              >Give work a direction</strong
            ><small>Clear approval workflows</small></a
          ><a routerLink="/executions"
            ><span>03</span><app-icon name="clock" /><strong
              >See the whole story</strong
            ><small>Persistent execution history</small></a
          >
        </div>
      </section>
    }
  `,
})
export class Dashboard {
  api = inject(Api);
  auth = inject(Auth);
  data = signal<any>(null);
  loading = signal(true);
  error = signal("");
  today = new Date();
  constructor() {
    this.load();
  }
  async load() {
    this.loading.set(true);
    this.error.set("");
    try {
      this.data.set(await this.api.get("/dashboard"));
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.loading.set(false);
    }
  }
  stats() {
    const c = this.data().counts;
    return [
      {
        key: "submitted_requests",
        label: "Submitted requests",
        icon: "file",
        caption: "Across your visible requests",
        color: "#7a8b8b",
      },
      {
        key: "under_review",
        label: "Awaiting approval",
        icon: "clock",
        caption: "Ready for the next decision",
        color: "#d99b42",
      },
      {
        key: "approved",
        label: "Approved requests",
        icon: "check",
        caption: "A clear path forward",
        color: "#398574",
      },
      {
        key: "rejected",
        label: "Rejected requests",
        icon: "shield",
        caption: "Decisions with a reason",
        color: "#b77e76",
      },
    ].map((s) => ({ ...s, value: c[s.key] ?? 0 }));
  }
  breakdown() {
    const c = this.data().counts;
    return [
      { key: "under_review", label: "Under review", color: "#d3aa66" },
      { key: "approved", label: "Approved", color: "#4c8072" },
      { key: "rejected", label: "Rejected", color: "#bb8b82" },
      ...(c.cancelled_submitted
        ? [{ key: "cancelled_submitted", label: "Cancelled", color: "#a1aaa5" }]
        : []),
    ].map((s) => ({ ...s, value: c[s.key] ?? 0 }));
  }
  total() {
    return this.data().counts.submitted_requests;
  }
  donut() {
    const b = this.breakdown();
    const total = b.reduce((s, x) => s + x.value, 0);
    if (!total) return "conic-gradient(var(--line) 0% 100%)";
    let x = 0;
    return (
      "conic-gradient(" +
      b
        .map((s) => {
          const start = x;
          x += (s.value / total) * 100;
          return s.color + " " + start + "% " + x + "%";
        })
        .join(",") +
      ")"
    );
  }
}
