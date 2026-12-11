import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Api, Auth, errorMessage } from '../../../core/api';
import { RecoveryDisplay } from '../auth_recovery/codes';
@Component({selector:'app-mfa-settings',standalone:true,imports:[FormsModule,RecoveryDisplay],template:`<section class="panel form-panel account-section"><h2>Multi-factor authentication</h2><p class="muted">Use an offline TOTP authenticator. {{status()?.required?'Your organization requires MFA for your role.':''}}</p>@if(error()){<p role="alert" class="error">{{error()}}</p>}@if(status()?.enabled){<p class="success">MFA is enabled. {{status().recovery_codes_remaining}} recovery codes remain.</p><div class="button-group"><button class="btn" [disabled]="busy()" (click)="regenerate()">Regenerate recovery codes</button><button class="btn danger" [disabled]="busy()||status()?.required" (click)="disable()">Disable MFA</button></div>}@else{<button class="btn primary" [disabled]="busy()" (click)="begin()">Begin MFA enrollment</button>}@if(setup();as s){<div class="mfa-setup"><label>Authenticator setup key<input readonly [value]="s.secret" autocomplete="off"></label><details><summary>Provisioning URI</summary><p class="secret-text">{{s.provisioning_uri}}</p></details><form (ngSubmit)="confirm()"><label>Authenticator code<input required [(ngModel)]="code" name="code" autocomplete="one-time-code" maxlength="6"></label><button class="btn primary" [disabled]="busy()||code.length!==6">Confirm MFA enrollment</button></form></div>}<app-recovery-display [codes]="codes()"/></section>`})
export class MfaSettings {
 api=inject(Api);auth=inject(Auth);status=signal<any>(null);setup=signal<any>(null);codes=signal<string[]>([]);error=signal('');busy=signal(false);code='';constructor(){this.load();}
 async load(){this.status.set(await this.api.get('/auth/mfa'));}
 async run(fn:()=>Promise<void>){this.busy.set(true);this.error.set('');try{await fn();}catch(e){this.error.set(errorMessage(e));}finally{this.busy.set(false);}}
 async begin(){await this.run(async()=>this.setup.set(await this.api.post('/auth/mfa/enrollment')));}
 async confirm(){await this.run(async()=>{const r=await this.api.post('/auth/mfa/enrollment/confirm',{code:this.code});this.codes.set(r.codes);this.setup.set(null);this.code='';await this.load();});}
 async regenerate(){await this.run(async()=>{const r=await this.api.post('/auth/recovery-codes');this.codes.set(r.codes);await this.load();});}
 async disable(){await this.run(async()=>{await this.api.delete('/auth/mfa');this.auth.user.set(null);await this.auth.router.navigateByUrl('/login');});}
}
