import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { Auth, Api, errorMessage } from '../../../core/api';
import { Reauthenticate } from '../account_security/reauthenticate';
@Component({selector:'app-account-sessions',standalone:true,imports:[CommonModule,RouterLink,Reauthenticate],template:`<div class="page-heading"><div><span class="eyebrow">CONTROL YOUR ACCESS</span><h1>Active sessions<span class="accent">.</span></h1><p>Limited browser metadata helps you recognize sessions; it is not an authentication factor.</p></div><a class="btn" routerLink="/settings/security">Account security</a></div><app-reauthenticate/>@if(error()){<p class="error" role="alert">{{error()}}</p>}<section class="panel form-panel account-section"><div class="panel-heading"><h2>Your active sessions</h2><button class="btn" (click)="load()">Refresh</button></div>@for(s of sessions();track s.id){<div class="session-row"><div><strong>{{s.device_label}} {{s.current?'· This session':''}}</strong><small>Last active {{s.last_seen_at|date:'medium'}} · Expires {{s.expires_at|date:'medium'}}</small><small>{{s.mfa_verified?'MFA verified':'Password authenticated'}}</small></div><button class="btn danger" [disabled]="busy()" (click)="revoke(s)">Revoke</button></div>}<div class="form-actions"><button class="btn" [disabled]="busy()" (click)="rotate()">Renew current session token</button><button class="btn danger" [disabled]="busy()" (click)="all()">Revoke all sessions</button></div></section>`})
export class AccountSessions {
 api=inject(Api);auth=inject(Auth);sessions=signal<any[]>([]);error=signal('');busy=signal(false);constructor(){this.load();}
 async load(){try{this.sessions.set(await this.api.get('/auth/sessions'));}catch(e){this.error.set(errorMessage(e));}}
 async revoke(s:any){await this.run(async()=>{await this.api.delete('/auth/sessions/'+s.id);if(s.current){this.auth.user.set(null);await this.auth.router.navigateByUrl('/login');}else await this.load();});}
 async all(){await this.run(async()=>{await this.api.post('/auth/logout/all');this.auth.user.set(null);await this.auth.router.navigateByUrl('/login');});}
 async rotate(){await this.run(async()=>{await this.api.post('/auth/session/rotate');await this.load();});}
 async run(fn:()=>Promise<void>){this.busy.set(true);this.error.set('');try{await fn();}catch(e){this.error.set(errorMessage(e));}finally{this.busy.set(false);}}
}
