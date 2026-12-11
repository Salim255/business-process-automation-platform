import { Component } from "@angular/core";
import { ToastStack } from "./shared/toast";
import { RouterOutlet } from "@angular/router";
@Component({
  selector: "app-root",
  standalone: true,
  imports: [RouterOutlet, ToastStack],
  template: "<router-outlet /><app-toasts />",
})
export class App {}
