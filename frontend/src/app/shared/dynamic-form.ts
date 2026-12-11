import { Component, Input, OnChanges } from "@angular/core";
import {
  AbstractControl,
  FormRecord,
  FormControl,
  ReactiveFormsModule,
  Validators,
} from "@angular/forms";
export interface Field {
  key: string;
  label: string;
  type: string;
  required?: boolean;
  minimum?: string | number;
  maximum?: string | number;
  max_length?: number;
  options?: string[];
}
@Component({
  selector: "app-dynamic-form",
  standalone: true,
  imports: [ReactiveFormsModule],
  template: `<div [formGroup]="group" class="form-grid">
    @for (field of fields; track field.key) {
      <label
        >{{ field.label }}
        @if (field.required) {
          <span class="required">*</span>
        }
        @switch (field.type) {
          @case ("long_text") {
            <textarea
              [formControlName]="field.key"
              [attr.maxlength]="field.max_length || 2000"
            ></textarea>
          }
          @case ("select") {
            <select [formControlName]="field.key">
              <option value="">Select an option</option>
              @for (option of field.options; track option) {
                <option [value]="option">{{ option }}</option>
              }
            </select>
          }
          @case ("boolean") {
            <select [formControlName]="field.key">
              <option [ngValue]="null">Select…</option>
              <option [ngValue]="true">Yes</option>
              <option [ngValue]="false">No</option>
            </select>
          }
          @default {
            <input
              [type]="inputType(field.type)"
              [formControlName]="field.key"
              [attr.min]="field.minimum"
              [attr.max]="field.maximum"
              [attr.maxlength]="field.max_length || 2000"
              [attr.step]="
                field.type === 'integer'
                  ? '1'
                  : field.type === 'decimal'
                    ? '0.01'
                    : null
              "
            />
          }
        }
        @if (group.get(field.key)?.invalid && group.get(field.key)?.touched) {
          <small class="field-error"
            >Please enter a valid {{ field.label.toLowerCase() }}.</small
          >
        }
      </label>
    }
  </div>`,
})
export class DynamicForm implements OnChanges {
  @Input() fields: Field[] = [];
  @Input() group = new FormRecord<FormControl<any>>({});
  ngOnChanges() {
    for (const key of Object.keys(this.group.controls))
      this.group.removeControl(key);
    for (const field of this.fields) {
      const validators = [];
      if (field.required) validators.push(Validators.required);
      if (field.type === "integer")
        validators.push((control: AbstractControl) =>
          control.value == null ||
          control.value === "" ||
          Number.isInteger(Number(control.value))
            ? null
            : { integer: true },
        );
      if (field.minimum != null)
        validators.push(Validators.min(Number(field.minimum)));
      if (field.maximum != null)
        validators.push(Validators.max(Number(field.maximum)));
      if (field.max_length)
        validators.push(Validators.maxLength(field.max_length));
      this.group.addControl(field.key, new FormControl(null, validators));
    }
  }
  inputType(t: string) {
    return t === "date"
      ? "date"
      : ["integer", "decimal"].includes(t)
        ? "number"
        : "text";
  }
}
