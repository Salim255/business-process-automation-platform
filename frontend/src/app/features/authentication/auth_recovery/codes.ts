import { Component, Input } from '@angular/core';
@Component({selector:'app-recovery-display',standalone:true,template:`@if(codes.length){<div class="recovery-display"><h3>Save these recovery codes now</h3><p>Each code works once. They are never stored in browser storage and cannot be displayed again after you leave this page.</p><ul>@for(code of codes;track code){<li><code>{{code}}</code></li>}</ul></div>}`})
export class RecoveryDisplay {@Input() codes:string[]=[];}
