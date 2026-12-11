import { Component } from '@angular/core';
import { PublicAuthForm } from '../shared/public-form';
@Component({standalone:true,imports:[PublicAuthForm],template:`<app-public-auth-form mode="verify" title="Verify your email" description="Use the single-use token in your local verification message." buttonLabel="Verify email"/>`})
export class VerifyEmail {}
