import { Component, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { Api, errorMessage } from '../../../core/api';
@Component({selector:'app-reauthenticate',standalone:true,imports:[ReactiveFormsModule],template:`<section class="panel form-panel"><h2>Confirm your identity</h2><p class="muted">Sensitive changes require authentication within the last ten minutes. If MFA is enabled, include a fresh authenticator or recovery code.</p>@if(error()){<p class="error" role="alert">{{error()}}</p>}@if(message()){<p class="success" role="status">{{message()}}</p>}<form [formGroup]="form" (ngSubmit)="submit()"><div class="form-grid"><label>Current password<input type="password" autocomplete="current-password" formControlName="password"></label><label>Authenticator or recovery code (if enabled)<input formControlName="code" autocomplete="one-time-code"></label></div><button class="btn" [disabled]="busy()||form.invalid">Confirm identity</button></form></section>`})
export class Reauthenticate {
 api=inject(Api);fb=inject(FormBuilder);error=signal('');message=signal('');busy=signal(false);form=this.fb.nonNullable.group({password:['',Validators.required],code:['']});
 async submit(){this.busy.set(true);try{const r=await this.api.post('/auth/reauthenticate',this.form.getRawValue());this.message.set(r.message);this.error.set('');this.form.reset();}catch(e){this.error.set(errorMessage(e));}finally{this.busy.set(false);}}
}
