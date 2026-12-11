import { Component, Input, Output, EventEmitter } from "@angular/core";
import { CommonModule } from "@angular/common";

@Component({
  selector: "app-icon",
  standalone: true,
  template: `<svg
    width="20"
    height="20"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path [attr.d]="paths[name] || paths['grid']" />
  </svg>`,
})
export class Icon {
  @Input() name = "grid";
  paths: Record<string, string> = {
    grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    flow: "M5 4h6v6H5z M13 14h6v6h-6z M8 10v7h5 M11 7h5v7",
    inbox: "M4 4h16v16H4z M4 13h5l2 3h2l2-3h5",
    file: "M6 3h8l4 4v14H6z M14 3v5h5 M9 12h6 M9 16h6",
    users:
      "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M17 4a4 4 0 0 1 0 8 M22 21v-2a4 4 0 0 0-3-3.87",
    building: "M4 21V3h12v18 M16 9h4v12 M8 7h4 M8 11h4 M8 15h4 M2 21h20",
    bell: "M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9 M10 21h4",
    search: "M21 21l-5-5 M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16",
    arrow: "M4 12h16 M14 6l6 6-6 6",
    plus: "M12 5v14 M5 12h14",
    check: "M5 12l4 4L19 6",
    clock: "M12 8v5l3 2 M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20",
    settings:
      "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8 M9 3h6l1 4 4 1 1 6-4 2-1 4H9l-1-4-4-1-1-6 4-2z",
    logout: "M9 4H4v16h5 M9 12h12 M16 7l5 5-5 5",
    sun: "M12 3v2 M12 19v2 M3 12h2 M19 12h2 M5 5l2 2 M17 17l2 2 M5 19l2-2 M17 7l2-2 M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8",
    shield: "M12 2l8 4v6c0 5-8 10-8 10S4 17 4 12V6z M8 12l3 3 5-6",
    menu: "M4 6h16 M4 12h16 M4 18h16",
    eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12 M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
  };
}
@Component({
  selector: "app-status",
  standalone: true,
  template: `<span class="status" [attr.data-status]="value"
    ><span class="status-dot"></span>{{ value.replace("_", " ") }}</span
  >`,
})
export class Status {
  @Input() value = "";
}
@Component({
  selector: "app-empty",
  standalone: true,
  imports: [Icon],
  template: `<div class="empty">
    <span class="empty-icon"><app-icon [name]="icon" /></span>
    <h3>{{ title }}</h3>
    <p>{{ text }}</p>
    <ng-content />
  </div>`,
})
export class Empty {
  @Input() title = "Nothing here yet";
  @Input() text = "Your work will appear here as it moves forward.";
  @Input() icon = "inbox";
}
@Component({
  selector: "app-pagination",
  standalone: true,
  template: `<div class="pagination">
    <span>{{ total }} results · Page {{ page }}</span>
    <div>
      <button
        class="btn small"
        [disabled]="page === 1"
        (click)="change.emit(page - 1)"
      >
        Previous</button
      ><button
        class="btn small"
        [disabled]="page * size >= total"
        (click)="change.emit(page + 1)"
      >
        Next
      </button>
    </div>
  </div>`,
})
export class Pagination {
  @Input() total = 0;
  @Input() page = 1;
  @Input() size = 20;
  @Output() change = new EventEmitter<number>();
}
@Component({
  selector: "app-timeline",
  standalone: true,
  imports: [CommonModule, Icon],
  template: `<ol class="timeline">
    @for (event of events; track event.id) {
      <li>
        <span class="timeline-mark"><app-icon name="check" /></span>
        <div>
          <strong>{{
            event.event_type.replaceAll(".", " ").replaceAll("_", " ")
          }}</strong
          ><time>{{ event.created_at | date: "medium" }}</time>
          @if (event.details?.reason) {
            <p>{{ event.details.reason }}</p>
          }
          <small>Correlation {{ event.correlation_id.slice(0, 8) }}</small>
        </div>
      </li>
    }
  </ol>`,
})
export class Timeline {
  @Input() events: any[] = [];
}
