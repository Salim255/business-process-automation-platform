import { Component, inject, signal } from "@angular/core";
import { RouterLink } from "@angular/router";
import { FormBuilder, ReactiveFormsModule, Validators } from "@angular/forms";
import { Auth, Api, User, errorMessage } from "../core/api";
import { Icon } from "../shared/ui";
@Component({
  standalone: true,
  imports: [ReactiveFormsModule, Icon, RouterLink],
  template: ` <div class="login-page">
    <section class="login-story">
      <a class="brand" href="/"
        ><span class="brand-symbol"><app-icon name="flow" /></span>flowline<span
          class="brand-period"
          >.</span
        ></a
      >
      <div class="story-content">
        <span class="eyebrow">A LITTLE STRUCTURE. A LOT OF POSSIBILITY.</span>
        <h1>Great work.<br />In <em>motion.</em></h1>
        <p>
          Bring your people, processes, and decisions together. Give every next
          step a clear way forward.
        </p>
        <div class="process-preview">
          <div>
            <span class="preview-icon"><app-icon name="file" /></span
            ><span
              >Request submitted<small>Every idea starts somewhere</small></span
            ><i class="preview-check">✓</i>
          </div>
          <span class="connector"></span>
          <div>
            <span class="preview-icon active"><app-icon name="users" /></span
            ><span
              >Manager approval<small
                >The right person. The right moment.</small
              ></span
            ><i class="live-dot"></i>
          </div>
          <span class="connector"></span>
          <div class="muted">
            <span class="preview-icon"><app-icon name="check" /></span
            ><span>Moving forward<small>Clarity at every step</small></span>
          </div>
        </div>
      </div>
      <footer>
        <span>Built for the way teams work.</span
        ><span>V0.1 / LOCAL WORKSPACE</span>
      </footer>
    </section>
    <section class="login-form-area">
      <button
        class="icon-btn theme-toggle"
        (click)="theme()"
        aria-label="Toggle color theme"
      >
        <app-icon name="sun" />
      </button>
      <div class="login-form">
        <span class="eyebrow">YOUR WORKSPACE, CONNECTED</span>
        <h2>Welcome back.</h2>
        <p class="muted">Sign in to pick up where you left off.</p>
        <form [formGroup]="form" (ngSubmit)="submit()">
          <label
            >Email address<input
              type="email"
              formControlName="email"
              autocomplete="username"
              placeholder="you@company.com" /></label
          ><label
            >Password
            <div class="password-input">
              <input
                [type]="visible() ? 'text' : 'password'"
                formControlName="password"
                autocomplete="current-password"
                placeholder="Enter your password"
              /><button
                type="button"
                class="icon-btn"
                (click)="visible.set(!visible())"
                [attr.aria-label]="
                  visible() ? 'Hide password' : 'Show password'
                "
              >
                <app-icon name="eye" />
              </button></div
          ></label>
          <div class="remember">
            <label
              ><input type="checkbox" formControlName="remember" /> Keep me
              signed in</label
            ><span>Local & secure</span>
          </div>
          @if (error()) {
            <p role="alert" class="error">{{ error() }}</p>
          }
          <button
            class="btn primary login-submit"
            [disabled]="busy() || form.invalid"
          >
            {{ busy() ? "Signing in…" : "Sign in to workspace"
            }}<app-icon name="arrow" />
          </button>
        </form>
        <p class="login-recovery"><a routerLink="/password-recovery" class="text-link">Forgot your password?</a><a routerLink="/invitation" class="text-link">Have an invitation?</a></p>
        <div class="login-help">
          <app-icon name="shield" />
          <p>
            Your workspace is managed by your organization.<br />Need access?
            Contact your administrator.
          </p>
        </div>
      </div>
      <div class="login-bottom">
        Thoughtful processes. Better outcomes.<span>© {{ year }} Flowline</span>
      </div>
    </section>
  </div>`,
})
export class Login {
  auth = inject(Auth);
  api = inject(Api);
  fb = inject(FormBuilder);
  visible = signal(false);
  busy = signal(false);
  error = signal("");
  year = new Date().getFullYear();
  form = this.fb.nonNullable.group({
    email: ["", [Validators.required, Validators.email]],
    password: ["", Validators.required],
    remember: [false],
  });
  theme() {
    document.documentElement.dataset["theme"] =
      document.documentElement.dataset["theme"] === "dark" ? "light" : "dark";
  }
  async submit() {
    if (this.form.invalid) return;
    this.busy.set(true);
    this.error.set("");
    try {
      const result = await this.api.post<User & {challenge_required?:boolean; enrollment_required?:boolean}>("/auth/login", this.form.getRawValue());
      if(result.challenge_required){this.auth.user.set(null);this.auth.org.set(null);await this.auth.router.navigateByUrl(result.enrollment_required?'/login/enrollment':'/login/challenge');return;}
      this.auth.accept(result);
      this.auth.restored = true;
      await this.auth.router.navigateByUrl("/dashboard");
    } catch (e) {
      this.error.set(errorMessage(e));
    } finally {
      this.busy.set(false);
    }
  }
}
