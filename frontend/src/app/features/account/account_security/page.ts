import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { Api, Auth, errorMessage } from '../../../core/api';
import { Reauthenticate } from './reauthenticate';
import { MfaSettings } from '../../authentication/auth_mfa/settings';
@Component({standalone:true,imports:[RouterLink,FormsModule,CommonModule,Reauthenticate,MfaSettings],template:`<div class="page-heading"><div><span class="eyebrow">SECURITY THAT STAYS WITH YOU</span><h1>Account security<span class="accent">.</span></h1><p>Manage authentication factors, verification, and recent account activity.</p></div><div class="button-group"><a class="btn" routerLink="/settings/sessions">Active sessions</a><a class="btn" routerLink="/settings/password">Change password</a></div></div><app-reauthenticate/><app-mfa-settings/>@if(error()){<p role="alert" class="error">{{error()}}</p>}<section class="panel form-panel account-section"><h2>Email verification</h2><p class="muted">{{auth.user()?.email}} · {{auth.user()?.email_verified?'Verified':'Not yet verified'}}</p><div class="button-group"><button class="btn" (click)="verify()">Request verification</button><a class="text-link" routerLink="/verify-email">Enter verification token →</a></div></section>@if(auth.has('administrator')){<section class="panel form-panel account-section"><h2>Organization security policy</h2><label class="checkbox-label"><input type="checkbox" [(ngModel)]="required">Require MFA for privileged roles</label><p class="muted">Administrators, designers, managers, and finance reviewers must then complete MFA. Enroll your own MFA before enabling this policy.</p><button class="btn" (click)="savePolicy()">Save security policy</button></section>}<section class="panel form-panel account-section"><div class="panel-heading"><h2>Recent authentication activity</h2><button class="btn" (click)="loadEvents()">Refresh</button></div>@for(e of events();track e.id){<div class="session-row"><strong>{{e.event_type}}</strong><time>{{e.created_at|date:'medium'}}</time></div>}</section>`})
export class AccountSecurity {
 api=inject(Api);auth=inject(Auth);events=signal<any[]>([]);error=signal('');required=false;constructor(){this.loadEvents();if(this.auth.has('administrator'))this.loadPolicy();}
 async loadEvents(){try{this.events.set(await this.api.get('/auth/audit'));}catch(e){this.error.set(errorMessage(e));}}
 async loadPolicy(){try{this.required=(await this.api.get('/auth/security/policy')).require_privileged_mfa;}catch(e){this.error.set(errorMessage(e));}}
 async savePolicy(){try{await this.api.put('/auth/security/policy',{require_privileged_mfa:this.required});this.error.set('');}catch(e){this.error.set(errorMessage(e));}}
 async verify(){try{await this.api.post('/auth/email-verification/request');this.error.set('');}catch(e){this.error.set(errorMessage(e));}}
}
