#ifndef AZ03_OPERATOR_APPROVAL_CASES_MQH
#define AZ03_OPERATOR_APPROVAL_CASES_MQH
// Removing the in-process confirmation or any identity check must fail these.
void AZOperatorApprovalCases()
{
   AZError error; AZBinding b; b.server="fixture-server"; b.login="123456"; b.symbol="NAS100"; b.magic="9732";
   AZLocalConfiguration c; c.binding=b; c.id="operator-fixture"; c.version="v1"; c.confirmed=true;
   c.build_hash=az_controller_build; c.reference_hash=az_controller_reference;
   CAZOperatorLiveApproval approval;
   AZAssert(!approval.Active() && !approval.Pending(),"operator_default_has_no_authority");
   AZAssert(!approval.Confirm(b,c,az_controller_build,az_controller_reference,1,100,1700000000,error),"operator_confirm_without_chart_stage_refused");
   AZAssert(approval.Stage(b,c,az_controller_build,az_controller_reference,1,100,error) && approval.Pending() && !approval.Active(),"operator_review_stages_without_granting_live");
   AZAssert(!approval.Permitted(b,c,az_controller_build,az_controller_reference,1,1700000000),"operator_stage_alone_cannot_trade");
   AZAssert(approval.Confirm(b,c,az_controller_build,az_controller_reference,1,60099,1700000000,error) && approval.Active() && !approval.Pending(),"operator_explicit_confirm_grants_process_authority");
   AZAssert(approval.Permitted(b,c,az_controller_build,az_controller_reference,1,1700000000),"operator_exact_current_identity_permitted");
   AZAssert(approval.ExpiresServer()==1700604800 && approval.Permitted(b,c,az_controller_build,az_controller_reference,1,1700604799),"operator_expiry_retains_seven_day_maximum");
   AZAssert(!approval.Permitted(b,c,az_controller_build,az_controller_reference,1,1700604800),"operator_expiry_exact_boundary_refuses");
   AZAssert(!approval.Permitted(b,c,az_controller_build,az_controller_reference,1,1700604801),"operator_expiry_after_boundary_refuses");
   AZBinding other=b; other.login="123457";
   AZAssert(!approval.Permitted(other,c,az_controller_build,az_controller_reference,1,1700000000),"operator_other_account_refused");
   AZLocalConfiguration changed=c; changed.version="v2";
   AZAssert(!approval.Permitted(b,changed,az_controller_build,az_controller_reference,1,1700000000),"operator_changed_configuration_refused");
   AZAssert(!approval.Permitted(b,c,az_controller_reference,az_controller_reference,1,1700000000),"operator_changed_build_refused");
   AZAssert(!approval.Permitted(b,c,az_controller_build,az_controller_build,1,1700000000),"operator_changed_reference_refused");
   AZAssert(!approval.Permitted(b,c,az_controller_build,az_controller_reference,2,1700000000),"operator_changed_owner_generation_refused");
   changed=c; changed.confirmed=false;
   AZAssert(!approval.Permitted(b,changed,az_controller_build,az_controller_reference,1,1700000000),"operator_unconfirmed_configuration_refused");
   CAZOperatorLiveApproval restarted;
   AZAssert(!restarted.Permitted(b,c,az_controller_build,az_controller_reference,1,1700000000),"operator_restart_never_restores_authority");
   approval.Revoke();
   AZAssert(!approval.Active() && !approval.Pending(),"operator_observe_or_revoke_clears_authority");
   approval.Stage(b,c,az_controller_build,az_controller_reference,1,100,error);
   AZAssert(!approval.Confirm(b,c,az_controller_build,az_controller_reference,1,60101,1700000000,error) && !approval.Active() && !approval.Pending(),"operator_expired_stage_consumed_without_authority");
   approval.Stage(b,c,az_controller_build,az_controller_reference,1,100,error);
   AZAssert(!approval.Confirm(b,c,az_controller_build,az_controller_reference,1,99,1700000000,error) && !approval.Active(),"operator_monotonic_backwards_confirm_refused");
   approval.Stage(b,c,az_controller_build,az_controller_reference,1,100,error);
   AZAssert(!approval.Confirm(other,c,az_controller_build,az_controller_reference,1,101,1700000000,error) && !approval.Active(),"operator_identity_rechecked_at_confirm");
   AZAssert(!approval.Stage(b,changed,az_controller_build,az_controller_reference,1,100,error),"operator_unconfigured_review_refused");
   AZAssert(!approval.Stage(b,c,"invalid",az_controller_reference,1,100,error),"operator_invalid_build_review_refused");
   AZAssert(!approval.Stage(other,c,az_controller_build,az_controller_reference,1,100,error),"operator_configuration_binding_review_refused");
}
#endif
