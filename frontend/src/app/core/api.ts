import { Injectable, inject, signal } from "@angular/core";
import { HttpClient, HttpInterceptorFn } from "@angular/common/http";
import { Router, CanActivateFn } from "@angular/router";
import { firstValueFrom, catchError, throwError } from "rxjs";
import { Toasts } from "../shared/toast";

export interface Organization {
  id: string;
  name: string;
  member_id: string;
  roles: string[];
}
export interface User {
  id: string;
  name: string;
  email: string;
  organizations: Organization[];
  theme: "light" | "dark";
  email_verified?: boolean;
  rotation_due?: boolean;
}
export interface Row {
  [key: string]: any;
}

@Injectable({ providedIn: "root" })
export class Api {
  private http = inject(HttpClient);
  private toasts = inject(Toasts);
  get<T = any>(path: string) {
    return firstValueFrom(this.http.get<T>("/api/v1" + path));
  }
  async post<T = any>(path: string, body: unknown = {}) {
    const result = await firstValueFrom(
      this.http.post<T>("/api/v1" + path, body),
    );
    if ((result as any)?.message) this.toasts.show((result as any).message);
    return result;
  }
  async delete<T = any>(path: string) {
    const result = await firstValueFrom(this.http.delete<T>("/api/v1" + path));
    if ((result as any)?.message) this.toasts.show((result as any).message);
    return result;
  }
  async put<T = any>(path: string, body: unknown) {
    const result = await firstValueFrom(
      this.http.put<T>("/api/v1" + path, body),
    );
    if ((result as any)?.message) this.toasts.show((result as any).message);
    return result;
  }
}
@Injectable({ providedIn: "root" })
export class Auth {
  api = inject(Api);
  router = inject(Router);
  user = signal<User | null>(null);
  org = signal<Organization | null>(null);
  restored = false;
  async restore() {
    if (!this.restored) {
      try {
        const user = await this.api.get<User>("/auth/me");
        this.accept(user);
        if(user.rotation_due) await this.api.post("/auth/session/rotate");
      } catch {}
      this.restored = true;
    }
    return !!this.user();
  }
  accept(user: User) {
    this.user.set(user);
    this.org.set(
      user.organizations.find((o) => o.id === this.org()?.id) ??
        user.organizations[0] ??
        null,
    );
    document.documentElement.dataset["theme"] = user.theme;
  }
  has(...roles: string[]) {
    return !!this.org()?.roles.some((r) => roles.includes(r));
  }
  async logout() {
    await this.api.post("/auth/logout");
    this.user.set(null);
    this.org.set(null);
    await this.router.navigateByUrl("/login");
  }
}
export const sessionInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(Auth);
  let headers = req.headers;
  if (auth.org()) headers = headers.set("X-Organization-ID", auth.org()!.id);
  const csrf = document.cookie
    .split("; ")
    .find((x) => x.startsWith(req.url.includes("/auth/login/") ? "bpa_challenge_csrf=" : "bpa_csrf="))
    ?.split("=")[1];
  if (csrf && !["GET", "HEAD"].includes(req.method))
    headers = headers.set("X-CSRF-Token", decodeURIComponent(csrf));
  return next(req.clone({ headers, withCredentials: true })).pipe(
    catchError((error) => {
      if (error.status === 401 && !["/auth/login", "/auth/password-reset", "/auth/signup", "/auth/email-verification/confirm"].some(path=>req.url.includes(path))) {
        auth.user.set(null);
        auth.org.set(null);
        void auth.router.navigateByUrl("/login");
      }
      return throwError(() => error);
    }),
  );
};
export const authGuard: CanActivateFn = async () => {
  const auth = inject(Auth);
  return (await auth.restore()) || auth.router.parseUrl("/login");
};
export const permissionGuard: CanActivateFn = (route) => {
  const auth = inject(Auth);
  return auth.has(...route.data["roles"]) || auth.router.parseUrl("/dashboard");
};
export function errorMessage(e: any): string {
  const detail = e?.error?.detail;
  return (
    e?.error?.error?.message ??
    (Array.isArray(detail)
      ? detail.map((x: any) => x.msg).join("; ")
      : "Unable to complete this action. Please retry.")
  );
}
