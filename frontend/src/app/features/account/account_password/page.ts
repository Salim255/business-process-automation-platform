import { Component, inject, signal } from '@angular/core';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { Auth, Api, errorMessage } from '../../../core/api';
import { Reauthenticate } from '../account_security/reauthenticate';
@Component({standalone:true,imports:[ReactiveFormsModule,RouterLink,Reauthenticate],template:`<div class="page-heading"><div><h1>Change password<span class="accent">.</span></h1><p>Use a long, unique password. Changing it revokes all sessions.</p></div><a class="btn" routerLink="/settings/security">Account security</a></div><app-reauthenticate/><section class="panel form-panel account-section"><form [formGroup]="form" (ngSubmit)="submit()"><label>Current password<input type="password" formControlName="old_password" autocomplete="current-password"></label><label>New password (15–256 characters)<input type="password" formControlName="new_password" autocomplete="new-password" minlength="15" maxlength="256"></label>@if(error()){<p class="error" role="alert">{{error()}}</p>}<button class="btn primary" [disabled]="busy()||form.invalid">Change password</button></form></section>`})
export class AccountPassword {
 api=inject(Api);auth=inject(Auth);fb=inject(FormBuilder);busy=signal(false);error=signal('');form=this.fb.nonNullable.group({old_password:['',Validators.required],new_password:['',[Validators.required,Validators.minLength(15),Validators.maxLength(256)]]});
 async submit(){this.busy.set(true);try{await this.api.post('/auth/password',this.form.getRawValue());this.auth.user.set(null);await this.auth.router.navigateByUrl('/login');}catch(e){this.error.set(errorMessage(e));}finally{this.busy.set(false);}}
}
