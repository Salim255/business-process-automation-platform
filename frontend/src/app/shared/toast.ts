import { Component, Injectable, inject, signal } from "@angular/core";

@Injectable({ providedIn: "root" })
export class Toasts {
  messages = signal<{ id: number; text: string }[]>([]);
  private nextId = 0;
  show(text: string) {
    const id = ++this.nextId;
    this.messages.update((items) => [...items, { id, text }]);
    setTimeout(() => this.dismiss(id), 4500);
  }
  dismiss(id: number) {
    this.messages.update((items) => items.filter((item) => item.id !== id));
  }
}
@Component({
  selector: "app-toasts",
  standalone: true,
  template: `<div class="toast-stack" aria-live="polite">
    @for (message of toasts.messages(); track message.id) {
      <div class="toast">
        <span>{{ message.text }}</span
        ><button
          class="icon-btn"
          (click)="toasts.dismiss(message.id)"
          aria-label="Dismiss notification"
        >
          ×
        </button>
      </div>
    }
  </div>`,
})
export class ToastStack {
  toasts = inject(Toasts);
}
