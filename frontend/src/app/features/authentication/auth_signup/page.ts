import { Component } from '@angular/core';
import { PublicAuthForm } from '../shared/public-form';
@Component({standalone:true,imports:[PublicAuthForm],template:`<app-public-auth-form mode="signup" title="Join your workspace" description="An invitation determines your organization and roles. Public self-registration is disabled." buttonLabel="Activate account"/>`})
export class InvitationSignup {}
@Component({standalone:true,imports:[PublicAuthForm],template:`<app-public-auth-form mode="accept" title="Accept your invitation" description="Sign in with the invited account before accepting membership in another workspace." buttonLabel="Accept invitation"/>`})
export class AcceptInvitation {}
