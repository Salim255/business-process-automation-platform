import { Component } from '@angular/core';
import { PublicAuthForm } from '../shared/public-form';
@Component({standalone:true,imports:[PublicAuthForm],template:`<app-public-auth-form mode="request"/>`})
export class PasswordRecovery {}
@Component({standalone:true,imports:[PublicAuthForm],template:`<app-public-auth-form mode="reset" title="Set a new password" description="Paste the single-use token from your local recovery message. All existing sessions will be revoked." buttonLabel="Reset password"/>`})
export class PasswordReset {}
